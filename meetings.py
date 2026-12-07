"""Réunions : le QG fait parler les agents un par un (pour ménager la machine)."""
import json, os, re, sqlite3, subprocess, threading, time
import config
import trace_qg

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "meetings")
REQUEST = os.path.join(DIR, "demande-ceo.txt")
PLAN = os.path.join(HERE, "PLAN.md")
CEO, MANAGERS, NAMES, OWNER, AGENCY = "", [], {}, "le fondateur", "l'agence"
ALIAS, PERSO = {}, ""   # PERSO : agent privé exclu des documents partagés (aucun par défaut)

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
    ALIAS.clear()
    ALIAS.update({a: r"(?i:\b%s)" % re.escape(n) for a, n in NAMES.items()})
    return True

reload()
FETCH = re.compile(r"(?i)\b(va|allez|pars|file|cours)\s+(me\s+|nous\s+)?(chercher|trouver|r[ée]cup[ée]rer)|\bfai[st]\s+(le\s+|la\s+)?venir|\bram[eè]ne|\binvite|\bappelle")
LEAVE = re.compile(r"(?i)\b(sors|sortez|quitte|quittez)\b")


def movement(m, text, agent=None):
    """« X, sors et va me chercher Y » : X sort, revient avec Y qui rejoint la table. « X, sors de la réunion » : X quitte la table.
    Renvoie la liste des pôles qui viennent d'entrer."""
    present = m.setdefault("managers", [])
    f = FETCH.search(text)
    joined = []
    if f:
        after = text[f.start():]
        joined = [a for a, rx in ALIAS.items() if a != agent and a != CEO and a not in present and re.search(rx, after)]
        by = agent or next((a for a in present if re.search(ALIAS.get(a, "$^"), text[:f.start()])), None)
        # un membre d'équipe (« va me chercher ton scénariste ») : d'abord l'équipe de celui qui y va
        for t in [team(by or "")] + [team(x) for x in present + [CEO]]:
            for eid, poste, _ in t:
                if eid not in present and eid not in joined and norm(poste) and re.search(r"\b%s" % re.escape(norm(poste)), norm(after)):
                    joined.append(eid)
        for a in joined:
            present.append(a)
            m.setdefault("arrives", {})[a] = by or ""
        if joined:
            names = ", ".join(label(a) for a in joined)
            verb = "qui rejoignent" if len(joined) > 1 else "qui rejoint"
            names = " et ".join([", ".join(label(a) for a in joined[:-1]), label(joined[-1])]) if len(joined) > 1 else names
            say(m, "système", ("%s sort de la salle et revient avec %s, %s la réunion." % (label(by), names, verb)) if by
                else "%s %s la réunion." % (names, "rejoignent" if len(joined) > 1 else "rejoint"))
        return joined
    if LEAVE.search(text) and agent and agent in present and re.search(r"(?i)r[ée]union|salle|table|\bsors\b|sortez", text):
        present.remove(agent)
        say(m, "système", "%s quitte la réunion." % label(agent))
    return joined


def welcome(m, joined):
    """Hors tour de table : chaque nouvel arrivant écoute ce qui s'est dit puis donne son avis."""
    for a in joined:
        m["status"], m["speaker"], m["since"] = "en cours", a, int(time.time() * 1000)
        save(m)
        try:
            out = ask(a, m["id"], "%s\nPlan stratégique : %s\nÉchanges jusqu'ici :\n%s\n\n%s%s"
                      % (RULES, PLAN, transcript(m), arrival_role(m, a), team_rule(a)), SPEAK, grace=20)
            speak(m, a, out)
        except Exception as e:
            say(m, "système", "%s n'a pas pu répondre : %s" % (label(a), str(e)[:200]))
    m["speaker"], m["status"] = "", "à toi"
    save(m)


def arrival_role(m, a):
    by = (m.get("arrives") or {}).get(a)
    return ("Tu es %s. Tu viens d'ENTRER dans la réunion : %s parce que le sujet te concerne. "
            "Dis bonjour en une phrase, montre que tu as compris où en est la discussion, puis donne ton avis d'expert, à l'oral, "
            "en réagissant nommément à ce qui a été dit. 110 mots maximum, aucun outil. "
            "Première ligne exactement « À : <nom> ». Dernière ligne exactement « IDÉE : <ta proposition en 12 mots maximum> »."
            % (label(a), ("%s est venu te chercher" % label(by)) if by else "Owner t'a fait venir"))
EVERY = 14 * 86400
os.makedirs(DIR, exist_ok=True)
lock = threading.RLock()
turn = threading.Lock()
BUSY = ("en cours", "distribution")
PERIODIQUE = True
SPEAK, BUDGET = 150, 25 * 60   # secondes : par prise de parole, et pour toute la réunion
INBOX, HURRY = [], threading.Event()   # interventions de {OWNER} pendant que les managers parlent

def path(mid):
    return os.path.join(DIR, mid + ".json")

def _remplir(o):
    """Remplace {OWNER} et {AGENCY} sans recréer les listes ni les dictionnaires : les références en cours restent valables."""
    if isinstance(o, str):
        return o.replace("{OWNER}", OWNER).replace("{AGENCY}", AGENCY)
    if isinstance(o, dict):
        for k in list(o):
            o[k] = _remplir(o[k])
    elif isinstance(o, list):
        o[:] = [_remplir(x) for x in o]
    return o

def save(m):
    with lock:
        for k in list(m):
            if k != "messages":
                m[k] = _remplir(m[k])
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

def say(m, who, text, **extra):
    text = str(text).replace("{OWNER}", OWNER).replace("{AGENCY}", AGENCY)
    m["messages"].append(dict({"who": who, "text": text, "at": int(time.time() * 1000)}, **extra))
    save(m)
    try:
        mirror(m, who, text, extra)
    except Exception:
        pass   # la copie vers OpenClaw ne doit jamais bloquer la discussion


def _copier(agent, texte):
    trace_qg.note(agent, _remplir(texte))


def mirror(m, who, text, extra):
    """Tête-à-tête et apartés recopiés dans la page OpenClaw de l'agent concerné."""
    if who in ("Owner", "système") or not known(who):
        return
    stamp = time.strftime("%d/%m %H:%M")
    if extra.get("kind") == "rapport":
        _copier(who, "**📄 Résumé remis à {OWNER} — QG, %s** (%s)\n\n%s" % (stamp, extra["rapport"].get("nom"), text))
        return
    if extra.get("kind") == "reponse":
        boss = extra.get("to")
        q = next((x["text"] for x in reversed(m["messages"][:-1]) if x.get("kind") == "consulte" and x.get("to") == who), "")
        _copier(who, "**📞 Consultation par %s — QG, %s**\n\n**Question :** %s\n\n**Ma réponse :** %s" % (label(boss), stamp, q, text))
        _copier(boss, "**📞 J'ai consulté %s — QG, %s**\n\n**Ma question :** %s\n\n**Sa réponse :** %s" % (label(who), stamp, q, text))
    elif m.get("private") and not extra.get("kind"):
        q = next((x["text"] for x in reversed(m["messages"][:-1]) if x["who"] == "Owner"), "")
        _copier(who, "**💬 Conversation avec {OWNER} — QG, %s**\n\n**{OWNER} :** %s\n\n**Ma réponse :** %s" % (stamp, q, text))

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
    return "\n".join("%s%s : %s" % (label(x["who"]) if x["who"] not in ("Owner", "système") else x["who"],
                                     " → %s (aparté)" % label(x["to"]) if x.get("kind") in ("consulte", "reponse") else "", x["text"]) for x in messages)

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

def _teams():
    """Manager -> [[poste, rôle, id], …] d'après la configuration."""
    return {p["id"]: p["team"] for p in (config.load() or {}).get("poles", [])}

