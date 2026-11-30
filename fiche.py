"""Fiche d'un agent : ce qu'OpenClaw sait de lui, et ce que le propriétaire modifie.
Sources : openclaw.json (moteur, accès), AGENTS.md de son dossier (poste, expertise, consignes : OpenClaw le relit
à chaque session), base de l'agent (activité), automatisations, FEEDBACK.md (retours de son responsable)."""
import json, os, re, shutil, sqlite3, subprocess, threading, time
import config

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = "## Fiche de poste (AGI-BOT)"
END = "<!-- fin fiche de poste -->"
OWNER_ID = "owner"
lock = threading.Lock()


def _cfg():
    with open(os.path.join(config.HOME, "openclaw.json")) as f:
        return json.load(f)


def _entries(cfg):
    a = cfg.get("agents", {})
    return a.get("entries") or {x["id"]: x for x in a.get("list", [])}


def _ro(path, sql, args=()):
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=2)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute(sql, args)]
    finally:
        db.close()


def team():
    """id -> (poste, manager) d'après la configuration de l'agence."""
    c = config.load() or {"poles": []}
    return {it[2]: (it[0], p["id"]) for p in c["poles"] for it in p.get("team", []) if len(it) > 2}


def names():
    c = config.load() or {"poles": []}
    return {p["id"]: p["short"] for p in c["poles"]}


def _block(text):
    m = re.search(re.escape(TAG) + r"(.*?)" + re.escape(END), text, re.S)
    return m.group(1) if m else ""


def _field(block, label):
    m = re.search(r"^" + label + r" : (.*?)\.?$", block, re.M)
    return m.group(1).strip() if m else ""


def feedback(space):
    try:
        t = open(os.path.join(space, "FEEDBACK.md")).read()
    except OSError:
        return ""
    return re.sub(r"^# [^\n]*\n+", "", t).strip()[-1500:]


def org(aid):
    """Organigramme personnel : supérieurs, collègues du même niveau, équipe directe."""
    c = config.load() or {"poles": [], "ceo": "", "owner": "Owner"}
    ceo, nm, tm = c["ceo"], names(), team()
    label = lambda x: tm[x][0] if x in tm else nm.get(x, x)
    managers = [p["id"] for p in c["poles"] if p["id"] != ceo]
    crew = lambda m: [it[2] for p in c["poles"] if p["id"] == m for it in p.get("team", []) if len(it) > 2]
    up, x = [], aid
    while True:
        x = tm[x][1] if x in tm else ceo if x in managers else OWNER_ID if x == ceo else None
        if not x:
            break
        up.append({"id": x, "nom": c["owner"] if x == OWNER_ID else label(x), "niveau": "N+%d" % (len(up) + 1)})
        if x == OWNER_ID:
            break
    if aid in tm:
        peers, down = [i for i in crew(tm[aid][1]) if i != aid], []
    elif aid == ceo:
        peers, down = [], managers + crew(ceo)
    else:
        peers, down = [m for m in managers if m != aid], crew(aid)
    return {"haut": up, "pairs": [{"id": i, "nom": label(i)} for i in peers], "bas": [{"id": i, "nom": label(i), "niveau": "N-1"} for i in down]}


