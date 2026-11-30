"""Recrutement : le CEO pose 3 questions, propose des pôles ; la création est faite par ce code, jamais par le modèle."""
import json, os, re, subprocess, threading, time, unicodedata
import config
import meetings as M
import cascade

STATE = os.path.join(M.DIR, "recrutement.json")
LIMITS = ("Never publish, send, deploy, delete, buy, spend, sign or change accounts or settings without the owner's explicit approval. "
          "Never ask for, write or display passwords or secret keys. Check official documentation before stating facts about tools "
          "or prices. Never present something as done without proof.")
os.makedirs(M.DIR, exist_ok=True)
busy = threading.Lock()

def read(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default

def write(path, data):
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)

def line(value, n):
    return re.sub(r"[\s\x00-\x1f`<>{}]+", " ", str(value or "")).strip()[:n]

def slug(value):
    s = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:18].strip("-")

def clean_pole(p):
    out = {"nom": line(p.get("nom"), 22), "mission": line(p.get("mission"), 500), "employes": []}
    seen = set()
    for e in (p.get("employes") or [])[:5]:
        s = slug(e.get("poste"))
        if s and not s.startswith("manager") and s not in seen:
            seen.add(s)
            out["employes"].append({"slug": s, "poste": line(e.get("poste"), 24), "mission": line(e.get("mission"), 300)})
    if not (slug(out["nom"]) and out["mission"] and out["employes"]):
        raise ValueError("Pôle incomplet : " + (out["nom"] or "sans nom"))
    return out

def create(poles):
    """Ajoute de nouveaux agents à OpenClaw ; seul le CEO existant reçoit le droit de les solliciter."""
    conf = config.load()
    current = read(config.FILE, {})
    if len(current.get("poles", [])) + len(poles) > 14:
        raise ValueError("14 pôles au maximum.")
    existing = config.agents()
    with open(os.path.join(config.HOME, "openclaw.json")) as f:
        ceo_entry = json.load(f)["agents"].get("entries", {}).get(conf["ceo"], {})
    base = slug(conf["agency"]) or "agency"
    root = os.path.join(config.HOME, "workspace", "agencies", base)
    entries, files, made = {}, {}, []

    def add(aid, name, role, mission, allow=None):
        ws = os.path.join(root, aid)
        entries[aid] = {"name": name, "workspace": ws, "identity": {"name": name}}
        if allow:
            entries[aid]["subagents"] = {"allowAgents": [aid] + allow}
        files[ws] = ("# %s — %s\n\nCompany: %s. Human owner: %s.\n\nMission: %s\n\n## Limits\n%s\n\n## Orders\n"
                     "Before any task, read %s if it exists and write the deliverable where it says.\n"
                     % (role, name, conf["agency"], conf["owner"], mission, LIMITS, os.path.join(ws, "CONSIGNES.md"))) + config.ways("Manager" if role == "Manager" else "Agent")

    for p in poles:
        boss = "%s-%s" % (base, slug(p["nom"]))
        while boss in existing or boss in entries:
            boss += "x"
        team = []
        for e in p["employes"]:
            aid = "%s-%s" % (boss, e["slug"])
            team.append(aid)
            add(aid, "%s · %s" % (e["poste"], p["nom"]), "Agent (sub-agent of its manager)", e["mission"])
        add(boss, "%s · %s" % (conf["agency"], p["nom"]), "Manager",
            p["mission"] + "\nBrief your agents (sessions_spawn), check their work, then report to the CEO.", team)
        made.append(boss)
    allow = (ceo_entry.get("subagents") or {}).get("allowAgents", [])
    patch = dict(entries)
    patch[conf["ceo"]] = {"subagents": {"allowAgents": allow + made}}
    for ws, text in files.items():
        os.makedirs(ws, exist_ok=True)
        with open(os.path.join(ws, "AGENTS.md"), "w") as f:
            f.write(text)
    binary = config.openclaw_bin()
    env = dict(os.environ, PATH=os.path.dirname(binary) + ":" + os.environ.get("PATH", ""))
    r = subprocess.run([binary, "config", "patch", "--stdin"], input=json.dumps({"agents": {"entries": patch}}),
                       capture_output=True, text=True, timeout=600, env=env)
    if r.returncode:
        raise ValueError("OpenClaw: " + (r.stdout + r.stderr)[-300:])
    current["poles"] = current.get("poles", []) + made
    write(config.FILE, current)
    M.reload()
    return made

