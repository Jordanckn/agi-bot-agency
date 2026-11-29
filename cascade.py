"""Consignes en cascade : CEO -> managers -> employés. Un fichier livrable est la seule preuve de travail."""
import json, os, re, threading, time
import config
import meetings as M

STATE = os.path.join(M.DIR, "consignes.json")
busy = threading.Lock()

def folder(manager):
    """Dossier de travail de l'agent, tel que déclaré dans OpenClaw."""
    try:
        with open(os.path.join(config.HOME, "openclaw.json")) as f:
            space = json.load(f)["agents"]["entries"][manager].get("workspace")
    except (OSError, ValueError, KeyError):
        space = None
    return os.path.expanduser(space or os.path.join(config.HOME, "workspace", manager))

def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None

def save(c):
    with open(STATE + ".tmp", "w") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(STATE + ".tmp", STATE)

def parse(out):
    return json.loads(re.search(r"\{.*\}", out, re.S).group(0))

def team(manager):
    return next((p["team"] for p in (config.load() or {}).get("poles", []) if p["id"] == manager), [])

def slug(emp):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", emp)

def write_orders(c, a):
    p = c["poles"][a]
    d = os.path.join(folder(a), "livrables")
    os.makedirs(d, exist_ok=True)
    lines = ["# Consignes en cours (%s)" % c["id"], "", "Cap fixé par le CEO : " + c["cap"], "",
             "## Pôle %s" % M.NAMES[a], p["consigne"], "Résultat attendu : " + p["livrable"], "Échéance : " + p["echeance"], "", "## Employés"]
    for e in p["employes"]:
        lines += ["- %s (%s) : %s" % (e["poste"], e["id"], e["consigne"]),
                  "  Livrable à écrire dans : %s/%s.md" % (d, slug(e["id"]))]
    lines += ["", "Ces consignes n'ajoutent AUCUNE autorisation de publier, envoyer, signer ou dépenser."]
    with open(os.path.join(folder(a), "CONSIGNES.md"), "w") as f:
        f.write("\n".join(lines) + "\n")

def ask_json(agent, mid, message, timeout=600):
    """Un modèle rate parfois le JSON : une seule nouvelle demande."""
    try:
        return parse(M.ask(agent, mid, message, timeout))
    except (ValueError, AttributeError):
        return parse(M.ask(agent, mid, message + "\nTa réponse précédente n'était pas un JSON valide. JSON strict, guillemets échappés, rien d'autre.", timeout))

def decline(c, a):
    p = c["poles"][a]
    c["speaker"] = a
    save(c)
    try:
        roles = team(a)
        out = ask_json(a, c["id"], "%s\nPlan stratégique : %s\nCap du CEO : %s\nConsigne pour ton pôle : %s\nRésultat attendu : %s\n\n"
                       "Tu es le manager du pôle %s. Décline en une consigne courte par employé, chacune produisant un document préparatoire. Employés : %s. "
                       'Réponds UNIQUEMENT en JSON : {"employes":[{"id":"...","consigne":"..."}]}'
                       % (M.RULES, M.PLAN, c["cap"], p["consigne"], p["livrable"], M.NAMES[a],
                          "; ".join("%s = %s (%s)" % (r[2], r[0], r[1]) for r in roles)))
        wanted = {x.get("id"): str(x.get("consigne", "")) for x in out.get("employes", [])}
        p["employes"] = [{"id": r[2], "poste": r[0], "consigne": wanted[r[2]]} for r in roles if wanted.get(r[2])]
        p.pop("erreur", None)
        write_orders(c, a)
    except Exception as e:
        p["erreur"] = str(e)[:200]

def retry(c):
    for a, p in c["poles"].items():
        if not p["employes"]:
            decline(c, a)
    c["speaker"], c["status"] = "", "distribuées"
    save(c)
    busy.release()