def staff():
    """Employés connus du QG : id -> (poste, manager)."""
    return {it[2]: (it[0], m) for m, items in _teams().items() for it in items if len(it) > 2}

def known(a):
    return a in NAMES or a in staff()

def label(a):
    if a in NAMES:
        return NAMES[a]
    t = staff().get(a)
    return "%s (%s)" % (t[0], NAMES.get(t[1], t[1])) if t else a

def boss_of(a):
    """N+1 d'un agent : le manager pour un employé, le CEO pour un manager."""
    t = staff().get(a)
    return t[1] if t else (CEO if a in MANAGERS else None)

def workspace(a):
    try:
        with open(os.path.join(config.HOME, "openclaw.json")) as f:
            sec = json.load(f).get("agents", {})
        e = (sec.get("entries") or {x["id"]: x for x in sec.get("list", [])}).get(a) or {}
        return e.get("workspace") or ""
    except (OSError, ValueError):
        return ""

def notify_boss(m, a, brief):
    """Mission validée par {OWNER} à la fin d'un tête-à-tête : le responsable direct (et le CEO en copie) reçoit le brief.
    Un agent privé (PERSO) garde son brief : rien n'est transmis au reste de l'agence."""
    b = boss_of(a)
    stamp = time.strftime("%d/%m/%Y %H:%M")
    titre = re.sub(r"\*\*|__|^\s*#+\s*|`", "", brief.strip().split("\n")[0]).strip()[:90]
    # la même mission (même agent, même titre) ne crée jamais une deuxième carte : on met la première à jour
    avant = next((x for x in m.setdefault("missions", []) if x.get("direct") and x.get("agent") == a and norm(x.get("titre", "")) == norm(titre)), None)
    fois = (avant.get("fois", 1) + 1) if avant else 1
    if avant:
        m["missions"].remove(avant)
    m["missions"].append({"agent": a, "poste": label(a), "titre": titre, "details": brief[:900], "fois": fois,
                          "etat": "validée par Owner", "direct": True, "boss": b or "", "at": int(time.time() * 1000)})
    cibles = [a] if a == PERSO else [CEO] if b in (None, CEO) else [b, CEO]
    for x in cibles:
        space = workspace(x)
        if not space:
            continue
        try:
            with open(os.path.join(space, "DEMANDES-DIRECTES.md"), "a") as f:
                f.write("\n## %s — Mission validée par {OWNER} avec %s%s\n%s\nÀ faire : %s\n"
                        % (stamp, label(a), "" if x in (a, b) else " (copie pour le CEO ; responsable direct : %s)" % label(b), brief[:1500],
                           "réalise-la dans ton périmètre." if x == a else "intègre-la au travail de l'équipe, appuie l'agent si besoin et vérifie le résultat."))
        except OSError:
            pass
    return b


def validate_brief(m, a):
    """Owner clique « Valider la mission » : l'agent rédige le brief, son responsable est informé, puis l'agent RÉALISE la mission."""
    m["status"], m["speaker"] = "en cours", a
    save(m)
    try:
        brief = ask(a, m["id"], "Owner vient de VALIDER la mission dont vous avez parlé. Échanges :\n%s\n\nRédige le brief de mission tel que tu l'as compris, "
                    "en français, 8 lignes maximum : 1re ligne = titre court de la mission ; puis Objectif, Livrable attendu, Échéance, "
                    "Premières étapes, Points que {OWNER} devra valider. N'exécute rien pour ce message. N'invente rien qui n'a pas été dit."
                    % transcript(m), 600).strip()
        say(m, a, brief)
        b = notify_boss(m, a, brief)
        suite = "" if a == PERSO else " %s a reçu le brief%s." % (label(b) if b else "Le CEO", "" if b in (None, CEO) else " (CEO en copie)")
        say(m, "système", "Mission validée.%s %s se met au travail maintenant et te rend compte ici." % (suite, label(a)))
    except Exception as e:
        say(m, "système", "%s n'a pas pu rédiger le brief : %s" % (label(a), str(e)[:200]))
        m["speaker"], m["status"] = "", "à toi"
        return save(m)
    x = m["missions"][-1]
    x["etat"] = "en cours"
    save(m)
    try:
        out = ask(a, m["id"] + "-mission", "Mission VALIDÉE par {OWNER}, à réaliser maintenant :\n%s\n\nContexte :\n%s\n\nRéalise-la dans ton périmètre, avec tes outils%s. "
                  "Cette validation n'ajoute AUCUNE autorisation : tes règles, limites et validations restent ; toute publication, candidature, envoi nouveau, "
                  "engagement ou dépense non déjà autorisé reste à valider. Ne présente rien comme fait sans preuve. Réponds en français : fait / non fait / bloqué, "
                  "chemins des fichiers produits ou modifiés, et ce que {OWNER} doit encore décider."
                  % (brief, transcript(m)[-3500:], " et ton équipe" if team(a) else ""), 1500)
        x["etat"] = "compte rendu reçu"
        converse(m, a, out, 2500)
    except Exception as e:
        if str(e) == "réponse vide":
            x["etat"] = "confiée à l'équipe"
            say(m, "système", "%s a confié le travail, qui continue en arrière-plan. Vérifie les livrables avant de le considérer fait." % label(a))
        else:
            x["etat"] = "échec"
            say(m, "système", "%s n'a pas pu réaliser la mission : %s" % (label(a), str(e)[:200]))
    m["speaker"], m["status"] = "", "à toi"
    save(m)

def drain(m):
    """Ajoute les interventions de {OWNER} ; renvoie ceux qu'il a interpellés avec @."""
    targets = []
    while JOIN:
        add(m, JOIN.pop(0))
    while INBOX:
        text, agent = INBOX.pop(0)
        if agent:
            say(m, "Owner", "@%s %s" % (label(agent), text))
            if movement(m, text, agent) or (LEAVE.search(text) and agent not in m.get("managers", [])):
                continue   # un ordre de déplacement, pas une question
            targets.append(agent)
            if agent != anim(m) and agent not in m.setdefault("managers", []):
                m["managers"].append(agent)   # interpellé : il rejoint la table
        else:
            say(m, "Owner", text)
            movement(m, text)
    return targets

GENERAL = re.compile(r"\bAG\b|(?i:assembl[ée]e g[ée]n[ée]rale|tous les (managers|p[ôo]les)|tout le monde|toute l.[ée]quipe|point p[ée]riodique)")

# en cours de réunion, seule une demande explicite élargit la table (« que tout le monde ait fini » n'en est pas une)
EVERYONE = re.compile(r"\bAG\b|(?i:assembl[ée]e g[ée]n[ée]rale|(convoque[rz]?|r[ée]uni[st]|fai[st] venir) (tout le monde|tous les (managers|p[ôo]les)|toute l.[ée]quipe))")
CLOSING = re.compile(r"(?i)^\W*(on |je )?(cl[oô]ture|cl[oô]s|termine|l[èe]ve)[rz]? (la )?(r[ée]union|s[ée]ance)|^\W*(r[ée]union|s[ée]ance) (termin[ée]e|close|lev[ée]e)")