def team_summary():
    return "\n".join("- %s : %s" % (p["short"], ", ".join(t[0] for t in p["team"])) for p in (config.load() or {}).get("poles", []))

def think(s):
    try:
        mid = "%s-%s" % (s["id"], s["step"])
        if s["step"] == "questions":
            out = cascade.ask_json(M.CEO, mid, "%s\nRECRUTEMENT. {OWNER} décrit son besoin : %s\nPôles existants :\n%s\n\n"
                                   "Tu es le CEO. Pose EXACTEMENT 3 questions courtes, simples et utiles. "
                                   'Réponds UNIQUEMENT en JSON : {"questions":["...","...","..."]}' % (M.RULES, s["need"], team_summary()))
            q = [line(x, 300) for x in out.get("questions", []) if line(x, 300)][:3]
            if len(q) != 3:
                raise ValueError("Le CEO n'a pas donné 3 questions.")
            s.update(questions=q, step="reponses")
        else:
            out = cascade.ask_json(M.CEO, mid, "%s\nRECRUTEMENT. Besoin : %s\n%s\nPôles existants (ne pas les doubler) :\n%s\n\n"
                                   "Tu es le CEO. Propose 1 à 3 nouveaux pôles pertinents, chacun avec 1 à 4 employés spécialistes (le manager est "
                                   "créé automatiquement : ne le liste pas). Si un pôle existant suffit, dis-le et renvoie une liste vide. "
                                   'Réponds UNIQUEMENT en JSON : {"resume":"3 phrases","poles":[{"nom":"...","mission":"...","employes":[{"poste":"...","mission":"..."}]}]}'
                                   % (M.RULES, s["need"], "\n".join("Q : %s\nR : %s" % x for x in zip(s["questions"], s["answers"])), team_summary()), 900)
            s.update(resume=line(out.get("resume"), 800), poles=[clean_pole(p) for p in out.get("poles", [])[:3]], step="proposition")
        s.pop("erreur", None)
    except Exception as e:
        s["erreur"] = str(e)[:300]
    write(STATE, s)
    busy.release()

def info():
    s = read(STATE, None)
    if s:
        s["pending"] = busy.locked()
    return s

def action(d):
    kind = d.get("kind")
    if not busy.acquire(blocking=False):
        raise ValueError("Le CEO est déjà en train de réfléchir.")
    keep = False
    try:
        s = read(STATE, None)
        if kind == "start":
            need = line(d.get("text"), 1500)
            if not need:
                raise ValueError("Décris ton besoin.")
            s = {"id": "e-" + time.strftime("%Y%m%d-%H%M%S"), "need": need, "step": "questions"}
        elif kind == "answers" and s and s["step"] == "reponses":
            a = [line(x, 800) for x in d.get("answers", [])]
            if len(a) != 3 or not all(a):
                raise ValueError("Réponds aux 3 questions.")
            s.update(answers=a, step="proposer")
        elif kind == "retry" and s and s.get("erreur"):
            s.pop("erreur")
        elif kind == "hire" and s and s["step"] == "proposition":
            chosen = [p for i, p in enumerate(s["poles"]) if i in d.get("choice", [])]
            if not chosen:
                raise ValueError("Coche au moins un pôle.")
            s.update(created=create(chosen), step="recrute")
            write(STATE, s)
            return
        elif kind == "cancel":
            if s:
                os.remove(STATE)
            return
        else:
            raise ValueError("Action impossible à cette étape.")
        write(STATE, s)
        keep = True
        threading.Thread(target=think, args=(s,), daemon=True).start()
    finally:
        if not keep:
            busy.release()