def run(c):
    try:
        order = c["order"]
        managers = [a for a in M.MANAGERS if team(a)]
        c["speaker"] = M.CEO
        save(c)
        data = ask_json(M.CEO, c["id"], "%s\nPlan stratégique : %s\nOrdre de {OWNER} : %s\n\nTu es le CEO. Fixe le cap et donne UNE consigne à chacun de ces pôles : %s. "
                           'Réponds UNIQUEMENT en JSON : {"cap":"2 phrases","consignes":[{"agent":"id","consigne":"...","livrable":"résultat vérifiable","echeance":"..."}]}'
                           % (M.RULES, M.PLAN, order, ", ".join(managers)), 900)
        c["cap"] = str(data.get("cap", ""))
        for x in data.get("consignes", []):
            if x.get("agent") in managers:
                c["poles"][x["agent"]] = {k: str(x.get(k, "")) for k in ("consigne", "livrable", "echeance")}
                c["poles"][x["agent"]]["employes"] = []
        for a, p in c["poles"].items():
            decline(c, a)
        c["status"] = "distribuées"
    except Exception as e:
        c["status"], c["erreur"] = "échec", str(e)[:200]
    c["speaker"] = ""
    save(c)
    busy.release()

def delivered(a, e, since):
    f = os.path.join(folder(a), "livrables", slug(e["id"]) + ".md")
    return f if os.path.isfile(f) and os.path.getsize(f) and os.path.getmtime(f) >= since else None

def wait_files(a, p, limit=1500):
    end = time.time() + limit
    while time.time() < end:
        if all(delivered(a, e, p["lancee"] / 1000 - 1) for e in p["employes"]):
            p["production"] = "terminée"
            return
        time.sleep(15)
    p["production"] = "incomplète"
    p["erreur"] = "Tous les livrables ne sont pas arrivés dans le délai."

def produce(c, a):
    p = c["poles"][a]
    try:
        c["speaker"], p["production"] = a, "en cours"
        p["lancee"] = int(time.time() * 1000)
        p.pop("erreur", None)
        save(c)
        try:
            p["compte_rendu"] = M.ask(a, c["id"] + "-prod", "{OWNER} lance la production des consignes écrites dans %s/CONSIGNES.md. "
                                  "Fais travailler tes employés (sessions_spawn, 2 au plus en même temps) ; chacun écrit son livrable au chemin indiqué. "
                                  "Contrôle les fichiers. UNIQUEMENT de la préparation : rien à publier, envoyer, signer, programmer ou dépenser. "
                                  "N'invente aucun fait ni chiffre. Réponds en français : fait / non fait / bloqué." % folder(a), 1800)[:1500]
            p["production"] = "terminée"
        except RuntimeError as e:
            if str(e) != "réponse vide":
                raise
            # le manager attend ses employés : ils continuent en arrière-plan, on guette leurs fichiers
            wait_files(a, p)
    except Exception as e:
        p["production"], p["erreur"] = "échec", str(e)[:200]
    c["speaker"] = ""
    save(c)
    busy.release()

def action(data):
    kind, text = data.get("kind"), str(data.get("text", "")).strip()[:2000]
    if not busy.acquire(blocking=False):
        raise ValueError("Une distribution ou une production est déjà en cours.")
    try:
        if kind == "cascade" and text:
            c = {"id": "c-" + time.strftime("%Y%m%d-%H%M%S"), "order": text, "status": "en cours", "speaker": "", "cap": "", "poles": {}}
            if load():
                os.replace(STATE, os.path.join(M.DIR, "consignes-%s.json" % load()["id"]))
            save(c)
            threading.Thread(target=run, args=(c,), daemon=True).start()
        elif kind == "retry" and load():
            threading.Thread(target=retry, args=(load(),), daemon=True).start()
        elif kind == "produce" and (load() or {}).get("poles", {}).get(data.get("agent"), {}).get("employes"):
            threading.Thread(target=produce, args=(load(), data["agent"]), daemon=True).start()
        else:
            raise ValueError("Action impossible.")
    except Exception:
        busy.release()
        raise

def info():
    """Ajoute à chaque tâche son livrable, seulement si le fichier existe et date de cette distribution."""
    c = load()
    if not c:
        return None
    since = time.mktime(time.strptime(c["id"][2:], "%Y%m%d-%H%M%S"))
    for a, p in c["poles"].items():
        for e in p["employes"]:
            f = delivered(a, e, since)
            if f:
                with open(f, errors="replace") as h:
                    e["preuve"] = {"fichier": f.replace(os.path.expanduser("~"), "~"), "at": int(os.path.getmtime(f) * 1000), "extrait": h.read(3000)}
    # un redémarrage du QG interrompt le travail : ne pas afficher « en cours » à tort
    if not busy.locked():
        c["speaker"] = ""
        if c["status"] == "en cours":
            c["status"] = "interrompue"
        for p in c["poles"].values():
            if p.get("production") == "en cours":
                p["production"] = "interrompue"
    return c
