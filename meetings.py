"""Réunions : le QG fait parler les agents un par un (pour ménager la machine)."""
import json, os, re, sqlite3, subprocess, threading, time
import config

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "meetings")
REQUEST = os.path.join(DIR, "demande-ceo.txt")
PLAN = os.path.join(HERE, "PLAN.md")
CEO, MANAGERS, NAMES, OWNER, AGENCY = "", [], {}, "le fondateur", "l'agence"

def reload():
    """Relit la configuration créée par l'assistant de démarrage."""
    global CEO, OWNER, AGENCY
    c = config.load()
    if not c:
        return False
    CEO, OWNER, AGENCY = c["ceo"], c["owner"], c["agency"]
    MANAGERS[:] = [p["id"] for p in c["poles"] if p["id"] != CEO]
    NAMES.clear()
    NAMES.update({p["id"]: p["short"] for p in c["poles"]})
    return True

reload()
EVERY = 14 * 86400
os.makedirs(DIR, exist_ok=True)
lock = threading.RLock()
turn = threading.Lock()
BUSY = ("en cours", "distribution")
SPEAK, BUDGET = 150, 15 * 60   # secondes : par prise de parole, et pour tout le tour de table
INBOX, HURRY = [], threading.Event()   # interventions de {OWNER} pendant que les managers parlent

def path(mid):
    return os.path.join(DIR, mid + ".json")

def save(m):
    with lock:
        with open(path(m["id"]) + ".tmp", "w") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        os.replace(path(m["id"]) + ".tmp", path(m["id"]))

ACTIVE = os.path.join(DIR, "actif.txt")   # conversation rouverte par {OWNER}, ou "nouvelle" (fil vide)

def activate(mid):
    with lock:
        if mid:
            with open(ACTIVE, "w") as f:
                f.write(mid)
        elif os.path.exists(ACTIVE):
            os.remove(ACTIVE)

def latest():
    with lock:
        if os.path.exists(ACTIVE):
            with open(ACTIVE) as f:
                chosen = f.read().strip()
            if chosen == "nouvelle":
                return None
            if os.path.exists(path(chosen)):
                with open(path(chosen)) as f:
                    return json.load(f)
        names = sorted(n for n in os.listdir(DIR) if n.startswith("r-") and n.endswith(".json"))
        if not names:
            return None
        with open(os.path.join(DIR, names[-1])) as f:
            return json.load(f)

def say(m, who, text):
    m["messages"].append({"who": who, "text": text, "at": int(time.time() * 1000)})
    save(m)

def texts(o):
    if isinstance(o, dict):
        if isinstance(o.get("payloads"), list):
            return [p["text"] for p in o["payloads"] if isinstance(p, dict) and p.get("text")]
        for v in o.values():
            found = texts(v)
            if found:
                return found
    return []

def ask(agent, mid, message, timeout=600, grace=120):
    binary = config.openclaw_bin()
    env = dict(os.environ, PATH=os.path.dirname(binary) + ":" + os.environ.get("PATH", ""))
    message = message.replace("{OWNER}", OWNER).replace("{AGENCY}", AGENCY)
    lang = (config.load() or {}).get("lang", "fr")
    if lang != "fr":
        message += "\nIMPORTANT: reply in %s." % {"en": "English", "zh": "Chinese", "es": "Spanish", "he": "Hebrew", "ar": "Arabic",
                                              "ru": "Russian", "de": "German", "it": "Italian"}.get(lang, "English")
    cmd = [binary, "agent", "--agent", agent, "--session-key", "agent:%s:reunion-%s" % (agent, mid),
           "--timeout", str(timeout), "--json", "--message", message]
    with turn:
        for attempt in range(3):
            began = time.time()
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + grace, env=env, cwd=HERE)
            # OpenClaw échoue parfois avant de démarrer l'agent : seul ce cas rapide est relancé sans risque de doublon
            if not (r.returncode and "MCP runtime cleanup could not confirm closure" in r.stderr + r.stdout and time.time() - began < 60):
                break
            time.sleep(15)
    start = r.stdout.find("{")
    if r.returncode or start < 0:
        noise = ("Retrying with", "MCP runtime cleanup", "plugins/cleanup", "trace-warnings", "Warning:")
        lines = [x for x in (r.stderr + "\n" + r.stdout).splitlines() if x.strip() and not any(n in x for n in noise)]
        raise RuntimeError("\n".join(lines)[-300:] or "erreur passagère d'OpenClaw")
    out = "\n".join(texts(json.JSONDecoder().raw_decode(r.stdout[start:])[0])).strip()
    if not out:
        raise RuntimeError("réponse vide")
    return out

