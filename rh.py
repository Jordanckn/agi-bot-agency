"""Pôle RH : qui travaille, qui ne travaille pas, discussion avec le CEO limitée au recrutement et au retrait d'agents.
Le CEO propose ; seul ce code agit, après un clic de confirmation. Un retrait est réversible (dossiers conservés)."""
import json, os, re, shutil, sqlite3, subprocess, threading, time, unicodedata
import meetings as M
import cascade

HOME = os.path.expanduser(os.environ.get("OPENCLAW_STATE_DIR", "~/.openclaw"))
CONFIG = os.path.join(HOME, "openclaw.json")
ROLES = os.path.join(M.HERE, "roles.json")       # QG sur mesure ; absent dans la version standard
QG = os.path.join(M.HERE, "config.json")         # version standard
STATE = os.path.join(M.DIR, "rh.json")
lock = threading.RLock()
busy = threading.Lock()
DAY = 86400000


def _read(p, d):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _write(p, data):
    with open(p + ".tmp", "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(p + ".tmp", p)


def _bin():
    try:
        import config
        return config.openclaw_bin()
    except ImportError:
        return os.path.join(M.BIN, "openclaw")


def _entries(cfg):
    a = cfg["agents"]
    if "entries" not in a:
        a["entries"] = {x.pop("id"): x for x in a.pop("list", [])}
    return a["entries"]


def _owner():
    return M.OWNER


def slug(v):
    s = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:24].strip("-")


def line(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def _activity(aid):
    p = os.path.join(HOME, "agents", aid, "agent", "openclaw-agent.sqlite")
    if not os.path.exists(p):
        return 0, 0
    try:
        db = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=1)
        try:
            row = db.execute("select max(created_at), sum(created_at>?) from transcript_events where message_role='assistant'",
                             (int(time.time() * 1000) - 14 * DAY,)).fetchone()
        finally:
            db.close()
        return row[0] or 0, row[1] or 0
    except sqlite3.Error:
        return 0, 0


_act = {"at": 0, "data": {}, "run": False}


def _refresh_activity(ids):
    try:
        _act["data"] = {a: _activity(a) for a in ids}
        _act["at"] = time.time()
    finally:
        _act["run"] = False


def activities(ids):
    """Lecture de l'activité en arrière-plan (60 bases à lire) : la page ne patiente jamais."""
    if not _act["run"] and (time.time() - _act["at"] > 120 or any(a not in _act["data"] for a in ids)):
        _act["run"] = True
        threading.Thread(target=_refresh_activity, args=(list(ids),), daemon=True).start()
    return _act["data"]


def _jobs():
    try:
        db = sqlite3.connect("file:%s?mode=ro" % os.path.join(HOME, "state", "openclaw.sqlite"), uri=True, timeout=2)
        try:
            return [(r[0] or "", r[1], r[2] or "") for r in db.execute("select agent_id,name,job_json from cron_jobs where enabled=1")]
        finally:
            db.close()
    except sqlite3.Error:
        return []


def roster():
    ent = _entries(_read(CONFIG, {"agents": {"entries": {}}}))
    staff, jobs = M.staff(), _jobs()
    tickets = {}
    for t in _read(os.path.join(M.DIR, "incidents.json"), {}).get("tickets", []):
        if t.get("statut") in ("nouveau", "en cours", "bloqué"):
            tickets[t.get("agent")] = tickets.get(t.get("agent"), 0) + 1
    out = []
    ids = [a for a in dict.fromkeys([M.CEO] + list(M.MANAGERS) + list(staff)) if a in ent]
    seen = activities(ids)
    for aid in ids:
        if aid not in seen:
            continue
        last, n = seen[aid]
        auto = sum(1 for a, _, j in jobs if a == aid or aid in j)
        pole = aid if aid in M.NAMES else (staff.get(aid) or ("", ""))[1]
        bad = tickets.get(aid, 0)
        recent = last > time.time() * 1000 - 7 * DAY
        etat = "difficulté" if bad else "actif" if auto or (recent and n >= 8) else "calme" if last else "inactif"   # moins de 8 réponses : mise en route seulement
        out.append({"id": aid, "nom": M.label(aid), "pole": M.NAMES.get(pole, pole or "—"), "poleId": pole,
                    "role": "Direction" if aid == M.CEO else "Manager" if aid in M.NAMES else "Spécialiste",
                    "dernier": last, "messages": n, "autos": auto, "tickets": bad, "etat": etat})
    return out