def choose(m):
    """AG : tous les managers. Sinon le CEO ne convoque que les pôles utiles au sujet."""
    if GENERAL.search(m["reason"]):
        m["managers"], m["pourquoi"] = list(MANAGERS), "Assemblée générale : tous les pôles."
        return
    m.update(selecting=True, speaker=CEO)
    save(m)
    try:
        out = ask(CEO, m["id"] + "-convocation", "Tâche de convocation uniquement, aucune action. Sujet de la réunion : %s\nPôles : %s\n"
                  "Convoque SEULEMENT les pôles indispensables à ce sujet (2 à 4, 6 au maximum). Réponds UNIQUEMENT en JSON : "
                  '{"participants":["id"],"pourquoi":"une phrase simple"}'
                  % (m["reason"], "; ".join("%s = %s" % (a, NAMES[a]) for a in MANAGERS)), 150, grace=20)
        data = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        chosen = [a for a in MANAGERS if a in data.get("participants", [])][:6]
        if not chosen:
            raise ValueError("aucun pôle reconnu")
        m["managers"], m["pourquoi"] = chosen, str(data.get("pourquoi", ""))[:300]
    except Exception as e:
        # pas de repli sur « tout le monde » : les pôles nommés dans le sujet, sinon on le dit à {OWNER}
        m["managers"] = [a for a in MANAGERS if NAMES[a].lower() in m["reason"].lower()]
        m["pourquoi"] = "Choix automatique impossible (%s)." % str(e)[:80]
    m.pop("selecting", None)
    say(m, CEO, "Je convoque : %s. %s" % (", ".join(NAMES[a] for a in m["managers"]) or "personne", m["pourquoi"]))

def round_table(m):
    """Tour de table sous maître du temps : temps limité par personne et au total, personne ne bloque les autres."""
    HURRY.clear()
    m.update(status="en cours", deadline=int((time.time() + BUDGET) * 1000), speak=SPEAK)
    save(m)
    heard, late = 0, False
    if "managers" not in m:
        choose(m)
        if not m["managers"]:
            m.update(speaker="", status="à toi")
            say(m, "système", "Précise les pôles voulus dans le sujet, ou écris « AG » pour convoquer tout le monde.")
            return
        m["deadline"] = int((time.time() + BUDGET) * 1000)
    if not m.get("opened"):
        m["opened"] = True
        m["speaker"], m["since"] = CEO, int(time.time() * 1000)
        save(m)
        try:
            out = ask(CEO, m["id"], "%s\nPlan stratégique : %s\nÉchanges jusqu'ici :\n%s\n\nTu es le CEO et tu OUVRES la réunion, à l'oral, comme un vrai dirigeant "
                      "devant son comité. Accueille brièvement, reformule le sujet et pourquoi il compte maintenant, annonce 2 ou 3 points à traiter, "
                      "puis donne la parole aux pôles présents (%s) en disant ce que tu attends de chacun. 90 mots maximum, ton naturel, aucun outil. "
                      "Dernière ligne exactement « IDÉE : <l'enjeu de la réunion en 12 mots maximum> »."
                      % (RULES, PLAN, transcript(m), ", ".join(NAMES.get(a, a) for a in m["managers"])), int(min(SPEAK, m["deadline"] / 1000 - time.time())), grace=20)
            say(m, CEO, out[:900])
        except Exception:
            pass
    queue, direct = list(m["managers"]), []
    rounds = [("tour", list(m["managers"]))]
    if len(m["managers"]) > 1:
        rounds.append(("debat", list(m["managers"])))
    phase = rounds.pop(0)[0]
    planned = set(m["managers"])
    while True:
        for target in drain(m):
            if target not in direct:
                direct.append(target)   # une question directe passe avant le tour normal
        for x in m["managers"]:
            if x not in planned:
                planned.add(x)
                queue.insert(0, x)
        queue = [x for x in queue if x in m["managers"]]   # sorti de la salle : il ne parle plus
        if not (queue or direct):
            left = m["deadline"] / 1000 - time.time()
            if rounds and left > 60 * len(m["managers"]) and not HURRY.is_set():
                phase, queue = rounds.pop(0)
                say(m, "système", "Deuxième tour : chacun réagit aux idées des autres et donne son feedback.")
                continue
            break
        left = m["deadline"] / 1000 - time.time()
        if HURRY.is_set() or left < 30:
            late = True
            say(m, "système", "Maître du temps : on s'arrête là et on conclut. %d pôles sur %d ont parlé." % (heard, len(m["managers"])))
            break
        asked = bool(direct)
        a = direct.pop(0) if asked else queue.pop(0)
        if a in (m.get("arrives") or {}) and not m.setdefault("heard", {}).get(a):
            role = arrival_role(m, a)
        elif asked:
            role = ("Owner vient de s'adresser directement à toi (%s) : réponds-lui d'abord, franchement, comme en réunion. 90 mots maximum." % NAMES[a])
        elif phase == "tour":
            role = ("Tu es le manager du pôle %s, expert reconnu de ton domaine. C'est ton tour de parole. Parle à l'oral, à la première personne, "
                    "comme dans un vrai comité de direction : donne TON avis d'expert sur le sujet, ce que tu observes concrètement dans ton pôle "
                    "(faits, chiffres que tu connais vraiment, jamais inventés), ce que tu recommandes et pourquoi. Si un collègue a déjà parlé, "
                    "réagis à lui par son nom (« je rejoins E-mail sur… », « je ne suis pas d'accord avec Instagram parce que… »). "
                    "Partage un savoir-faire utile aux autres pôles. 130 mots maximum, pas de liste à puces, pas de jargon." % NAMES[a])
        else:
            role = ("Deuxième tour, tu es %s. Réagis à ce que les autres ont dit : choisis une ou deux idées d'un collègue, nomme-le, "
                    "dis ce qui te convainc, ce qui t'inquiète, et donne un feedback constructif pour la suite (ce que tu ferais différemment, "
                    "comment ton pôle peut l'aider). Ton naturel, à l'oral. 80 mots maximum." % NAMES[a])
        m["speaker"], m["since"] = a, int(time.time() * 1000)
        save(m)
        try:
            limit = int(min(SPEAK, left))
            out = ask(a, m["id"], "%s\nPlan stratégique : %s\nÉchanges jusqu'ici :\n%s\n\n%s "
                      "N'utilise aucun outil et ne répète pas ce qui a déjà été dit. "
                      "Première ligne exactement « À : <nom> » (le collègue à qui tu réponds surtout, ou {OWNER}, ou « Tous »). "
                      "Dernière ligne exactement « IDÉE : <ta proposition en 12 mots maximum> »."
                      % (RULES, PLAN, transcript(m), role), limit, grace=20)
            say(m, a, out[:1200])
            m.setdefault("heard", {})[a] = True
            heard += 1
        except subprocess.TimeoutExpired:
            say(m, "système", "Maître du temps : temps écoulé pour %s, on passe au suivant." % NAMES[a])
        except Exception as e:
            say(m, "système", "%s n'a pas pu répondre : %s" % (NAMES[a], str(e)[:200]))
    if not late and heard:
        m["speaker"], m["since"] = CEO, int(time.time() * 1000)
        save(m)
        try:
            out = ask(CEO, m["id"], "%s\nPlan stratégique : %s\nÉchanges :\n%s\n\nTu es le CEO. Fais la synthèse à l'oral, comme en fin de comité : "
                      "les points d'accord, les désaccords à trancher, ce que tu retiens de chaque pôle, puis pose à {OWNER} la ou les questions "
                      "qu'il doit trancher avant qu'on distribue les missions. 110 mots maximum, ton naturel. "
                      "Première ligne exactement « À : {OWNER} ». Dernière ligne exactement « IDÉE : <la décision clé à prendre, 12 mots maximum> »."
                      % (RULES, PLAN, transcript(m)), SPEAK, grace=20)
            say(m, CEO, out[:1200])
        except Exception:
            pass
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
        if x.get("direct"):
            continue   # demande directe : déjà traitée et transmise au responsable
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