LIMIT, KEEP = 6000, 8   # tokens (environ 4 caractères) avant résumé ; derniers messages gardés mot pour mot

def lines(messages):
    return "\n".join("%s : %s" % (OWNER if x["who"] == "Owner" else NAMES.get(x["who"], x["who"]), x["text"]) for x in messages)

def transcript(m):
    recent = lines(m["messages"][m.get("compacted", 0):])[-7000:]
    return ("Résumé des échanges anciens :\n%s\nDerniers échanges :\n%s" % (m["summary"], recent)) if m.get("summary") else recent

def compact(m):
    """Résume les vieux messages quand la conversation devient longue ; l'historique reste entier."""
    start, end = m.get("compacted", 0), len(m["messages"]) - KEEP
    if end <= start or len(lines(m["messages"][start:])) // 4 <= LIMIT:
        return
    try:
        m["summary"] = ask(CEO, "%s-resume-%d" % (m["id"], end), "Tâche de résumé uniquement, aucune action. Fusionne en 400 mots maximum, "
                           "sous les rubriques : Objectif, Décisions, Faits et chiffres cités, Tâches ouvertes, Préférences de {OWNER}. "
                           "N'invente rien.\nRésumé existant :\n%s\nNouveaux échanges :\n%s" % (m.get("summary") or "(aucun)", lines(m["messages"][start:end])[-60000:]))
        m["compacted"] = end
        save(m)
    except Exception:
        pass   # retenté au message suivant

RULES = ("RÉUNION {AGENCY} : discussion uniquement. N'exécute aucune action : rien à publier, envoyer, modifier "
         "ou programmer, pas de navigateur. Ne présente rien comme fait sans preuve. Réponds en français. "
         "Si un schéma aide, ajoute un bloc ```schema avec une flèche par ligne (Départ -> Arrivée : légende), 12 lignes maximum, "
         "puis ``` ; pour comparer, un tableau avec des barres verticales |.")

def drain(m):
    while INBOX:
        say(m, "Owner", INBOX.pop(0))

def round_table(m):
    """Tour de table sous maître du temps : temps limité par personne et au total, personne ne bloque les autres."""
    HURRY.clear()
    m.update(status="en cours", deadline=int((time.time() + BUDGET) * 1000), speak=SPEAK)
    save(m)
    heard, late = 0, False
    for a in MANAGERS:
        drain(m)
        left = m["deadline"] / 1000 - time.time()
        if HURRY.is_set() or left < 30:
            late = True
            say(m, "système", "Maître du temps : on s'arrête là et on conclut. %d pôles sur %d ont parlé." % (heard, len(MANAGERS)))
            break
        m["speaker"], m["since"] = a, int(time.time() * 1000)
        save(m)
        try:
            limit = int(min(SPEAK, left))
            out = ask(a, m["id"], "%s\nPlan stratégique : %s\nÉchanges jusqu'ici :\n%s\n\nTu es le manager du pôle %s. "
                      "Le maître du temps te donne un tour court : n'utilise aucun outil, ne redis pas ce qui a été dit, fais avancer vers une décision. "
                      "Première ligne exactement « À : <nom> » : de préférence le pôle dont tu complètes ou contestes l'idée, {OWNER} seulement pour une décision. Puis 60 mots maximum. "
                      "Dernière ligne exactement « IDÉE : <ta proposition en 12 mots maximum> »."
                      % (RULES, PLAN, transcript(m), NAMES[a]), limit, grace=20)
            say(m, a, out[:900])
            heard += 1
        except subprocess.TimeoutExpired:
            say(m, "système", "Maître du temps : temps écoulé pour %s, on passe au suivant." % NAMES[a])
        except Exception as e:
            say(m, "système", "%s n'a pas pu répondre : %s" % (NAMES[a], str(e)[:200]))
    drain(m)
    if late:
        return conclude(m)
    m["speaker"], m["status"] = "", "à toi"
    save(m)

def conclude(m):
    m["status"], m["speaker"] = "en cours", CEO
    save(m)
    try:
        out = ask(CEO, m["id"], "%s\nPlan stratégique : %s\nÉchanges :\n%s\n\nTu es le CEO. Conclus. Réponds UNIQUEMENT en JSON : "
                  '{"resume":"3 phrases","missions":[{"agent":"id parmi %s","poste":"poste employé","titre":"court",'
                  '"details":"résultat attendu et limites"}]}. 6 missions maximum, concrètes et vérifiables.'
                  % (RULES, PLAN, transcript(m), ", ".join(MANAGERS + [CEO])))
        data = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        m["missions"] = [{"agent": x["agent"], "poste": str(x.get("poste", "")), "titre": str(x["titre"]),
                          "details": str(x.get("details", "")), "etat": "proposée"}
                         for x in data.get("missions", [])[:6] if x.get("agent") in MANAGERS + [CEO]]
        say(m, CEO, str(data.get("resume", "")))
        m["status"] = "à valider"
    except Exception as e:
        say(m, "système", "Conclusion impossible : " + str(e)[:200])
        m["status"] = "à toi"
    m["speaker"] = ""
    save(m)