def suggestions(r):
    out = []
    for x in r:
        if x["etat"] == "difficulté":
            out.append({"type": "difficulté", "titre": "%s est en difficulté" % x["nom"], "detail": "%d ticket(s) ouvert(s). Faire le point avant de le remplacer." % x["tickets"],
                        "demande": "%s a %d ticket(s) ouvert(s). Faut-il revoir son poste, le remplacer ou le renforcer ?" % (x["nom"], x["tickets"])})
    idle = {}
    for x in r:
        if x["etat"] in ("calme", "inactif") and x["role"] == "Spécialiste":
            idle.setdefault(x["pole"], []).append(x["nom"])
    for pole, names in sorted(idle.items(), key=lambda p: -len(p[1]))[:4]:
        out.append({"type": "inactif", "titre": "Pôle %s : %d poste(s) peu ou pas sollicité(s)" % (pole, len(names)), "detail": ", ".join(names),
                    "demande": "Dans le pôle %s, ces postes travaillent très peu : %s. Lesquels garder, remplacer ou retirer, et pourquoi ?" % (pole, ", ".join(names))})
    load = {}
    for x in r:
        if x["role"] != "Direction":
            load[x["pole"]] = load.get(x["pole"], 0) + x["messages"]
    if load and max(load.values()) > 20:
        top = max(load, key=load.get)
        out.append({"type": "renfort", "titre": "Le pôle %s porte la plus grosse charge" % top, "detail": "%d réponses sur 14 jours. Un renfort peut aider." % load[top],
                    "demande": "Le pôle %s est le plus chargé (%d réponses en 14 jours). Faut-il recruter un renfort ? Quel poste précis ?" % (top, load[top])})
    out.append({"type": "conseil", "titre": "Revue complète de l'effectif", "detail": "Doublons, postes manquants, priorités de recrutement.",
                "demande": "Fais la revue RH complète : doublons, postes inutiles, postes manquants au vu de notre activité, et tes 3 priorités."})
    return out[:8]


def info():
    r = roster()
    s = _read(STATE, {"messages": [], "archives": []})
    return {"calcul": not r, "effectif": r, "suggestions": suggestions(r), "messages": s["messages"][-30:], "archives": s.get("archives", []), "pending": busy.locked(),
            "poles": [{"id": a, "nom": M.NAMES[a]} for a in M.MANAGERS if a in M.NAMES]}


def _clean_action(a, r):
    ids = {x["id"]: x for x in r}
    kind = a.get("type")
    if kind == "retirer" and a.get("agent") in ids:
        return {"type": kind, "agent": a["agent"], "nom": ids[a["agent"]]["nom"], "raison": line(a.get("raison"), 300)}
    if kind == "recruter" and a.get("pole") in M.MANAGERS and line(a.get("poste"), 40) and line(a.get("mission"), 600):
        return {"type": kind, "pole": a["pole"], "poleNom": M.NAMES[a["pole"]], "poste": line(a["poste"], 40), "mission": line(a["mission"], 600)}
    if kind == "pole" and line(a.get("nom"), 28) and line(a.get("mission"), 600):
        team = [{"poste": line(e.get("poste"), 40), "mission": line(e.get("mission"), 600)} for e in (a.get("employes") or [])[:5] if line(e.get("poste"), 40)]
        if team:
            return {"type": kind, "nom": line(a["nom"], 28), "mission": line(a["mission"], 600), "employes": team}
    return None


