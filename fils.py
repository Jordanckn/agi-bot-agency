"""Historique des conversations : réunions et tête-à-tête, dossiers et titres selon le thème."""
import json, os, re, threading, time
import meetings as M

FILE = os.path.join(M.DIR, "classement.json")   # à part : les réunions en cours réécrivent leur fichier
FOLDERS = os.path.join(M.DIR, "dossiers.json")
os.makedirs(M.DIR, exist_ok=True)
lock = threading.Lock()
tried = {}   # essais par conversation : trois au plus

def read(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default

def write(path, data):
    with open(path + ".tmp", "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)

def meta():
    return read(FILE, {})

def put(key, **values):
    with lock:
        d = meta()
        d.setdefault(key, {}).update(values)
        write(FILE, d)

def meeting(mid):
    if not re.fullmatch(r"r-[0-9]{8}-[0-9]{6}", str(mid)):
        raise ValueError("Conversation inconnue.")
    m = read(M.path(mid), None)
    if not m:
        raise ValueError("Conversation inconnue.")
    return m

def listing():
    info, items = meta(), []
    for n in os.listdir(M.DIR):
        if re.fullmatch(r"r-[0-9]{8}-[0-9]{6}\.json", n):
            m = meeting(n[:-5])
            x = info.get(m["id"], {})
            items.append({"id": m["id"], "type": "privé" if m.get("private") else "réunion", "folder": x.get("folder", ""), "archived": x.get("archived", False),
                          "busy": m.get("status") in M.BUSY, "title": x.get("title") or m["reason"][:60], "updated": m["messages"][-1]["at"] if m["messages"] else m["started"]})
    return {"items": sorted(items, key=lambda x: -x["updated"]), "folders": read(FOLDERS, [])}

def get(mid):
    m = meeting(mid)
    return {"messages": [{"who": M.NAMES.get(x["who"], x["who"]), "text": x["text"], "at": x["at"]} for x in m["messages"]]}

def action(d):
    kind, key = d.get("kind"), str(d.get("id", ""))
    folder, title = str(d.get("folder", ""))[:20], str(d.get("text", "")).strip()[:80]
    if kind == "folder-new":
        if not title:
            raise ValueError("Nom du dossier manquant.")
        with lock:
            write(FOLDERS, read(FOLDERS, []) + [{"id": "d-%x" % int(time.time() * 1000), "name": title}])
        return {}
    if kind in ("new", "open"):
        current = M.latest()
        if current and current["id"] == key:
            return {}
        if kind == "open":
            m = meeting(key)
        # changer de conversation ne touche pas à l'autre : elle continue son travail et reste telle quelle
        if kind == "new":
            M.activate("nouvelle")
        else:
            # rouverte en tête-à-tête : la suite va au dernier agent, ou à celui cité avec @
            # des missions encore seulement proposées restent validables après réouverture
            waiting = any(x["etat"] == "proposée" for x in m.get("missions", []))
            if m["status"] not in M.BUSY:   # une conversation qui travaille encore n'est pas touchée
                m.update(status="à valider" if waiting else "à toi", speaker="", private=True)
                M.save(m)
            M.activate(key)
    elif kind == "delete":
        remove(key)
    elif kind == "archive":
        value = d.get("value") is True
        if value:
            release(meeting(key))
        else:
            meeting(key)
        put(key, archived=value)
    elif kind == "move":
        meeting(key)
        put(key, folder=folder)
    elif kind == "rename" and title:
        meeting(key)
        put(key, title=title)
    else:
        raise ValueError("Action inconnue.")
    return {}

def release(m):
    """La réunion affichée ne doit plus l'être une fois archivée ou supprimée."""
    if m["status"] in M.BUSY:
        raise ValueError("Attends la fin de la réunion en cours.")
    if m["status"] != "terminée":
        m["status"], m["speaker"] = "terminée", ""
        M.save(m)

def remove(key):
    shown = (M.latest() or {}).get("id") == key
    release(meeting(key))
    os.remove(M.path(key))
    with lock:
        d = meta()
        d.pop(key, None)
        write(FILE, d)
    if shown:
        M.activate("nouvelle")   # fil vide plutôt qu'une ancienne réunion qui réapparaîtrait

def theme(messages):
    text = "\n".join("%s : %s" % (x["who"], x["text"][:400]) for x in messages[:6])
    out = M.ask(M.CEO, "titre-%d" % int(time.time()), "Tâche de titrage uniquement, aucune action. Donne le thème de cette conversation "
                "en 3 à 6 mots français, sans guillemets ni point final. Réponds par le titre seul.\n" + text, 200)
    return out.strip().splitlines()[0].strip(" «»\"'.*#")[:60]

def titler():
    """Renomme une conversation à la fois, seulement si le fondateur ne l'a pas déjà nommée."""
    while True:
        time.sleep(40)
        try:
            if M.turn.locked():
                continue
            info = meta()
            for x in listing()["items"]:
                key = x["id"]
                if tried.get(key, 0) >= 3:
                    continue
                m = meeting(key)
                if info.get(key, {}).get("title") or len(m["messages"]) < 2 or m["status"] in M.BUSY:
                    continue
                tried[key] = tried.get(key, 0) + 1
                t = theme(m["messages"])
                if t:
                    put(key, title=t)
                break
        except Exception:
            pass