def ask_one(m, a, act=False, req=None):
    import pole
    m["status"], m["speaker"] = "en cours", a
    save(m)
    voulu = next((x["text"] for x in reversed(m["messages"]) if x["who"] == "Owner"), "")
    if pole.chef(a) and pole.demande(voulu):
        pole.produire(m, a, voulu)
        m["speaker"], m["status"] = "", "à toi"
        save(m)
        return
    compact(m)
    try:
        if act:
            head = ("Conversation {AGENCY}. {OWNER} t'autorise à DÉCIDER et à AGIR dans ton périmètre pour son dernier message. "
                    "Cela n'ajoute aucune autorisation : tes règles, limites et validations restent ; toute publication, envoi ou "
                    "dépense non déjà autorisée reste à valider. Ne présente rien comme fait sans preuve. Réponds en français.")
            tail = "Prends les décisions utiles, exécute, puis rends compte : décidé / fait / non fait / bloqué."
        else:
            head, tail = RULES, ("Réponds à son dernier message comme dans une vraie conversation : clair, direct, concis." if m.get("private") else "Réponds à son dernier message et dis ce que tu décides, 8 lignes maximum (hors schéma ou tableau).")
        head += ("\nÉtat de tes missions programmées (le tableau de bord t'affiche « bloqué » si le dernier résultat est une erreur) :\n"
                 + status_of(a) + "\nExplique simplement, sans jargon.")
        who = ("{OWNER}, le PDG, discute en tête-à-tête avec toi (%s), comme avec un collègue expert de son domaine. "
               "Réponds naturellement, avec ton expertise : pose les questions utiles, propose, challenge si besoin. "
               "Personne d'autre n'est prévenu pendant la discussion : ne dis pas que tu informes ton responsable ou le CEO. "
               "Quand {OWNER} validera la mission avec son bouton, ton responsable recevra le brief." % label(a))
        plan = "(sans objet : recherche d'emploi personnelle de {OWNER})" if a == PERSO else PLAN
        answer = ask(a, m["id"], "%s\nPlan stratégique : %s\nÉchanges :\n%s\n\n%s %s%s%s"
                     % (head, plan, transcript(m), who, tail, equipe_rule() if (m.get("equipe") and a == CEO) else team_rule(a), pole.contexte(a)),
                     900 if act else 600)
        speak(m, a, answer)
    except Exception as e:
        say(m, "système", "%s n'a pas pu répondre : %s" % (label(a), str(e)[:200]))
    m["speaker"], m["status"] = "", "à toi"
    save(m)

# ---------------------------------------------------------------------------------------------
# Apartés : un manager consulte un membre de son équipe, même en réunion, puis revient avec la réponse.
# ---------------------------------------------------------------------------------------------
JOIN = []   # personnes à faire entrer pendant qu'un tour de parole tourne
CONSULT = re.compile(r"^[ \t*_]*CONSULTER[ \t*_]*:[ \t*_]*(.+?)[ \t]*\|[ \t]*(.+?)[ \t*_]*$", re.M)
PROPOSE = re.compile(r"^[ \t*_]*PROPOSITION[ \t*_]*:[ \t*_]*(.+?)[ \t*_]*$", re.M)


def norm(t):
    t = str(t).lower()
    for a, b in (("éèêë", "e"), ("àâä", "a"), ("îï", "i"), ("ôö", "o"), ("ûüù", "u"), ("ç", "c")):
        for c in a:
            t = t.replace(c, b)
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


def team(a):
    """Équipe directe d'un manager : [(id, poste, rôle)]."""
    return [(it[2], it[0], it[1]) for it in _teams().get(a, []) if len(it) > 2]


def team_rule(a):
    t = team(a)
    if not t:
        return ""
    return ("\n\nTON ÉQUIPE, joignable à tout moment, même en réunion : %s. Si l'avis ou les données d'un collaborateur aideraient, "
            "CONSULTE-LE au lieu de dire que c'est impossible : écris une phrase naturelle (« Je pose la question à notre scénariste, "
            "j'en ai pour une minute, je reviens vers toi »), puis termine par une ligne exactement "
            "« CONSULTER : <poste> | <ta question précise> » (2 lignes maximum). Ce n'est pas un outil : le QG lui transmet la question "
            "et te rapporte sa réponse, que tu restitueras." % "; ".join("%s (%s)" % (p, r) for _, p, r in t))


def equipe_rule():
    """Conversation « Toute l'équipe » : le CEO répond d'une seule voix, après avoir consulté les pôles concernés."""
    return ("\n\nMODE « TOUTE L'ÉQUIPE » : {OWNER} parle à l'ensemble de l'agence comme à un seul interlocuteur ; tu es cette voix unique. "
            "Pôles joignables : %s. Si la question touche un ou plusieurs pôles, CONSULTE-LES avant de répondre : une phrase naturelle, "
            "puis une ligne exactement « CONSULTER : <pôle> | <ta question précise> » par pôle (4 lignes maximum, uniquement les pôles vraiment concernés). "
            "Ensuite réponds en une seule voix, en nommant brièvement qui t'a apporté quoi. Si la question est générale, réponds directement sans consulter."
            % ", ".join(NAMES[x] for x in MANAGERS))


def member(a, name):
    """Retrouve un collaborateur de a (ou tout employé, ou un pôle) à partir de son nom de poste."""
    n = norm(name)
    pools = [team(a)] + [team(x) for x in [CEO] + MANAGERS if x != a]
    for pool in pools:
        for eid, poste, _ in pool:
            if eid == name.strip() or (norm(poste) and (norm(poste) in n or n in norm(poste))):
                return eid
    for x, rx in ALIAS.items():
        if re.search(rx, name):
            return x
    return None


RAPPORT = re.compile(r"^[ \t*_]*RAPPORT[ \t*_]*:[ \t*_]*(.+?)[ \t*_]*$", re.M)


def speak(m, a, out, limit=1500, table=False):
    """Publie la parole de a ; s'il annonce un rapport, le QG fabrique ensuite le PDF."""
    import pole
    voulu = RAPPORT.findall(out)
    if voulu and pole.chef(a):
        reste = RAPPORT.sub("", out).strip()
        body = converse(m, a, reste, limit, table) if reste else ""
        pole.produire(m, a, voulu[0])
        return body or "Résumé remis."
    return converse(m, a, out, limit, table)


def converse(m, a, out, limit=1500, table=False):
    """Publie la parole de a ; s'il demande à consulter son équipe, fait l'aller-retour puis le laisse restituer."""
    asks = CONSULT.findall(out)
    body = PROPOSE.sub("", CONSULT.sub("", out)).strip()
    prop = PROPOSE.findall(out)
    if not asks:
        say(m, a, body[:limit])
        propose(m, a, prop)
        return body
    say(m, a, body[:limit] or "Je pose la question à mon équipe, je reviens tout de suite.")
    got = []
    for name, q in asks[:4 if m.get("equipe") and a == CEO else 2]:
        e = member(a, name)
        if not e or e == a:
            say(m, "système", "%s ne trouve pas « %s » dans son équipe." % (label(a), name[:60]))
            continue
        q = q.strip()[:700]
        m["consult"] = {"from": a, "to": e, "question": q, "at": int(time.time() * 1000)}
        m["speaker"], m["since"] = e, int(time.time() * 1000)
        say(m, a, q, kind="consulte", to=e)
        try:
            ans = ask(e, m["id"], "APARTÉ {AGENCY} : ton responsable %s te consulte pendant %s avec {OWNER}, le PDG. "
                      "Tu peux lire tes fichiers et tes données (lecture seule) ; aucune action externe, rien à publier ni envoyer. "
                      "Réponds en français.\nContexte récent :\n%s\n\nSa question : %s\n\nRéponds-lui directement, en expert de ton poste : "
                      "concret, avec tes vraies données si tu les as, sinon dis-le. 120 mots maximum, sans formule de politesse."
                      % (label(a), "un tête-à-tête" if m.get("private") else "une réunion", lines(m["messages"][-6:])[-2500:], q), 300, grace=30)
            ans = re.sub(r"^\s*À\s*:.*$", "", ans, flags=re.M).strip()
            say(m, e, ans[:1500], kind="reponse", to=a)
            got.append("%s : %s" % (label(e), ans[:1500]))
        except Exception as x:
            say(m, "système", "%s n'a pas pu répondre à %s : %s" % (label(e), label(a), str(x)[:160]))
        m.pop("consult", None)
        save(m)
    if not got:
        return body
    m["speaker"], m["since"] = a, int(time.time() * 1000)
    save(m)
    others = [x for x in [CEO] + MANAGERS if x != a]
    back = ask(a, m["id"], "%s\nÉchanges :\n%s\n\nRéponse de ton équipe :\n%s\n\nTu reviens vers %s après cet aparté. Restitue l'essentiel avec tes mots "
               "(pas de copier-coller), dis ce que tu en conclus et ta recommandation. Si une réunion avec ce collaborateur (ou un autre pôle : %s) "
               "serait VRAIMENT utile pour avancer, propose-la en une phrase et ajoute une dernière ligne exactement "
               "« PROPOSITION : réunion avec <postes ou pôles> » ; sinon n'en propose pas. 110 mots maximum. N'utilise aucun outil."
               % (RULES, transcript(m), "\n".join(got), "la table" if table else "Owner", ", ".join(NAMES[x] for x in others)), SPEAK + 60, grace=30)
    voulu = RAPPORT.findall(back)
    body = RAPPORT.sub("", PROPOSE.sub("", CONSULT.sub("", back))).strip()
    say(m, a, body[:limit])
    if voulu:
        import pole
        pole.produire(m, a, voulu[0])
    propose(m, a, PROPOSE.findall(back))
    return body