def _think(text):
    try:
        r = roster()
        s = _read(STATE, {"messages": [], "archives": []})
        table = "\n".join("- %s | id=%s | pôle %s (id=%s) | %s | %s | %d réponses/14 j | %d automatisation(s) | %d ticket(s)"
                          % (x["nom"], x["id"], x["pole"], x["poleId"], x["role"], x["etat"], x["messages"], x["autos"], x["tickets"]) for x in r)
        past = "\n".join("%s : %s" % ("CEO" if m["who"] == "ceo" else _owner(), m["text"][:600]) for m in s["messages"][-9:])
        out = cascade.ask_json(M.CEO, "rh-%d" % int(time.time()),
            "ENTRETIEN RH avec %s, le dirigeant. Tu es le CEO et tu parles UNIQUEMENT de recrutement, remplacement, retrait de postes et organisation de l'effectif. "
            "Pour tout autre sujet, dis poliment que cette page est réservée aux ressources humaines. Aucun outil, aucune action : tu proposes, %s confirme.\n"
            "Effectif réel :\n%s\n« calme » = très peu sollicité, « inactif » = jamais ; ce qui n'est pas forcément un défaut (poste récent ou ponctuel) : juge avec discernement.\n"
            "Échanges :\n%s\n\nRéponds à son dernier message, en français simple, sans markdown. Ne propose une action que si elle est pertinente et demandée ou clairement utile "
            "(6 maximum). Réponds UNIQUEMENT en JSON : "
            '{"reponse":"ta réponse, 120 mots maximum","actions":[{"type":"recruter","pole":"id du manager","poste":"intitulé","mission":"2 phrases"},'
            '{"type":"retirer","agent":"id","raison":"une phrase"},{"type":"pole","nom":"nom court","mission":"…","employes":[{"poste":"…","mission":"…"}]}]}'
            % (_owner(), _owner(), table, past), 600)
        acts = [c for c in (_clean_action(a, r) for a in (out.get("actions") or [])[:6]) if c]
        msg = {"who": "ceo", "text": str(out.get("reponse", "")).replace("**", "")[:2000], "actions": acts, "at": int(time.time() * 1000)}
    except Exception as e:
        msg = {"who": "ceo", "text": "Je n'ai pas pu répondre (%s). Repose ta question dans un instant." % str(e)[:140], "actions": [], "at": int(time.time() * 1000)}
    with lock:
        s = _read(STATE, {"messages": [], "archives": []})
        s["messages"].append(msg)
        _write(STATE, s)
    busy.release()


def _save_config(cfg, original):
    _write(CONFIG, cfg)
    binary = _bin()
    env = dict(os.environ, PATH=os.path.dirname(binary) + ":" + os.environ.get("PATH", ""))
    r = subprocess.run([binary, "config", "validate"], capture_output=True, text=True, env=env, timeout=120)
    if r.returncode:
        with open(CONFIG, "w") as f:
            f.write(original)
        raise ValueError("OpenClaw a refusé le changement, rien n'a été modifié.")


def _load_config():
    with open(CONFIG) as f:
        original = f.read()
    with open(CONFIG + ".avant-rh", "w") as f:
        f.write(original)
    os.chmod(CONFIG + ".avant-rh", 0o600)
    return json.loads(original), original


def _unique(base, ent, space):
    aid, d, n = base, space(base), 2
    while aid in ent or os.path.exists(d):
        aid = "%s-%d" % (base, n)
        d, n = space(aid), n + 1
    return aid, d


def _new_agent(ent, aid, name, space, model, text):
    os.makedirs(space)
    with open(os.path.join(space, "AGENTS.md"), "w") as f:
        f.write(text)
    with open(os.path.join(space, "IDENTITY.md"), "w") as f:
        f.write("# Identité\nNom : %s\n" % name)
    ent[aid] = {"name": name, "workspace": space, "agentDir": os.path.join(HOME, "agents", aid, "agent"), "identity": {"name": name}}
    if model:
        ent[aid]["model"] = model