def get(aid):
    cfg = _cfg()
    a = _entries(cfg).get(str(aid))
    if not a:
        raise ValueError("Agent inconnu dans OpenClaw.")
    tm, nm = team(), names()
    space = a.get("workspace", "")
    path = os.path.join(space, "AGENTS.md")
    text = open(path).read() if os.path.exists(path) else ""
    b = _block(text)
    p = os.path.join(config.HOME, "agents", aid, "agent", "openclaw-agent.sqlite")
    work, said = [], []
    if os.path.exists(p):
        try:
            work = [{"titre": (r["label"] or r["display_name"] or "Tâche")[:90], "etat": r["status"], "at": r["updated_at"]}
                    for r in _ro(p, "select label,display_name,status,updated_at from session_nodes order by updated_at desc limit 8")]
        except Exception:
            pass
        try:
            for r in _ro(p, "select event_json,created_at from transcript_events where message_role='assistant' "
                            "and event_json is not null order by created_at desc limit 20"):
                c = (json.loads(r["event_json"]).get("message") or {}).get("content")
                t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")
                if t.strip() and t.strip() not in ("OK", "NO_REPLY"):
                    said.append({"texte": t.strip()[:600], "at": r["created_at"]})
                if len(said) >= 3:
                    break
        except Exception:
            pass
    jobs = []
    try:
        for r in _ro(config.state_db(), "select name,enabled,job_json from cron_jobs"):
            if aid in r["job_json"]:
                jobs.append({"nom": r["name"], "active": bool(r["enabled"])})
    except Exception:
        pass
    d = cfg.get("agents", {}).get("defaults", {})
    model = a.get("model") or (d.get("model") or {}).get("primary", "")
    return {"id": aid, "nom": a.get("name", aid), "lecture": aid not in tm, "manager": tm[aid][1] if aid in tm else "",
            "poste": _field(b, "Poste") or (tm[aid][0] if aid in tm else nm.get(aid, aid)), "mission": "",
            "expertise": _field(b, "Expertise"), "livrable": _field(b, "Livrable attendu"), "consignes": _field(b, "Consignes particulières"),
            "modele": model if isinstance(model, str) else "", "modeles": sorted((d.get("models") or {}).keys()), "comptes": [],
            "outils": a.get("tools") or {}, "peutDeleguerA": (a.get("subagents") or {}).get("allowAgents") or [],
            "deleguePar": [k for k, v in _entries(cfg).items() if aid in ((v.get("subagents") or {}).get("allowAgents") or [])],
            "dossier": space, "consignesFichier": path, "travail": work, "dit": said, "automatisations": jobs,
            "org": org(aid), "feedback": feedback(space)}


def _one_line(v, n=400):
    v = re.sub(r"\s+", " ", str(v or "")).strip()
    if len(v) > n:
        raise ValueError("Texte trop long (%d caractères au plus)." % n)
    return v.rstrip(".")


def save(data):
    aid = str(data.get("id"))
    cfg = _cfg()
    a = _entries(cfg).get(aid)
    if not a or aid not in team():
        raise ValueError("Seules les fiches des employés se modifient ici.")
    poste, expertise = _one_line(data.get("poste"), 60), _one_line(data.get("expertise"))
    livrable, consignes = _one_line(data.get("livrable"), 200), _one_line(data.get("consignes"), 1200)
    if not poste:
        raise ValueError("Le poste est obligatoire.")
    lines = ["Poste : %s." % poste] + (["Expertise : %s." % expertise] if expertise else []) + \
            (["Livrable attendu : %s." % livrable] if livrable else []) + (["Consignes particulières : %s." % consignes] if consignes else [])
    block = TAG + "\n" + "\n".join(lines) + "\nCette fiche n'ajoute aucune autorisation : publier, envoyer ou dépenser reste soumis à tes règles.\n" + END
    with lock:
        path = os.path.join(a["workspace"], "AGENTS.md")
        text = open(path).read() if os.path.exists(path) else ""
        os.makedirs(os.path.join(HERE, "fiches-sauvegardes"), exist_ok=True)
        if text:
            shutil.copy(path, os.path.join(HERE, "fiches-sauvegardes", "%s-%s.md" % (aid, time.strftime("%Y%m%d-%H%M%S"))))
        old = re.search(re.escape(TAG) + r".*?" + re.escape(END), text, re.S)
        new = text.replace(old.group(0), block, 1) if old else block + "\n\n" + text
        with open(path, "w") as f:
            f.write(new)
        modele = str(data.get("modele") or "")
        if modele and modele != a.get("model"):
            if modele not in ((cfg.get("agents", {}).get("defaults") or {}).get("models") or {}):
                raise ValueError("Modèle non proposé par OpenClaw.")
            raw = open(os.path.join(config.HOME, "openclaw.json")).read()
            _entries(cfg)[aid]["model"] = modele
            with open(os.path.join(config.HOME, "openclaw.json"), "w") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
            r = subprocess.run([config.openclaw_bin(), "config", "validate"], capture_output=True, text=True, timeout=120)
            if r.returncode:
                open(os.path.join(config.HOME, "openclaw.json"), "w").write(raw)
                raise ValueError("OpenClaw a refusé le modèle ; rien n'a changé côté moteur.")
            return {"ok": True, "modele": True}
    return {"ok": True, "modele": False}