def propose(m, a, prop):
    if not prop:
        return
    ids = []
    for piece in re.split(r",| et |\+|;", re.sub(r"(?i)^\s*(une\s+)?r[ée]union\s+(à\s+\d+\s+)?(avec\s+)?", "", prop[0])):
        x = member(a, piece) if piece.strip() else None
        if x and x != a and x not in ids and x not in m.get("managers", []):
            ids.append(x)
    if ids:
        m["proposal"] = {"by": a, "with": ids[:4], "at": int(time.time() * 1000)}
        save(m)


def add(m, ids, by=None):
    """Fait entrer des personnes à la table (pôles ou employés)."""
    present = m.setdefault("managers", [])
    new = [x for x in ids if x not in present and x != anim(m)]
    for x in new:
        present.append(x)
        m.setdefault("arrives", {})[x] = by or ""
    if new:
        say(m, "système", "%s %s la réunion." % (" et ".join(label(x) for x in new), "rejoignent" if len(new) > 1 else "rejoint"))
    return new


def expand(m):
    """Owner accepte la réunion proposée après un aparté."""
    p = m.pop("proposal", None)
    if not p:
        raise ValueError("Aucune réunion proposée.")
    if m.get("private"):
        # le tête-à-tête devient une petite réunion animée par le manager
        m.pop("private", None)
        m.update(lead=p["by"], managers=[], status="en cours", speaker="", opened=False)
        m["reason"] = "Suite de l'échange avec %s : %s" % (label(p["by"]), m["reason"])
        add(m, p["with"], p["by"])
        save(m)
        threading.Thread(target=run_meeting, args=(m,), daemon=True).start()
        return
    if m["status"] == "en cours":
        JOIN.append(p["with"])
        save(m)
        return
    joined = add(m, p["with"], p["by"])
    m["status"] = "en cours"
    save(m)
    threading.Thread(target=welcome, args=(m, joined), daemon=True).start()


# ---------------------------------------------------------------------------------------------
# Comité : objectif, ordre du jour, positions, débat, options, arbitrage de {OWNER}, plan d'action.
# ---------------------------------------------------------------------------------------------
def anim(m):
    return m.get("lead") or CEO


def previous_actions(m):
    names = sorted(n for n in os.listdir(DIR) if n.startswith("r-") and n.endswith(".json") and n[:-5] < m["id"])
    for n in reversed(names[-15:]):
        try:
            with open(os.path.join(DIR, n)) as f:
                old = json.load(f)
        except (OSError, ValueError):
            continue
        acts = [x for p in old.get("agenda", []) for x in p.get("actions", [])]
        if acts:
            return old, acts
    return None, []


def prepare(m):
    """Convocation : l'animateur fixe l'objectif, l'ordre du jour et (sauf réunion élargie) les participants."""
    m.update(selecting=True, speaker=anim(m))
    save(m)
    pick = "managers" not in m
    if pick and GENERAL.search(m["reason"]):
        m["managers"], m["pourquoi"], pick = list(MANAGERS), "Assemblée générale : tous les pôles.", False
    try:
        out = ask(anim(m), m["id"] + "-convocation", "Tâche de préparation de réunion uniquement, aucune action. Sujet : %s\n%s"
                  "Prépare la réunion comme un comité de direction de grande entreprise : on vient pour DÉCIDER. Réponds UNIQUEMENT en JSON : "
                  '{"objectif":"ce qui doit être décidé ou obtenu en fin de réunion, une phrase",%s'
                  '"points":[{"titre":"court","type":"décision|discussion|information","question":"la question précise à trancher ou à éclairer"}]}. '
                  "1 à 3 points, au moins un de type décision, du plus important au moins important."
                  % (m["reason"], ("Pôles : %s\n" % "; ".join("%s = %s" % (a, NAMES[a]) for a in MANAGERS)) if pick else
                     "Participants : %s\n" % ", ".join(label(x) for x in m["managers"]),
                     '"participants":["id des 2 à 4 pôles indispensables, 6 au maximum"],"pourquoi":"une phrase simple",' if pick else ""), 200, grace=30)
        data = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        if pick:
            m["managers"] = [a for a in MANAGERS if a in data.get("participants", [])][:6]
            m["pourquoi"] = str(data.get("pourquoi", ""))[:300]
        m["objectif"] = str(data.get("objectif", ""))[:300] or m["reason"]
        m["agenda"] = [{"titre": str(p.get("titre", ""))[:80], "type": p.get("type") if p.get("type") in ("décision", "discussion", "information") else "discussion",
                        "question": str(p.get("question", ""))[:300], "etat": "à venir"} for p in data.get("points", [])[:3] if p.get("titre")]
    except Exception as e:
        if pick:
            m["managers"] = [a for a in MANAGERS if NAMES[a].lower() in m["reason"].lower()]
            m["pourquoi"] = "Choix automatique impossible (%s)." % str(e)[:80]
        m["objectif"] = m["reason"]
    if not m.get("agenda"):
        m["agenda"] = [{"titre": m["reason"][:80], "type": "décision", "question": m["reason"][:300], "etat": "à venir"}]
    old, acts = previous_actions(m)
    if acts and not m.get("lead"):
        m["agenda"].insert(0, {"titre": "Suivi des actions de la réunion précédente", "type": "information",
                               "question": "Où en sont ces actions ? " + " ; ".join("%s : %s (%s)" % (label(x["agent"]), x["quoi"], x.get("echeance", ""))
                                                                                    for x in acts[:8]), "etat": "à venir"})
    m.pop("selecting", None)
    m["point"] = 0
    save(m)


ROLE = ("Tu es %s, expert reconnu de ton domaine, en comité. Parle à l'oral, à la première personne, comme un vrai dirigeant : "
        "phrases courtes, pas de liste à puces, pas de jargon, aucun outil, ne répète pas ce qui a déjà été dit.")
TAGS = ("Première ligne exactement « À : <nom> » (le collègue à qui tu réponds surtout, {OWNER}, ou « Tous »). "
        "Dernière ligne exactement « IDÉE : <ta proposition en 12 mots maximum> ».")