def _rules():
    return ("Limites absolues : rien n'est publié, envoyé, supprimé, acheté ou dépensé sans validation explicite de %s. "
            "Ne demande et n'affiche jamais de mot de passe ni de clé. N'invente aucun fait. Réponds en français simple." % _owner())


def hire(pole, poste, mission):
    cfg, original = _load_config()
    ent = _entries(cfg)
    if pole not in ent:
        raise ValueError("Pôle introuvable.")
    root = os.path.join(HOME, "workspace", "employes")
    aid, space = _unique("emp-%s-%s" % (slug(M.NAMES.get(pole, pole)), slug(poste)), ent, lambda a: os.path.join(root, a[4:]))
    _new_agent(ent, aid, "%s · %s" % (poste, M.NAMES.get(pole, pole)), space, ent[pole].get("model"),
               "# %s (pôle %s)\n\nMission : %s\nManager : `%s`.\n\n%s\n\nRéponds : livrable / vérifications / blocages.\n" % (poste, M.NAMES.get(pole, pole), mission, pole, _rules()))
    sub = ent[pole].setdefault("subagents", {})
    sub["allowAgents"] = list(dict.fromkeys(sub.get("allowAgents", [pole]) + [aid]))
    _save_config(cfg, original)
    if os.path.exists(ROLES):
        roles = _read(ROLES, {})
        roles.setdefault(pole, []).append([poste, mission, aid])
        _write(ROLES, roles)
    mws = ent[pole].get("workspace")
    if mws and os.path.exists(os.path.join(mws, "AGENTS.md")):
        with open(os.path.join(mws, "AGENTS.md"), "a") as f:
            f.write("\n- Nouveau dans ton équipe : %s (`%s`) : %s\n" % (poste, aid, mission))
    return aid


def new_pole(a):
    cfg, original = _load_config()
    ent = _entries(cfg)
    aid, space = _unique("pole-" + slug(a["nom"]), ent, lambda x: os.path.join(HOME, "workspace", x))
    _new_agent(ent, aid, "Pôle " + a["nom"], space, ent[M.CEO].get("model"),
               "# Pôle %s — manager\n\nSupérieur : CEO ; décideur : %s.\nMission : %s\n\nTu répartis le travail entre tes employés, tu contrôles et rends compte.\n\n%s\n" % (a["nom"], _owner(), a["mission"], _rules()))
    ent[aid]["subagents"] = {"allowAgents": [aid]}
    sub = ent[M.CEO].setdefault("subagents", {})
    sub["allowAgents"] = list(dict.fromkeys(sub.get("allowAgents", [M.CEO]) + [aid]))
    _save_config(cfg, original)
    if os.path.exists(ROLES):
        known = _read(os.path.join(M.HERE, "poles.json"), {})
        known[aid] = {"name": a["nom"], "color": "#7c8cff"}
        _write(os.path.join(M.HERE, "poles.json"), known)
    else:
        q = _read(QG, {})
        q.setdefault("poles", []).append(aid)
        _write(QG, q)
    M.NAMES[aid] = a["nom"]
    M.MANAGERS.append(aid)
    for e in a["employes"]:
        hire(aid, e["poste"], e["mission"])
    return aid