def distribute(m):
    for x in m["missions"]:
        x["etat"], m["speaker"] = "en cours", x["agent"]
        save(m)
        try:
            report = ask(x["agent"], m["id"] + "-mission", "Mission décidée en réunion et validée par {OWNER} : %s\n%s\n"
                         "Réalise-la dans ton périmètre. Cette validation n'ajoute AUCUNE autorisation : tes règles restent ; "
                         "toute publication, envoi ou dépense hors automatisation déjà autorisée reste à valider. Si utile, "
                         "répartis entre tes sous-agents (poste principal : « %s »). Termine par : fait / non fait / bloqué."
                         % (x["titre"], x["details"], x["poste"]), 900)
            x["etat"] = "compte rendu reçu"
            say(m, x["agent"], "Mission « %s » :\n%s" % (x["titre"], report[:1500]))
        except Exception as e:
            x["etat"] = "échec"
            say(m, "système", "Mission « %s » non réalisée : %s" % (x["titre"], str(e)[:200]))
    m["speaker"], m["status"] = "", "terminée"
    save(m)

def status_of(agent):
    """État réel des missions de l'agent, lu dans OpenClaw, pour qu'il puisse l'expliquer."""
    out = []
    try:
        db = sqlite3.connect("file:%s?mode=ro" % config.state_db(), uri=True, timeout=2)
        try:
            for name, state in db.execute("select name, state_json from cron_jobs where enabled=1 and agent_id=?", (agent,)):
                st = json.loads(state or "{}")
                st = st.get("state", st)
                err = re.sub(r"[A-Za-z0-9_\-]{40,}|\S+@\S+", "[masqué]", str(st.get("lastError") or ""))[:220]
                out.append("- %s : dernier résultat %s%s" % (name, st.get("lastRunStatus") or "jamais lancée",
                                                           " (" + err + ")" if st.get("lastRunStatus") == "error" else ""))
        finally:
            db.close()
    except Exception:
        return "état indisponible"
    return "\n".join(out) or "aucune mission programmée"

def ask_one(m, a, act=False):
    m["status"], m["speaker"] = "en cours", a
    save(m)
    compact(m)
    try:
        if act:
            head = ("Conversation {AGENCY}. {OWNER} t'autorise à DÉCIDER et à AGIR dans ton périmètre pour son dernier message. "
                    "Cela n'ajoute aucune autorisation : tes règles, limites et validations restent ; toute publication, envoi ou "
                    "dépense non déjà autorisée reste à valider. Ne présente rien comme fait sans preuve. Réponds en français.")
            tail = "Prends les décisions utiles, exécute, puis rends compte : décidé / fait / non fait / bloqué."
        else:
            head, tail = RULES, "Réponds à son dernier message et dis ce que tu décides, 8 lignes maximum (hors schéma ou tableau)."
        head += ("\nÉtat de tes missions programmées (le tableau de bord t'affiche « bloqué » si le dernier résultat est une erreur) :\n"
                 + status_of(a) + "\nExplique simplement, sans jargon.")
        say(m, a, ask(a, m["id"], "%s\nPlan stratégique : %s\nÉchanges :\n%s\n\n{OWNER} s'adresse à toi seul (%s). %s"
                      % (head, PLAN, transcript(m), NAMES[a], tail), 900 if act else 600))
    except Exception as e:
        say(m, "système", "%s n'a pas pu répondre : %s" % (NAMES[a], str(e)[:200]))
    m["speaker"], m["status"] = "", "à toi"
    save(m)

def start(reason, origin="Owner"):
    with lock:
        cur = latest()
        if cur and cur["status"] in BUSY:
            raise ValueError("Une réunion est déjà en cours.")
        mid = "r-" + time.strftime("%Y%m%d-%H%M%S")
        m = {"id": mid, "reason": reason, "origin": origin, "status": "en cours", "speaker": "",
             "started": int(time.time() * 1000), "messages": [], "missions": []}
        say(m, "Owner" if origin == "Owner" else CEO, "Ordre du jour : " + reason)
        activate(None)
    threading.Thread(target=round_table, args=(m,), daemon=True).start()