def turn_of(m, a, task, words, limit=None):
    """Une prise de parole (avec aparté possible). Renvoie le texte publié, ou None."""
    m["speaker"], m["since"] = a, int(time.time() * 1000)
    save(m)
    p = m["agenda"][m["point"]] if m.get("agenda") and m["point"] < len(m["agenda"]) else None
    ctx = ("Objectif de la réunion : %s\nPoint %d/%d en cours : %s (%s) — %s\n" % (m.get("objectif", ""), m["point"] + 1, len(m["agenda"]), p["titre"], p["type"], p["question"])) if p else ""
    try:
        import pole
        out = ask(a, m["id"], "%s\nPlan stratégique : %s\n%sÉchanges jusqu'ici :\n%s\n\n%s %s %d mots maximum. %s%s%s"
                  % (RULES, PLAN, ctx, transcript(m), ROLE % label(a), task, words, TAGS, team_rule(a), pole.contexte(a)),
                  int(limit or SPEAK), grace=20)
        if re.fullmatch(r"(?s)\W*(À\s*:[^\n]*\n)?\W*RAS\W*(IDÉE\s*:.*)?", out.strip()):
            return None
        return speak(m, a, out, table=True)
    except subprocess.TimeoutExpired:
        say(m, "système", "Maître du temps : temps écoulé pour %s, on passe au suivant." % label(a))
    except Exception as e:
        say(m, "système", "%s n'a pas pu répondre : %s" % (label(a), str(e)[:200]))
    return None


def answer_direct(m, direct):
    while direct:
        a = direct.pop(0)
        if a in (m.get("arrives") or {}) and not m.setdefault("heard", {}).get(a):
            task = arrival_role(m, a).split(" 110 mots")[0]
            m["heard"][a] = True
        else:
            task = "Owner vient de s'adresser directement à toi : réponds-lui d'abord, franchement, comme en réunion."
        turn_of(m, a, task, 90)


def discuss(m, p):
    """Un point de l'ordre du jour : positions, débat, puis l'animateur cadre les options."""
    HURRY.clear()
    p["etat"] = "en discussion"
    save(m)
    lead, first = anim(m), m["point"] == 0 or p.get("intro")
    if not first:
        p["intro"] = True
        turn_of(m, lead, "Tu animes. Annonce le point %d « %s » : pose la question à traiter, le contexte en une phrase, et dis qui tu veux entendre en premier." % (m["point"] + 1, p["titre"]), 60)
    phases = [("position", "Donne TA position d'expert sur ce point : ce que tu proposes, appuyé sur un fait ou un chiffre réel de ton pôle "
                           "(jamais inventé), et le principal risque que tu vois. Si la proposition d'un collègue te semble mauvaise, dis-le franchement et pourquoi.", 100)]
    if p["type"] != "information":
        phases.append(("débat", "DÉBAT. Tu as entendu tout le monde. Réplique à UN collègue précis, nommément : une objection argumentée, une nuance, "
                                "ou un ralliement justifié. Si tu n'as vraiment rien d'utile à ajouter, réponds uniquement RAS.", 60))
    for phase, task, words in phases:
        if len([x for x in m["managers"] if x != lead]) < (2 if phase == "débat" else 1):
            continue
        if phase == "débat":
            say(m, "système", "Débat : chacun réagit aux positions des autres.")
        queue, planned, direct = [x for x in m["managers"] if x != lead], set(m["managers"]), []
        while queue or direct:
            for t in drain(m):
                if t not in direct:
                    direct.append(t)
            for x in m["managers"]:
                if x not in planned:
                    planned.add(x)
                    queue.insert(0, x)
            queue = [x for x in queue if x in m["managers"]]
            if direct:
                answer_direct(m, direct)
                continue
            if HURRY.is_set() or m["deadline"] / 1000 - time.time() < 45:
                say(m, "système", "On passe à la décision sur ce point.")
                break
            if not queue:
                break
            a = queue.pop(0)
            if a in (m.get("arrives") or {}) and not m.setdefault("heard", {}).get(a):
                m["heard"][a] = True
                turn_of(m, a, arrival_role(m, a).split(" 110 mots")[0], 110)
            else:
                turn_of(m, a, task, words)
        if HURRY.is_set():
            break
    answer_direct(m, [t for t in drain(m)])
    frame(m, p)


OPTION = re.compile(r"^[ \t*_-]*OPTION[ \t]*([A-D])[ \t*_]*:[ \t*_]*(.+?)[ \t*_]*$", re.M)
RECO = re.compile(r"^[ \t*_-]*RECOMMANDATION[ \t*_]*:[ \t*_]*(.+?)[ \t*_]*$", re.M)


def frame(m, p, remark=""):
    """L'animateur résume et pose les options ; {OWNER} tranche."""
    lead = anim(m)
    m["speaker"], m["since"] = lead, int(time.time() * 1000)
    save(m)
    if p["type"] == "information":
        task = "Tu animes. Clos ce point d'information : ce qu'on retient (faits, retards, alertes) et qui suit quoi. Pas d'options."
        tail = "70 mots maximum. Première ligne exactement « À : Tous »."
    else:
        task = ("Tu animes. %sCadre la décision du point « %s » : en 2 phrases, les accords et le vrai désaccord. Puis des lignes exactement "
                "« OPTION A : <option réaliste> — <son avantage / son risque> », « OPTION B : … » (2 ou 3 options, une peut être un compromis), "
                "et « RECOMMANDATION : <lettre> — <raison en une phrase> ». C'est {OWNER} qui tranche."
                % (("Owner vient d'intervenir (« %s ») : tiens-en compte. " % remark[:400]) if remark else "", p["titre"]))
        tail = "90 mots maximum hors lignes OPTION. Première ligne exactement « À : {OWNER} »."
    try:
        out = ask(lead, m["id"], "%s\nObjectif de la réunion : %s\nPoint : %s — %s\nÉchanges :\n%s\n\n%s %s N'utilise aucun outil."
                  % (RULES, m.get("objectif", ""), p["titre"], p["question"], transcript(m), task, tail), SPEAK + 30, grace=20)
    except Exception as e:
        out = ""
        say(m, "système", "%s n'a pas pu cadrer la décision : %s" % (label(lead), str(e)[:160]))
    opts = [(k, v.strip()) for k, v in OPTION.findall(out)]
    reco = (RECO.findall(out) or [""])[0]
    text = RECO.sub("", OPTION.sub("", out)).strip()
    if text:
        say(m, lead, text[:1200])
    if p["type"] == "information":
        p.update(etat="traité", retenu=text[:600])
    else:
        p.update(etat="arbitrage", options=[{"id": k, "texte": v[:300]} for k, v in opts][:4], reco=reco[:300])
        if opts:
            say(m, lead, "\n".join("Option %s : %s" % (k, v) for k, v in opts) + ("\nRecommandation : " + reco if reco else ""), kind="options")
    m["speaker"] = ""
    save(m)


def run_meeting(m):
    """Déroulé complet ; s'arrête à chaque arbitrage (statut « à toi ») et reprend quand {OWNER} a tranché."""
    m.update(status="en cours", speak=SPEAK)
    if not m.get("deadline") or m["deadline"] < time.time() * 1000:
        m["deadline"] = int((time.time() + BUDGET) * 1000)
    save(m)
    if not m.get("agenda"):
        prepare(m)
        if not m["managers"]:
            m.update(speaker="", status="à toi")
            say(m, "système", "Précise les pôles voulus dans le sujet, ou écris « AG » pour convoquer tout le monde.")
            return
        m["deadline"] = int((time.time() + BUDGET) * 1000)
        if not m.get("lead"):
            say(m, CEO, "Je convoque : %s. %s" % (", ".join(label(a) for a in m["managers"]), m.get("pourquoi", "")))
    if not m.get("opened"):
        m["opened"] = True
        turn_of(m, anim(m), "Tu OUVRES et animes la réunion. Accueille en une phrase, annonce l'objectif (%s), l'ordre du jour (%s), "
                            "rappelle qu'on décide à la fin de chaque point, puis lance le point 1 en disant ce que tu attends de chacun (%s)."
                % (m["objectif"], " ; ".join("%d. %s" % (i + 1, p["titre"]) for i, p in enumerate(m["agenda"])),
                   ", ".join(label(a) for a in m["managers"] if a != anim(m))), 110)
    while m["point"] < len(m["agenda"]):
        p = m["agenda"][m["point"]]
        if p["etat"] in ("à venir", "en discussion"):
            discuss(m, p)
        if p["etat"] == "arbitrage":
            m.update(speaker="", status="à toi")
            save(m)
            return
        m["point"] += 1
        save(m)
    wrap_up(m)