def dismiss(aid, reason):
    if aid == M.CEO or aid == getattr(M, "PERSO", None):
        raise ValueError("Ce poste ne peut pas être retiré.")
    team = [e for e, (_, boss) in M.staff().items() if boss == aid]
    if team:
        raise ValueError("Ce manager a encore %d employé(s) : retire-les ou réaffecte-les d'abord." % len(team))
    used = [name for a, name, j in _jobs() if a == aid or '%s"' % aid in j or "`%s`" % aid in j]
    if used:
        raise ValueError("Poste utilisé par des automatisations actives (%s) : mets-les en pause d'abord." % ", ".join(used[:3]))
    cfg, original = _load_config()
    ent = _entries(cfg)
    if aid not in ent:
        raise ValueError("Agent introuvable.")
    name = M.label(aid)
    keep = {"id": aid, "nom": name, "raison": reason, "at": int(time.time() * 1000), "entry": ent.pop(aid), "parents": [], "roles": [], "pole": aid if aid in M.NAMES else ""}
    for k, v in ent.items():
        allow = (v.get("subagents") or {}).get("allowAgents", [])
        if aid in allow:
            allow.remove(aid)
            keep["parents"].append(k)
    _save_config(cfg, original)
    if os.path.exists(ROLES):
        roles = _read(ROLES, {})
        for m, items in roles.items():
            for it in list(items):
                if len(it) > 2 and it[2] == aid:
                    keep["roles"].append([m, it])
                    items.remove(it)
        _write(ROLES, roles)
    elif keep["pole"]:
        q = _read(QG, {})
        q["poles"] = [x for x in q.get("poles", []) if x != aid]
        _write(QG, q)
    if keep["pole"]:
        keep["poleNom"] = M.NAMES.pop(aid, name)
        if aid in M.MANAGERS:
            M.MANAGERS.remove(aid)
    return keep


def restore(aid):
    with lock:
        s = _read(STATE, {"messages": [], "archives": []})
        k = next((x for x in s.get("archives", []) if x["id"] == aid), None)
    if not k:
        raise ValueError("Archive introuvable.")
    cfg, original = _load_config()
    ent = _entries(cfg)
    ent[aid] = k["entry"]
    for p in k["parents"]:
        if p in ent:
            sub = ent[p].setdefault("subagents", {})
            sub["allowAgents"] = list(dict.fromkeys(sub.get("allowAgents", []) + [aid]))
    _save_config(cfg, original)
    if os.path.exists(ROLES):
        roles = _read(ROLES, {})
        for m, it in k["roles"]:
            roles.setdefault(m, []).append(it)
        _write(ROLES, roles)
    elif k["pole"]:
        q = _read(QG, {})
        q.setdefault("poles", []).append(aid)
        _write(QG, q)
    if k["pole"]:
        M.NAMES[aid] = k.get("poleNom", k["nom"])
        M.MANAGERS.append(aid)
    with lock:
        s = _read(STATE, {"messages": [], "archives": []})
        s["archives"] = [x for x in s["archives"] if x["id"] != aid]
        _write(STATE, s)


def action(d):
    kind = d.get("kind")
    if kind == "message":
        text = line(d.get("text"), 1500)
        if not text:
            raise ValueError("Écris ta demande.")
        if not busy.acquire(blocking=False):
            raise ValueError("Le CEO est en train de répondre.")
        with lock:
            s = _read(STATE, {"messages": [], "archives": []})
            s["messages"].append({"who": "owner", "text": text, "at": int(time.time() * 1000)})
            _write(STATE, s)
        threading.Thread(target=_think, args=(text,), daemon=True).start()
        return {}
    if kind == "clear":
        with lock:
            s = _read(STATE, {"messages": [], "archives": []})
            s["messages"] = []
            _write(STATE, s)
        return {}
    with lock:
        if kind == "restore":
            restore(str(d.get("agent")))
            return {}
        if kind == "apply":
            s = _read(STATE, {"messages": [], "archives": []})
            msg = next((m for m in s["messages"] if m["at"] == d.get("at")), None)
            i = d.get("index")
            if not msg or not isinstance(i, int) or not 0 <= i < len(msg.get("actions", [])) or msg["actions"][i].get("fait"):
                raise ValueError("Proposition introuvable ou déjà appliquée.")
            a = msg["actions"][i]
            if a["type"] == "recruter":
                a["fait"] = "Recruté : " + hire(a["pole"], a["poste"], a["mission"])
            elif a["type"] == "pole":
                a["fait"] = "Pôle créé : " + new_pole(a)
            else:
                s.setdefault("archives", []).append(dismiss(a["agent"], a["raison"]))
                a["fait"] = "Retiré (réversible)"
            _write(STATE, s)
            return {}
    raise ValueError("Action inconnue.")