def action(data):
    kind, text = data.get("kind"), str(data.get("text", "")).strip()[:2000]
    if kind == "start":
        if not text:
            raise ValueError("Indique la raison de la réunion.")
        return start(text)
    if kind in ("intervene", "hurry"):
        m = latest()
        if not m or m["status"] != "en cours" or m.get("private"):
            raise ValueError("Aucun tour de table en cours.")
        if kind == "hurry":
            HURRY.set()
        elif text:
            INBOX.append(text)
        return
    with lock:
        m = latest()
        if kind == "ask" and text and data.get("agent") in NAMES and (not m or m["status"] == "terminée"):
            mid = "r-" + time.strftime("%Y%m%d-%H%M%S")
            m = {"id": mid, "reason": text, "origin": "Owner", "status": "à toi", "speaker": "", "private": True,
                 "started": int(time.time() * 1000), "messages": [], "missions": []}
            activate(None)
        if not m or m["status"] in BUSY:
            raise ValueError("Attends que les agents aient fini de parler.")
        if kind == "ask" and text and data.get("agent") in NAMES and m["status"] in ("à toi", "à valider"):
            who = data["agent"]
            say(m, "Owner", "@%s %s" % (NAMES[who], text))
            m["status"] = "en cours"
            save(m)
            threading.Thread(target=ask_one, args=(m, who, data.get("act") is True), daemon=True).start()
            return
        if kind == "edit" and text and isinstance(data.get("index"), int) and 0 <= data["index"] < len(m["messages"]):
            msg = m["messages"][data["index"]]
            if msg["who"] != "Owner":
                raise ValueError("Seuls tes messages sont modifiables.")
            msg["text"], msg["edited"] = text, int(time.time() * 1000)
            return save(m)
        if kind == "drop" and m["status"] == "à valider" and isinstance(data.get("index"), int) and 0 <= data["index"] < len(m["missions"]):
            m["missions"].pop(data["index"])
            return save(m)
        if kind == "reply" and text and m.get("private") and m["status"] == "à toi":
            # tête-à-tête : sans « @ », la suite reste avec le même agent
            last = next((x["who"] for x in reversed(m["messages"]) if x["who"] in NAMES), None)
            if last:
                say(m, "Owner", text)
                m["status"] = "en cours"
                save(m)
                threading.Thread(target=ask_one, args=(m, last), daemon=True).start()
                return
        if kind == "reply" and text and m["status"] in ("à toi", "à valider"):
            say(m, "Owner", text)
            target = round_table
        elif kind == "conclude" and m["status"] == "à toi":
            target = conclude
        elif kind == "validate" and m["status"] == "à valider" and m["missions"]:
            target = distribute
        elif kind == "close":
            m["status"] = "terminée"
            return save(m)
        else:
            raise ValueError("Action impossible à cette étape.")
        m["status"] = "distribution" if target is distribute else "en cours"
        save(m)
    threading.Thread(target=target, args=(m,), daemon=True).start()

def scheduler():
    """Réunion tous les 15 jours environ (14 j), ou sur demande écrite du CEO."""
    state = os.path.join(DIR, "calendrier.json")
    if not os.path.exists(state):
        with open(state, "w") as f:
            json.dump({"next": time.time() + EVERY}, f)
    while True:
        try:
            if os.path.exists(REQUEST):
                with open(REQUEST) as f:
                    reason = f.read().strip()[:2000]
                if reason:
                    start(reason, "CEO")
                os.remove(REQUEST)
            with open(state) as f:
                due = json.load(f)["next"]
            if time.time() >= due:
                start("Point périodique : résultats, blocages, priorités des 15 prochains jours.", "CEO")
                with open(state, "w") as f:
                    json.dump({"next": time.time() + EVERY}, f)
        except Exception:
            pass
        time.sleep(30)

def history(before=None, limit=3):
    """Discussions antérieures à `before`, de la plus ancienne à la plus récente."""
    names = sorted(n for n in os.listdir(DIR) if n.startswith("r-") and n.endswith(".json"))
    if before:
        names = [n for n in names if n[:-5] < before]
    out = []
    for n in names[-limit:]:
        with open(os.path.join(DIR, n)) as f:
            m = json.load(f)
        out.append({k: m.get(k) for k in ("id", "reason", "started", "messages")})
    return {"items": out, "more": len(names) > limit}

def info():
    nxt = None
    try:
        with open(os.path.join(DIR, "calendrier.json")) as f:
            nxt = int(json.load(f)["next"] * 1000)
        with open(PLAN) as f:
            plan = f.read()
    except OSError:
        plan = ""
    m = latest()
    if m and m["status"] in BUSY and not turn.locked() and time.time() * 1000 - m["messages"][-1]["at"] > 1200000:
        m["status"], m["speaker"] = "à toi", ""
        save(m)
    return {"current": m, "next": nxt, "plan": plan, "managers": [CEO] + MANAGERS}