def decide(m, choice, text):
    """Owner tranche le point en arbitrage : option choisie (ou sa propre décision), puis plan d'action."""
    p = m["agenda"][m["point"]]
    opt = next((o for o in p.get("options", []) if o["id"] == choice), None)
    p["decision"] = (("Option %s : %s" % (opt["id"], opt["texte"])) if opt else "") + ((" — " if opt else "") + text if text else "")
    say(m, "Owner", "Je tranche : " + p["decision"], kind="decision")
    m["status"], m["speaker"] = "en cours", anim(m)
    save(m)
    who = list(dict.fromkeys([x for x in m["managers"]] + [anim(m)]))
    try:
        out = ask(anim(m), m["id"], "%s\nÉchanges :\n%s\n\nOwner a tranché le point « %s » : %s\nTu animes : acte la décision et transforme-la en plan d'action. "
                  'Réponds UNIQUEMENT en JSON : {"annonce":"à l\'oral, 40 mots max : la décision et qui fait quoi","decision":"la décision en une phrase claire",'
                  '"actions":[{"agent":"id parmi %s","quoi":"action concrète et vérifiable","echeance":"date ou délai","indicateur":"comment on saura que c\'est fait"}]} '
                  "(1 à 3 actions)." % (RULES, transcript(m), p["titre"], p["decision"], ", ".join(who)), SPEAK + 30, grace=20)
        data = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        p["decision"] = str(data.get("decision") or p["decision"])[:400]
        p["actions"] = [{"agent": x["agent"], "quoi": str(x.get("quoi", ""))[:240], "echeance": str(x.get("echeance", ""))[:60],
                         "indicateur": str(x.get("indicateur", ""))[:160]} for x in data.get("actions", [])[:3] if known(x.get("agent"))]
        say(m, anim(m), str(data.get("annonce", "")) or "Décision actée.")
    except Exception as e:
        p["actions"] = []
        say(m, "système", "Décision notée ; plan d'action à préciser (%s)." % str(e)[:120])
    p["etat"] = "décidé"
    m["point"] += 1
    save(m)
    run_meeting(m)


def defer(m):
    p = m["agenda"][m["point"]]
    p["etat"] = "reporté"
    say(m, "Owner", "On reporte le point « %s »." % p["titre"], kind="decision")
    m["point"] += 1
    save(m)
    run_meeting(m)


def wrap_up(m):
    """Compte rendu : décisions, plan d'action (devient les missions à valider), points ouverts."""
    m["status"], m["speaker"] = "en cours", anim(m)
    for p in m["agenda"][m["point"]:]:
        if p["etat"] in ("à venir", "en discussion", "arbitrage"):
            p["etat"] = "non traité"
    save(m)
    acts = [(p, x) for p in m["agenda"] for x in p.get("actions", [])]
    try:
        out = ask(anim(m), m["id"], "%s\nÉchanges :\n%s\n\nTu animes : CLÔTURE la réunion à l'oral en 70 mots maximum : rappelle les décisions, "
                  "qui fait quoi pour quand, ce qui reste ouvert, et la date du prochain point de suivi. Première ligne exactement « À : Tous ». N'utilise aucun outil."
                  % (RULES, transcript(m)), SPEAK, grace=20)
        say(m, anim(m), re.sub(r"^\s*IDÉE\s*:.*$", "", out, flags=re.M).strip()[:1000])
    except Exception:
        pass
    m["missions"] = [{"agent": x["agent"] if x["agent"] in MANAGERS + [CEO] else (boss_of(x["agent"]) or CEO),
                      "poste": "" if x["agent"] in MANAGERS + [CEO] else label(x["agent"]), "titre": x["quoi"][:90],
                      "details": "Décision : %s\nÉchéance : %s\nIndicateur : %s" % (p.get("decision", ""), x["echeance"], x["indicateur"]),
                      "etat": "proposée", "echeance": x["echeance"], "indicateur": x["indicateur"]} for p, x in acts][:8]
    m["cr"] = compte_rendu(m)
    try:
        with open(os.path.join(DIR, "CR-%s.md" % m["id"]), "w") as f:
            f.write(m["cr"])
    except OSError:
        pass
    m["status"], m["speaker"] = ("à valider" if m["missions"] else "terminée"), ""
    save(m)
    for a in dict.fromkeys([anim(m)] + m.get("managers", [])):
        trace_qg.note(a, "**🗂 Réunion au QG**\n\n" + m["cr"])


def compte_rendu(m):
    out = ["# Compte rendu — %s" % m["reason"], "", "Date : %s" % time.strftime("%d/%m/%Y %H:%M", time.localtime(m["started"] / 1000)),
           "Participants : {OWNER}, %s" % ", ".join(label(x) for x in [anim(m)] + [y for y in m.get("managers", []) if y != anim(m)]),
           "Objectif : %s" % m.get("objectif", ""), "", "## Décisions"]
    for i, p in enumerate(m.get("agenda", [])):
        out.append("%d. **%s** (%s) — %s" % (i + 1, p["titre"], p["etat"], p.get("decision") or p.get("retenu") or "—"))
    out += ["", "## Plan d'action", "| Qui | Quoi | Échéance | Indicateur |", "|---|---|---|---|"]
    for p in m.get("agenda", []):
        for x in p.get("actions", []):
            out.append("| %s | %s | %s | %s |" % (label(x["agent"]), x["quoi"], x["echeance"], x["indicateur"]))
    ouverts = [p["titre"] for p in m.get("agenda", []) if p["etat"] in ("reporté", "non traité")]
    if ouverts:
        out += ["", "## Points ouverts"] + ["- " + t for t in ouverts]
    return ("\n".join(out) + "\n").replace("{OWNER}", OWNER)


YES = re.compile(r"(?i)^\W*(oui|ok|d'accord|vas-y|go|lance|bonne id[ée]e|faisons|on (la )?fait)")
DECIDE = re.compile(r"(?i)^\W*(je\s+)?(valide|choisis|prends|tranche pour|go pour|ok pour|on part sur)?\s*(l['’]\s*)?option\s+([A-D])\b")


def occupe():
    """Une autre conversation (pas forcément affichée) est-elle en train de travailler ? Les conversations sont indépendantes : on peut en changer à tout moment."""
    limite = time.time() * 1000 - 1200000
    for n in os.listdir(DIR):
        if re.fullmatch(r"r-[0-9]{8}-[0-9]{6}\.json", n):
            try:
                with open(os.path.join(DIR, n)) as f:
                    x = json.load(f)
            except (OSError, ValueError):
                continue
            if x.get("status") in BUSY and x["messages"] and x["messages"][-1]["at"] > limite:
                return True
    return False


def start(reason, origin="Owner"):
    with lock:
        cur = latest()
        if (cur and cur["status"] in BUSY) or occupe():
            raise ValueError("Une réunion est déjà en cours.")
        mid = "r-" + time.strftime("%Y%m%d-%H%M%S")
        m = {"id": mid, "reason": reason, "origin": origin, "status": "en cours", "speaker": "",
             "started": int(time.time() * 1000), "messages": [], "missions": []}
        say(m, "Owner" if origin == "Owner" else CEO, "Ordre du jour : " + reason)
        activate(None)
    threading.Thread(target=run_meeting, args=(m,), daemon=True).start()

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
            INBOX.append((text, data.get("agent") if known(data.get("agent")) else None))
        return
    with lock:
        m = latest()
        if kind == "rapport":
            import pole
            who = data.get("agent")
            if not pole.chef(who):
                raise ValueError("Choisis un manager.")
            if not m or m["status"] == "terminée":
                m = {"id": "r-" + time.strftime("%Y%m%d-%H%M%S"), "reason": "Résumé du pôle %s" % NAMES[who], "origin": "Owner", "status": "à toi",
                     "speaker": "", "private": True, "started": int(time.time() * 1000), "messages": [], "missions": []}
                activate(None)
            if m["status"] in BUSY:
                raise ValueError("Attends que les agents aient fini de parler.")
            demande = "Fais-moi le résumé PDF de ton pôle."
            say(m, "Owner", "@%s %s" % (label(who), demande))
            avant = m["status"]
            m["status"], m["speaker"] = "en cours", who
            save(m)
            def resumer(m=m, who=who, avant=avant):
                pole.produire(m, who, demande)
                m["status"] = "à toi" if avant != "à valider" else avant
                save(m)
            threading.Thread(target=resumer, daemon=True).start()
            return
        if kind == "ask" and data.get("agent") == "equipe":
            data["agent"], data["equipe"] = CEO, True   # « Toute l'équipe » : une seule voix, le CEO, qui consulte les pôles utiles
        if kind == "ask" and text and known(data.get("agent")) and (not m or m["status"] == "terminée"):
            mid = "r-" + time.strftime("%Y%m%d-%H%M%S")
            m = {"id": mid, "reason": text, "origin": "Owner", "status": "à toi", "speaker": "", "private": True,
                 "started": int(time.time() * 1000), "messages": [], "missions": []}
            activate(None)
        if not m or m["status"] in BUSY:
            raise ValueError("Attends que les agents aient fini de parler.")
        if kind == "ask" and text and known(data.get("agent")) and m["status"] in ("à toi", "à valider"):
            who = data["agent"]
            if data.get("equipe"):
                m["equipe"] = True
            say(m, "Owner", text if (data.get("equipe") and who == CEO) else "@%s %s" % (label(who), text))
            if not m.get("private"):
                before = list(m.get("managers", []))
                joined = movement(m, text, who)
                if joined or m.get("managers", []) != before:
                    if joined:
                        m["status"] = "en cours"
                        save(m)
                        threading.Thread(target=welcome, args=(m, joined), daemon=True).start()
                    else:
                        save(m)
                    return
            if "managers" in m and who in MANAGERS and who not in m["managers"]:
                m["managers"].append(who)
            m["status"] = "en cours"
            save(m)
            threading.Thread(target=ask_one, args=(m, who, data.get("act") is True, text), daemon=True).start()
            return
        if kind == "expand" and m["status"] in ("à toi", "à valider", "en cours"):
            return expand(m)
        if kind == "reply" and text and m.get("proposal") and m["status"] == "à toi" and YES.search(text):
            say(m, "Owner", text)
            return expand(m)
        cur = m.get("agenda") and m.get("point", 0) < len(m["agenda"]) and m["agenda"][m["point"]]
        if cur and cur["etat"] == "arbitrage" and m["status"] == "à toi":
            if kind == "decide" or (kind == "reply" and text and DECIDE.search(text)):
                choice = str(data.get("choice") or (DECIDE.search(text).group(4) if DECIDE.search(text or "") else "")).upper()
                if not choice and not text:
                    raise ValueError("Choisis une option ou écris ta décision.")
                m["status"] = "en cours"
                save(m)
                threading.Thread(target=decide, args=(m, choice, "" if kind == "reply" else text), daemon=True).start()
                return
            if kind == "defer":
                m["status"] = "en cours"
                save(m)
                threading.Thread(target=defer, args=(m,), daemon=True).start()
                return
            if kind == "reply" and text and not CLOSING.search(text) and not FETCH.search(text):
                say(m, "Owner", text)
                m["status"] = "en cours"
                save(m)
                def reframe(m=m, cur=cur, text=text):
                    frame(m, cur, text)
                    m["status"] = "à toi"
                    save(m)
                threading.Thread(target=reframe, daemon=True).start()
                return
        if kind == "conclude" and m.get("agenda") and m["status"] == "à toi":
            m["status"] = "en cours"
            save(m)
            threading.Thread(target=wrap_up, args=(m,), daemon=True).start()
            return
        if kind == "brief" and m.get("private") and m["status"] == "à toi":
            last = next((x["who"] for x in reversed(m["messages"]) if known(x["who"]) and x.get("kind") not in ("consulte", "reponse")), None)
            if not last or last == CEO:
                raise ValueError("Aucune mission à valider dans cette conversation.")
            dernier = next((x["at"] for x in reversed(m["messages"]) if x["who"] == "Owner"), 0)
            if any(x.get("direct") and x.get("agent") == last and x.get("at", 0) > dernier for x in m.get("missions", [])):
                raise ValueError("Cette mission est déjà validée. Écris un nouveau message pour en demander une autre.")
            m["status"], m["speaker"] = "en cours", last   # visible tout de suite à l'écran
            save(m)
            threading.Thread(target=validate_brief, args=(m, last), daemon=True).start()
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
            last = next((x["who"] for x in reversed(m["messages"]) if known(x["who"]) and x.get("kind") not in ("consulte", "reponse")), None)
            f = FETCH.search(text) or re.search(r"(?i)r[ée]union (à \d+ )?avec", text)
            ids = [member(last, x) for x in re.split(r",| et |\+", text[f.end():])] if (last and f) else []
            ids = [x for x in dict.fromkeys(ids) if x and x != last]
            if ids:
                say(m, "Owner", text)
                m["proposal"] = {"by": last, "with": ids[:4], "at": int(time.time() * 1000)}
                return expand(m)
            if last:
                say(m, "Owner", text)
                m["status"] = "en cours"
                save(m)
                threading.Thread(target=ask_one, args=(m, last), daemon=True).start()
                return
        if kind == "reply" and CLOSING.search(text) and m["status"] in ("à toi", "à valider"):
            say(m, "Owner", text)
            m.update(status="terminée", speaker="")
            return save(m)
        if kind == "reply" and text and m["status"] in ("à toi", "à valider") and not m.get("private") and FETCH.search(text):
            say(m, "Owner", text)
            joined = movement(m, text)
            if joined:
                m["status"] = "en cours"
                save(m)
                threading.Thread(target=welcome, args=(m, joined), daemon=True).start()
                return
            return save(m)
        if (kind == "reply" and text and m["status"] in ("à valider", "terminée") and not m.get("private")
                and m.get("agenda") and m.get("point", 0) >= len(m["agenda"])):
            # {OWNER} relance après la clôture : sa remarque devient un nouveau point à l'ordre du jour
            say(m, "Owner", text)
            m["agenda"].append({"titre": text[:80], "type": "décision", "question": text[:300], "etat": "à venir"})
            m.update(status="en cours", missions=[x for x in m["missions"] if x.get("direct")], deadline=0)
            movement(m, text)
            save(m)
            threading.Thread(target=run_meeting, args=(m,), daemon=True).start()
            return
        if kind == "reply" and text and m["status"] in ("à toi", "à valider"):
            say(m, "Owner", text)
            if "managers" in m:   # un pôle nommé dans ta réponse rejoint la table
                m["managers"] += [a for a in MANAGERS if a not in m["managers"] and NAMES[a].lower() in text.lower()]
                if EVERYONE.search(text) or not m["managers"]:
                    m["managers"] = list(MANAGERS)
            target = run_meeting if m.get("agenda") is not None or "managers" not in m else round_table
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
            if PERIODIQUE and time.time() >= due:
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
