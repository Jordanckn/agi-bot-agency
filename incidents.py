"""Suivi des bugs (tickets) du pôle IT.

Surveillance (code, pas de modèle) : toutes les 5 min, chaque exécution d'automatisation est contrôlée dans OpenClaw
(échec, délai dépassé, ou exécution « réussie » dont le compte rendu dit bloqué / erreur), ainsi que les missions de
réunion en échec et les sessions d'agents terminées sur une erreur. Chaque problème ouvre (ou complète) un ticket.
Un ticket d'automatisation est vérifié résolu quand une exécution suivante réussit.
Le responsable IT (agent IT) reçoit les nouveaux tickets un par un ; son équipe met les tickets à jour avec la
commande en ligne de ce fichier (python3 incidents.py aide).
"""
import config
import shutil
import fcntl, glob, json, os, re, sqlite3, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser(os.environ.get("OPENCLAW_STATE_DIR", "~/.openclaw"))
DB = os.path.join(HOME, "state", "openclaw.sqlite")
FILE = os.path.join(HERE, "meetings", "incidents.json")
IT, COMPTE = "", ""   # réglés dans Paramètres
CLI = "python3 %s" % os.path.abspath(__file__)
DAY = 86400000
OPEN = ("nouveau", "en cours", "corrigé", "bloqué")
STATUTS = OPEN + ("résolu", "fermé")
PARTIAL = re.compile(r"\bbloqu(?:é|ée|és|ées)\b|\béchec\b|\berreur\b|\bimpossible\b|\btimeout\b|\bindisponibles?\b|\bnon fait\b|"
                     r"autorisation refusée|permission denied|not supported", re.I)
NEG = re.compile(r"(?:\bsans|\baucun(?:e)?|\bpas d[e']|\bni|\b0|\bzéro|\bplus d[e']|\bnon)\W+(?:\w+\W+){0,2}$", re.I)
CATS = [("Quota moteur", r"hit your [\w-]+ limit"),
        ("Délai dépassé", r"timed out|timeout|execution_deadline|deadline|délai dépassé"),
        ("Compte / connexion", r"auth profile|signed in again|usage limit|api[- ]key|oauth|\btoken\b|écran de connexion|not compatible|reconnect|runs on account|was replaced"),
        ("Moteur OpenClaw", r"session event was not admitted|gateway|setup timed out|harness|semantic_stall|mcp runtime"),
        ("Navigateur", r"browser|navigateur|playwright|chrome"),
        ("Autorisation plateforme", r"code 10|autorisation refusée|permission|forbidden|\b403\b|\b401\b"),
        ("Réponse du modèle", r"réponse vide|json|refus")]
dispatching = threading.Lock()
QUOTA = re.compile(r"You['’]ve hit your [\w-]+ limit · resets [^\"\\\n]{1,60}")


def reprise(texte, at):
    """Epoch ms de la réinitialisation annoncée par « resets 11:50pm (Asia/Jerusalem) », ou None si le format n'est pas reconnu."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    m = re.search(r"hit your [\w-]+ limit · resets (\d{1,2})(?::(\d\d))?\s*([ap]m) \(([\w/+-]+)\)", texte or "", re.I)
    if not m:
        return None
    try:
        t0 = datetime.fromtimestamp(at / 1000, ZoneInfo(m[4]))
    except Exception:
        return None
    fin = t0.replace(hour=int(m[1]) % 12 + (12 if m[3].lower() == "pm" else 0), minute=int(m[2] or 0), second=0, microsecond=0)
    if fin <= t0 - timedelta(minutes=1):
        fin += timedelta(days=1)
    ms = int(fin.timestamp() * 1000) + 120000      # 2 min de marge
    return ms if 0 < ms - at <= 6 * 3600000 else None   # borne : fenêtre de 5 h


# ---------- stockage (verrou de fichier : le serveur et les agents écrivent ici) ----------

class Store:
    def __enter__(self):
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        self.lock = open(FILE + ".lock", "w")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            with open(FILE) as f:
                self.d = json.load(f)
        except (OSError, ValueError):
            self.d = {"seq": 0, "tickets": [], "seen": [], "sessions": {}, "created": now()}
        return self.d

    def __exit__(self, kind, *a):
        if not kind:
            self.d["seen"] = self.d["seen"][-3000:]
            with open(FILE + ".tmp", "w") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(FILE + ".tmp", FILE)
        fcntl.flock(self.lock, fcntl.LOCK_UN)
        self.lock.close()


def now():
    return int(time.time() * 1000)


def clean(s, n=600):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def partial(summ):
    """Premier vrai signal de blocage dans un compte rendu (« sans erreur », « 0 échec »… ne comptent pas)."""
    for m in PARTIAL.finditer(summ or ""):
        if not NEG.search(summ[max(0, m.start() - 30):m.start()]):
            return m
    return None


TETE_BLOQUE = re.compile(r"(?i)\bbloqu(?:é|ée|és|ées)\b|\bblocked\b|\bnot (?:done|completed)\b|\bnon (?:fait|faite|réalisée?|effectuée?)\b|n['’]a pas (?:été|pu être) (?:faite?|réalisée?)")
TETE_PARTIEL = re.compile(r"(?i)\bpartiel(?:le)?(?:ment)?\b|\bpartial(?:ly)?\b")


def verdict(summ):
    """Résultat métier annoncé en tête du compte rendu : « bloquée », « partielle », ou "" si rien ne le signale.
    Une exécution peut finir sans planter alors que le travail n'a pas été fait."""
    tete = re.sub(r"\s+", " ", re.sub(r"[*#`_>]+", " ", summ or "")).strip()[:140]
    if tete.startswith("⚠"):
        return "bloquée"
    for motif, nom in ((TETE_BLOQUE, "bloquée"), (TETE_PARTIEL, "partielle")):
        m = motif.search(tete)
        if m and not NEG.search(tete[max(0, m.start() - 30):m.start()]) and not re.search(r"(?i)\b(?:no|not|without)\W+$", tete[:m.start()]):
            return nom
    return ""


def categorie(text):
    for name, rx in CATS:
        if re.search(rx, text or "", re.I):
            return name
    return "Autre"


def roles():
    boss, title = {}, {}
    for p in (config.load() or {}).get("poles", []):
        title[p["id"]] = p["name"]
        for it in p["team"]:
            if len(it) > 2:
                boss[it[2]], title[it[2]] = p["id"], it[0]
    return boss, title


def it_team():
    boss, _ = roles()
    return {IT} | {a for a, m in boss.items() if m == IT}


def find(d, tid):
    for t in d["tickets"]:
        if t["id"] == tid.upper():
            return t
    raise SystemExit("Ticket introuvable : %s" % tid)


def log(t, qui, texte, at=None):
    t["historique"].append({"at": at or now(), "qui": qui, "texte": clean(texte, 1500)})
    t["maj"] = now()


def gravite(source, demande, occ):
    if source == "automatisation" and (occ >= 3 or re.search(r"publi|post\b|envoi|mail", demande or "", re.I)):
        return "critique"
    return {"automatisation": "haute", "exécution partielle": "moyenne", "mission": "moyenne"}.get(source, "basse")


def report(d, fp, source, agent, demande, erreur, at, job=None, run=None, archive=False):
    """Ouvre un ticket, ou ajoute une occurrence à celui qui suit déjà ce problème (rechute si résolu depuis peu)."""
    boss, _ = roles()
    cat = categorie(erreur)
    t = next((x for x in reversed(d["tickets"]) if x["fp"] == fp and (x["statut"] in OPEN or at - x.get("resolu", 0) < 14 * DAY)), None)
    if t:
        if at <= t["derniere"]:
            return t
        t["occurrences"] += 1
        t["derniere"], t["erreur"], t["run"] = at, clean(erreur), run or t.get("run")
        t["categorie"] = categorie(erreur)
        t["gravite"] = max(t["gravite"], gravite(source, demande, t["occurrences"]), key=["basse", "moyenne", "haute", "critique"].index)
        if t["statut"] in ("résolu", "fermé"):
            t["statut"] = "nouveau"
            t["tentatives"] = 0
            t.pop("resolu", None)
            log(t, "Surveillance", "Rechute : le problème est revenu (%s)." % clean(erreur, 200), at)
        elif t["statut"] == "corrigé":
            t["statut"] = "en cours"
            log(t, "Surveillance", "Le correctif n'a pas suffi : nouvel échec (%s)." % clean(erreur, 200), at)
        else:
            log(t, "Surveillance", "Nouvelle occurrence (%d au total)." % t["occurrences"], at)
        return t
    d["seq"] += 1
    t = {"id": "BUG-%04d" % d["seq"], "fp": fp, "source": source, "agent": agent, "pole": boss.get(agent, agent), "demande": clean(demande, 200),
         "job": job, "run": run, "erreur": clean(erreur), "categorie": cat, "gravite": gravite(source, demande, 1),
         "statut": "nouveau", "assigne": IT, "ouvert": at, "premiere": at, "derniere": at, "maj": at, "occurrences": 1,
         "tentatives": 0, "cause": "", "correctif": "", "verification": "", "historique": []}
    if agent in it_team():
        t["assigne"] = "Owner"
    log(t, "Surveillance", "Échec détecté (%s, %s) : %s" % (source, cat.lower(), clean(erreur, 300)), at)
    if archive:
        t["statut"], t["resolu"] = "fermé", now()
        log(t, "Surveillance", "Antérieur à la création du pôle IT : archivé sans intervention. Une rechute rouvrira le ticket.")
    d["tickets"].append(t)
    return t


def resolve(d, fp, at, texte):
    for t in d["tickets"]:
        if t["fp"] == fp and t["statut"] in OPEN and at > t["derniere"]:
            was = t["statut"]
            t["statut"], t["resolu"] = "résolu", at
            t["verification"] = t["verification"] or texte
            log(t, "Surveillance", ("Vérifié après correctif : " if was == "corrigé" else "Rétabli : ") + texte, at)


# ---------- surveillance ----------

def _ro(path, sql, args=()):
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute(sql, args)]
    finally:
        db.close()


def scan(sessions=True):
    with Store() as d:
        first = not d["seen"]
        cut = now() - 48 * 3600000          # au premier passage, l'historique plus ancien est archivé
        seen = set(d["seen"])
        names = {r["job_id"]: r["name"] for r in _ro(DB, "select job_id,name from cron_jobs")}
        for r in _ro(DB, "select task_id,source_id,agent_id,status,created_at,ended_at,error,terminal_summary from task_runs "
                         "where runtime='cron' and created_at>? and status not in ('running','queued') order by created_at", (now() - 8 * DAY,)):
            if r["task_id"] in seen:
                continue
            d["seen"].append(r["task_id"])
            at, job = r["ended_at"] or r["created_at"], r["source_id"]
            name = names.get(job, "Automatisation %s" % (job or "?")[:8])
            old = first and at < cut
            if r["status"] in ("failed", "timed_out", "error", "cancelled"):
                err = r["error"] or r["terminal_summary"] or r["status"]
                report(d, "auto:%s" % job, "automatisation", r["agent_id"], name, ("Délai dépassé : " if r["status"] == "timed_out" else "") + err,
                       at, job, r["task_id"], old)
            elif r["status"] == "succeeded":
                summ = r["terminal_summary"] or ""
                m = partial(summ)
                if m:
                    s = max(0, m.start() - 160)
                    snip = summ[s:m.end() + 220]
                    report(d, "partiel:%s" % job, "exécution partielle", r["agent_id"], name, "Compte rendu : « …%s… »" % clean(snip, 420),
                           at, job, r["task_id"], old)
                else:
                    when = time.strftime("%d/%m à %H:%M", time.localtime(at / 1000))
                    resolve(d, "auto:%s" % job, at, "exécution réussie le %s." % when)
                    resolve(d, "partiel:%s" % job, at, "exécution complète le %s, sans blocage signalé." % when)
        for f in glob.glob(os.path.join(HERE, "meetings", "r-*.json")):
            try:
                m = json.load(open(f))
            except ValueError:
                continue
            for i, x in enumerate(m.get("missions") or []):
                key = "mission:%s:%d" % (m["id"], i)
                if x.get("etat") != "échec" or key in seen:
                    continue
                d["seen"].append(key)
                msg = next((y["text"] for y in reversed(m.get("messages", [])) if y.get("who") == "système" and x.get("titre", "@@") in y.get("text", "")), "")
                at = int(time.mktime(time.strptime(m["id"][2:], "%Y%m%d-%H%M%S")) * 1000)
                report(d, key, "mission", x.get("agent", "?"), "Mission « %s » (réunion %s)" % (x.get("titre", ""), m["id"]),
                       msg.split(" : ", 1)[-1] or "Mission non réalisée", at, None, m["id"], first and at < cut)
        if sessions:
            for p in glob.glob(os.path.join(HOME, "agents", "*", "agent", "openclaw-agent.sqlite")):
                aid = p.split("/agents/")[1].split("/")[0]
                since = d["sessions"].get(aid) or cut
                try:
                    keys = {r["current_session_id"]: r["session_key"] for r in _ro(p, "select current_session_id,session_key from session_nodes")}
                    rows = _ro(p, "select session_id,created_at,event_json from transcript_events where message_role='assistant' and created_at>? "
                                  "and event_json like '%\"stopReason\":\"error\"%' order by created_at", (since,))
                except sqlite3.Error:
                    continue
                for r in rows:
                    d["sessions"][aid] = max(d["sessions"].get(aid, 0), r["created_at"])
                    key = keys.get(r["session_id"], "")
                    if ":cron:" in key or "incident-" in key:
                        continue           # déjà suivi par l'automatisation, ou session de l'équipe IT
                    brut = (json.loads(r["event_json"]).get("message") or {}).get("errorMessage")
                    cat = categorie(brut or "Erreur sans message")   # empreinte inchangée : une rechute reste sur son ticket
                    q = QUOTA.search(r["event_json"])                 # seule la phrase de refus est extraite, jamais la conversation
                    msg = brut or (q.group(0) if q else "Erreur sans message")
                    report(d, "session:%s:%s" % (aid, cat), "session", aid, "Conversation ou tâche (%s)" % (key.split(":")[-1] if key else "session"),
                           msg, r["created_at"], None, r["session_id"])
                d["sessions"].setdefault(aid, now())


# ---------- délégation au pôle IT ----------

def brief(t):
    return ("""INCIDENT %(id)s — à traiter selon %(proc)s (lis-le d'abord).
Agent concerné : %(agent)s · Demande : %(demande)s
Source : %(source)s · Catégorie : %(categorie)s · Gravité : %(gravite)s · Occurrences : %(occurrences)d
Erreur : %(erreur)s
Identifiants : automatisation %(job)s · exécution %(run)s

Ta mission de responsable IT :
1. Prends le ticket : %(cli)s statut %(id)s "en cours" --par %(it)s --texte "Pris en charge, délégué à …"
2. Délègue selon l'expertise (sessions_spawn, 2 au plus en même temps) : diagnostic, puis correctif, puis relance et vérification.
3. Chaque étape est tracée dans le ticket par celui qui la fait (commande « note »).
4. Termine par le statut exact : « corrigé » (correctif appliqué, la surveillance confirmera à la prochaine exécution réussie),
   « résolu » (vérifié de tes yeux, preuve à l'appui), ou « bloqué » (il faut Owner : dis précisément quoi).
5. Réponds en 5 lignes : cause, correctif, relance, vérification, ce qui reste à faire.
Prévention obligatoire pour « corrigé » ou « résolu » : --prevention "ce qui empêchera la panne de revenir" (garde-fou ajouté,
consigne modifiée, horaire étalé…). S'il n'y en a pas, écris pourquoi et ce qu'il faudrait : ne fais pas semblant.
Rien n'est publié, envoyé, supprimé ou dépensé pour réparer ; aucune habilitation, aucun compte ni secret n'est modifié.""" %
            dict(t, it=IT, proc=os.path.join(HERE, "PROCESS-IT.md"), cli=CLI, job=t.get("job") or "—", run=t.get("run") or "—"))


def _texts(o):
    if isinstance(o, dict):
        if isinstance(o.get("payloads"), list):
            return [p["text"] for p in o["payloads"] if isinstance(p, dict) and p.get("text")]
        for v in o.values():
            found = _texts(v)
            if found:
                return found
    return []


def dispatch_next():
    if not IT:
        return
    if not dispatching.acquire(blocking=False):
        return
    gate = open(FILE + ".dispatch", "w")
    try:
        fcntl.flock(gate, fcntl.LOCK_EX | fcntl.LOCK_NB)   # un seul ticket à la fois, même depuis un autre processus
    except OSError:
        gate.close()
        dispatching.release()
        return
    try:
        with Store() as d:
            stale = now() - 6 * 3600000
            todo = [t for t in d["tickets"] if t["assigne"] == IT and t["tentatives"] < 3 and t.get("prochain", 0) <= now() and
                    (t["statut"] == "nouveau" or (t["statut"] == "en cours" and t["maj"] < stale))]
            todo.sort(key=lambda t: (["critique", "haute", "moyenne", "basse"].index(t["gravite"]), t["ouvert"]))
            if not todo:
                return
            t = todo[0]
            t["tentatives"] += 1
            log(t, "Surveillance", "Transmis au responsable IT (tentative %d)." % t["tentatives"])
            tid, msg, depart = t["id"], brief(t), now()
        binary = config.openclaw_bin()
        env = dict(os.environ, PATH=os.path.dirname(binary) + ":" + os.environ.get("PATH", ""))
        try:
            r = subprocess.run([binary, "agent", "--agent", IT, "--session-key", "agent:%s:incident-%s" % (IT, tid.lower()),
                                "--timeout", "1500", "--json", "--message", msg], capture_output=True, text=True, timeout=1700, env=env, cwd=HERE)
            text = ""
            if "{" in r.stdout:
                text = "\n".join(_texts(json.JSONDecoder().raw_decode(r.stdout[r.stdout.find("{"):])[0]))
            failed = r.returncode != 0 and not text.strip()
            note = ("Compte rendu du responsable IT : " + text) if text.strip() else \
                   "Le responsable IT n'a pas rendu de compte rendu (%s)." % clean((r.stderr or "")[-200:] or "travail confié à l'équipe en arrière-plan", 220)
        except Exception as e:
            failed, note = True, "Transmission au responsable IT interrompue : %s" % clean(e, 200)
        with Store() as d:
            t = find(d, tid)
            suivi = any(h["at"] >= depart and (h["qui"] == IT or h["qui"] in it_team()) for h in t["historique"])
            if failed and (suivi or "Stopped waiting after" in note):
                # l'IT travaille ou a déjà conclu : on garde son statut au lieu de rouvrir le ticket
                log(t, "Surveillance", "Compte rendu final non reçu dans le délai ; statut de l'IT conservé.")
                if t["statut"] == "nouveau":
                    t["statut"] = "en cours"
                return
            if failed:
                # le moteur n'a pas pu joindre l'agent : nouvel essai plus tard, sans compter la tentative
                t["tentatives"] -= 1
                fin = reprise(note, now())   # quota du moteur : inutile de réessayer avant la réinitialisation annoncée
                t["statut"], t["prochain"] = "nouveau", fin or now() + 20 * 60000
                log(t, "Surveillance", note + (" Quota atteint : nouvel essai à %s, après la réinitialisation." % time.strftime("%H:%M", time.localtime(fin / 1000)) if fin else " Nouvel essai dans 20 min."))
                return
            log(t, IT, note)
            if t["statut"] == "nouveau":
                t["statut"] = "en cours"
    finally:
        fcntl.flock(gate, fcntl.LOCK_UN)
        gate.close()
        dispatching.release()


# ---------- verrous de navigateur périmés (le Mac change de nom réseau : Chromium refuse alors de démarrer) ----------

def verrous():
    """Retire les liens Singleton* d'un profil dont le processus propriétaire est mort et qu'aucun navigateur n'utilise."""
    procs = None
    for lock in glob.glob(os.path.join(HOME, "browser", "*", "user-data", "SingletonLock")):
        if not os.path.islink(lock):
            continue
        pid = os.readlink(lock).rsplit("-", 1)[-1]
        if not pid.isdigit():
            continue
        try:
            os.kill(int(pid), 0)
            continue                       # processus vivant : on ne touche à rien
        except ProcessLookupError:
            pass
        except OSError:
            continue
        profile = os.path.dirname(lock)
        if procs is None:
            r = subprocess.run(["/bin/ps", "-axww", "-o", "command="], capture_output=True, text=True, timeout=20)
            if r.returncode:
                return
            procs = r.stdout
        if "--user-data-dir=" + profile in procs:
            continue
        for n in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
            p = os.path.join(profile, n)
            if os.path.islink(p):
                os.remove(p)


# ---------- mails : chaque ticket (ouverture + chaque changement de statut) et bilan hebdomadaire ----------

MAIL_TO = ""
def _gog():
    return [shutil.which("gog") or "gog", "-a", COMPTE, "--no-input"]
MAILS = True
BILAN_JOUR, BILAN_HEURE = 4, 17          # vendredi 17h (heure du Mac) : bilan complet de la semaine
COULEUR = {"nouveau": "#2f6fe0", "en cours": "#d48806", "corrigé": "#7c4ddb", "bloqué": "#d93025", "résolu": "#1e8e3e", "fermé": "#5f6368"}
GRAV = {"critique": "#d93025", "haute": "#e8710a", "moyenne": "#d4a106", "basse": "#5f6368"}
SENS = {"nouveau": "Nouveau ticket ouvert", "en cours": "Prise en charge par le pôle IT", "corrigé": "Correctif appliqué, vérification en attente",
        "bloqué": "Bloqué : ton action est nécessaire", "résolu": "Résolu et vérifié", "fermé": "Ticket fermé"}


def _e(x):
    return str(x or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _d(ms):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(ms / 1000)) if ms else "—"


def _badge(txt, color):
    return '<span style="display:inline-block;padding:3px 10px;border-radius:12px;background:%s;color:#fff;font-size:12px;font-weight:600">%s</span>' % (color, _e(txt))


def _page(titre, sous, corps):
    return ('<div style="font-family:-apple-system,Segoe UI,Arial,sans-serif;background:#f4f6fa;padding:24px;color:#1f2430">'
            '<div style="max-width:720px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;border:1px solid #e3e7ef">'
            '<div style="background:#14192a;color:#fff;padding:18px 24px"><div style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#e6c34a">'
            'Pôle IT</div><div style="font-size:20px;font-weight:700;margin-top:4px">%s</div><div style="font-size:13px;color:#b9c3d8;margin-top:4px">%s</div></div>'
            '<div style="padding:20px 24px">%s</div><div style="padding:12px 24px;background:#f8f9fc;color:#7a8396;font-size:11px">'
            'Envoyé automatiquement par le suivi des bugs du QG · détail complet dans l\'onglet IT · Bugs du QG.</div></div></div>') % (_e(titre), _e(sous), corps)


def _rows(pairs):
    return '<table style="width:100%%;border-collapse:collapse;font-size:14px">%s</table>' % "".join(
        '<tr><td style="padding:7px 10px;color:#5f6b7f;width:170px;vertical-align:top;border-bottom:1px solid #eef1f6">%s</td>'
        '<td style="padding:7px 10px;border-bottom:1px solid #eef1f6">%s</td></tr>' % (_e(k), v) for k, v in pairs if v)


def demande_owner(t):
    """Ce que le propriétaire doit faire : le texte du dernier passage au statut « bloqué » (pas la ligne du mail)."""
    last = next((h["texte"] for h in reversed(t["historique"]) if h["texte"].startswith("Statut « bloqué »")), t["erreur"])
    return last.replace("Statut « bloqué ». ", "")


def ticket_html(t):
    _, title = roles()
    agent = "%s (%s)" % (title.get(t["agent"], t["agent"]), t["agent"])
    bloc = ""
    if t["statut"] == "bloqué":
        bloc = ('<div style="margin:0 0 16px;padding:12px 14px;border-left:4px solid #d93025;background:#fdecea;border-radius:6px">'
                '<b>Ce que tu dois faire :</b><br>%s</div>' % _e(demande_owner(t)))
    info = _rows([("Statut", _badge(t["statut"], COULEUR.get(t["statut"], "#5f6368"))), ("Gravité", _badge(t["gravite"], GRAV.get(t["gravite"], "#5f6368"))),
                  ("Agent concerné", _e(agent)), ("Pôle", _e(t.get("pole"))), ("Demande / tâche", _e(t["demande"])), ("Type de problème", _e(t["categorie"])),
                  ("Erreur constatée", _e(t["erreur"])), ("Occurrences", str(t["occurrences"])), ("Ouvert le", _d(t["ouvert"])), ("Dernier échec", _d(t["derniere"])),
                  ("Assigné à", _e("Owner" if t["assigne"] == "Owner" else "Pôle IT")), ("Cause identifiée", _e(t.get("cause"))),
                  ("Correctif appliqué", _e(t.get("correctif"))), ("Vérification", _e(t.get("verification"))), ("Pour l'avenir", _e(t.get("prevention"))), ("Résolu le", _d(t.get("resolu")) if t.get("resolu") else "")])
    hist = "".join('<tr><td style="padding:6px 8px;color:#5f6b7f;white-space:nowrap;vertical-align:top;font-size:12px">%s</td>'
                   '<td style="padding:6px 8px;font-size:12px;vertical-align:top"><b>%s</b></td><td style="padding:6px 8px;font-size:13px">%s</td></tr>'
                   % (_d(h["at"]), _e(h["qui"]), _e(h["texte"][:500])) for h in t["historique"][-12:])
    corps = (bloc + info + '<h3 style="font-size:14px;margin:22px 0 8px;color:#14192a">Historique (traçabilité)</h3>'
             '<table style="width:100%%;border-collapse:collapse;background:#f8f9fc;border-radius:8px">%s</table>' % hist)
    return _page("%s · %s" % (t["id"], SENS.get(t["statut"], t["statut"])), "%s — %s" % (title.get(t["agent"], t["agent"]), t["demande"]), corps)


def bilan_html(jours=7):
    with Store() as d:
        tk = list(d["tickets"])
    _, title = roles()
    since = now() - jours * DAY
    nouveaux = [t for t in tk if t["ouvert"] >= since]
    res = [t for t in tk if t.get("resolu", 0) >= since and t["statut"] == "résolu"]
    ouverts = [t for t in tk if t["statut"] in OPEN]
    bloques = [t for t in ouverts if t["statut"] == "bloqué"]
    dur = [(t["resolu"] - t["ouvert"]) / 3600000 for t in res]
    by = {}
    for t in tk:
        if t["derniere"] >= since:
            by[t["agent"]] = by.get(t["agent"], 0) + 1
    kpi = lambda n, l, c: ('<td style="padding:12px;text-align:center;border:1px solid #eef1f6"><div style="font-size:26px;font-weight:700;color:%s">%s</div>'
                           '<div style="font-size:12px;color:#5f6b7f">%s</div></td>' % (c, n, l))
    corps = ('<table style="width:100%%;border-collapse:collapse;margin-bottom:18px"><tr>%s%s%s%s%s</tr></table>'
             % (kpi(len(nouveaux), "nouveaux", "#2f6fe0"), kpi(len(res), "résolus", "#1e8e3e"), kpi(len(ouverts), "encore ouverts", "#d48806"),
                kpi(len(bloques), "bloqués (toi)", "#d93025"), kpi(("%.1f h" % (sum(dur) / len(dur))) if dur else "—", "délai moyen", "#14192a")))
    def table(titre, lst, cols):
        if not lst:
            return '<h3 style="font-size:15px;margin:20px 0 6px">%s</h3><p style="color:#7a8396;font-size:13px">Aucun.</p>' % _e(titre)
        head = "".join('<th style="text-align:left;padding:7px 8px;font-size:12px;color:#5f6b7f;border-bottom:2px solid #e3e7ef">%s</th>' % c for c, _ in cols)
        body = "".join("<tr>%s</tr>" % "".join('<td style="padding:7px 8px;font-size:13px;border-bottom:1px solid #eef1f6;vertical-align:top">%s</td>' % f(t) for _, f in cols) for t in lst)
        return '<h3 style="font-size:15px;margin:20px 0 6px">%s (%d)</h3><table style="width:100%%;border-collapse:collapse">%s%s</table>' % (_e(titre), len(lst), "<tr>%s</tr>" % head, body)
    who = lambda t: _e(title.get(t["agent"], t["agent"]))
    st = lambda t: _badge(t["statut"], COULEUR.get(t["statut"], "#5f6368"))
    corps += table("À débloquer par toi", bloques, [("Ticket", lambda t: "<b>%s</b>" % t["id"]), ("Agent", who), ("Tâche", lambda t: _e(t["demande"])),
                   ("Action attendue", lambda t: _e(demande_owner(t)[:300]))])
    corps += table("Résolus cette semaine", res, [("Ticket", lambda t: "<b>%s</b>" % t["id"]), ("Agent", who), ("Tâche", lambda t: _e(t["demande"])),
                   ("Cause", lambda t: _e(t.get("cause") or "—")), ("Correctif / vérification", lambda t: _e((t.get("correctif") or t.get("verification") or "—")[:300]))])
    corps += table("Encore ouverts", [t for t in ouverts if t["statut"] != "bloqué"], [("Ticket", lambda t: "<b>%s</b>" % t["id"]), ("Statut", st),
                   ("Gravité", lambda t: _badge(t["gravite"], GRAV.get(t["gravite"], "#5f6368"))), ("Agent", who), ("Tâche", lambda t: _e(t["demande"])),
                   ("Erreur", lambda t: _e(t["erreur"][:180]))])
    corps += table("Tous les tickets ouverts cette semaine", nouveaux, [("Ticket", lambda t: "<b>%s</b>" % t["id"]), ("Ouvert", lambda t: _d(t["ouvert"])),
                   ("Statut", st), ("Agent", who), ("Type", lambda t: _e(t["categorie"])), ("Occurrences", lambda t: str(t["occurrences"]))])
    top = "".join("<li>%s : %d ticket(s)</li>" % (_e(title.get(a, a)), n) for a, n in sorted(by.items(), key=lambda x: -x[1])[:8])
    corps += '<h3 style="font-size:15px;margin:20px 0 6px">Agents les plus touchés</h3><ul style="font-size:13px">%s</ul>' % (top or "<li>aucun</li>")
    return _page("Bilan hebdomadaire des tickets", "Semaine du %s au %s" % (time.strftime("%d/%m", time.localtime(since / 1000)), time.strftime("%d/%m/%Y")), corps)


def _gog_env():
    env = dict(os.environ)
    try:
        with open(os.path.join(HOME, ".env")) as f:
            for line in f:
                k, _, v = line.strip().partition("=")
                if k.startswith("GOG_") and v:
                    env[k] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return env


def _send(subject, html, thread=None, attach=None):
    cmd = _gog() + ["gmail", "send", "--json", "--to", MAIL_TO, "--subject", subject, "--body-html", html,
                 "--body", "Version HTML uniquement : ouvre ce mail dans Gmail."]
    if thread:
        cmd += ["--thread-id", thread]
    if attach:
        cmd += ["--attach", attach]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, env=_gog_env())
    if r.returncode:
        raise RuntimeError(clean(r.stderr or r.stdout, 300))
    try:
        o = json.loads(r.stdout)
        o = o.get("result", o) if isinstance(o, dict) else {}
        return o.get("threadId") or o.get("thread_id") or thread
    except ValueError:
        return thread


def mail_tick():
    if not MAILS:
        return
    """Envoie un mail pour chaque ticket nouveau ou dont le statut a changé, puis le rapport PDF de fin de semaine."""
    with Store() as d:
        if "mails" not in d:   # mise en service : les tickets existants ne sont pas renvoyés un par un
            d["mails"] = {"depuis": now()}
            for t in d["tickets"]:
                t["mail_statut"] = t["statut"]
        todo = [(t["id"], t["statut"], t.get("mail_thread")) for t in d["tickets"] if t.get("mail_statut") != t["statut"]]
    for tid, st, thread in todo[:15]:
        with Store() as d:
            t = find(d, tid)
            html, subject = ticket_html(t), "[IT] %s · %s · %s" % (tid, st, t["demande"][:70])
        try:
            th = _send(subject, html, thread)
        except Exception as e:
            sys.stderr.write("mail %s : %s\n" % (tid, e))
            continue
        with Store() as d:
            t = find(d, tid)
            t["mail_statut"], t["mail_thread"] = st, th or thread
            log(t, "Surveillance", "Mail « %s » envoyé à %s." % (st, MAIL_TO))
    lt = time.localtime()
    week = time.strftime("%G-%V", lt)
    with Store() as d:
        due = lt.tm_wday == BILAN_JOUR and lt.tm_hour >= BILAN_HEURE and d["mails"].get("bilan") != week
    if due:
        try:
            try:
                import rapport_it
                rapport_it.envoyer()
            except Exception as e:       # sans PDF, le bilan part quand même
                sys.stderr.write("rapport PDF : %s\n" % e)
                _send("[IT] Bilan hebdomadaire des tickets — semaine %s" % time.strftime("%V/%Y", lt), bilan_html())
            with Store() as d:
                d["mails"]["bilan"] = week
        except Exception as e:
            sys.stderr.write("bilan IT : %s\n" % e)


def run():
    n = 0
    while True:
        try:
            verrous()
        except Exception as e:
            sys.stderr.write("verrous : %s\n" % e)
        try:
            scan(sessions=n % 3 == 0)
            threading.Thread(target=dispatch_next, daemon=True).start()
            threading.Thread(target=mail_tick, daemon=True).start()
        except Exception as e:
            sys.stderr.write("incidents : %s\n" % e)
        n += 1
        time.sleep(300)


# ---------- lecture pour le QG ----------

def get():
    with Store() as d:
        out = {"tickets": d["tickets"][-400:], "now": now()}
    boss, title = roles()
    out["titres"] = title
    since = now() - 30 * DAY
    daily = {}
    for r in _ro(DB, "select agent_id,status,coalesce(ended_at,created_at) t,terminal_summary s from task_runs where runtime='cron' and created_at>?", (since,)):
        day = time.strftime("%Y-%m-%d", time.localtime(r["t"] / 1000))
        k = daily.setdefault(day, [0, 0, 0])
        k[0 if r["status"] == "succeeded" and not partial(r["s"]) else 1 if r["status"] == "succeeded" else 2] += 1
    out["controles"] = daily
    return out


def action(data):
    """Actions de Owner depuis le QG : note, résolu, fermer, relancer l'analyse IT."""
    kind, texte = data.get("kind"), clean(data.get("texte"), 1500)
    with Store() as d:
        t = find(d, str(data.get("id", "")))
        if kind == "note":
            if not texte:
                raise ValueError("Écris la note.")
            log(t, "Owner", texte)
        elif kind in ("résolu", "fermé"):
            t["statut"], t["resolu"] = kind, now()
            log(t, "Owner", texte or ("Marqué résolu par Owner." if kind == "résolu" else "Fermé par Owner."))
        elif kind == "relancer":
            t["statut"], t["tentatives"], t["assigne"] = "nouveau", 0, IT
            log(t, "Owner", texte or "Renvoyé au pôle IT pour une nouvelle analyse.")
        else:
            raise ValueError("Action inconnue.")
    if kind == "relancer":
        threading.Thread(target=dispatch_next, daemon=True).start()
    return {"ok": True}


# ---------- commande en ligne pour l'équipe IT ----------

AIDE = """Suivi des bugs — commandes (toute action est horodatée et signée) :
  %(c)s liste [--tous]                         tickets ouverts (ou tous)
  %(c)s voir BUG-0001                          détail et historique
  %(c)s note BUG-0001 --par <ton id> --texte "…"     tracer une étape (diagnostic, test, relance…)
  %(c)s statut BUG-0001 <en cours|corrigé|résolu|bloqué> --par <ton id> --texte "…"
        [--cause "…"] [--correctif "…"] [--verification "…"] [--prevention "…"] [--famille <nom>]
     corrigé exige --correctif ; résolu exige --verification ; les deux exigent --prevention (ce qui évitera le retour) ;
     bloqué exige --texte (ce que le propriétaire doit faire)
  %(c)s rapport [--jours 7]                    rapport (Markdown) pour le CEO et le propriétaire
  %(c)s prevention BUG-0001 --par <ton id> --texte "…" [--famille <nom>]   ce qui évitera le retour (sans changer le statut)
  %(c)s rapport-pdf                            rapport hebdomadaire PDF (courbes, causes, prévention)""" % {"c": CLI}


def _arg(argv, name, default=""):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def rapport(jours=7):
    with Store() as d:
        tk = list(d["tickets"])
    since = now() - jours * DAY
    recent = [t for t in tk if t["derniere"] >= since or t.get("resolu", 0) >= since]
    ouverts = [t for t in tk if t["statut"] in OPEN]
    res = [t for t in tk if t.get("resolu", 0) >= since and t["statut"] == "résolu"]
    dur = [(t["resolu"] - t["ouvert"]) / 3600000 for t in res]
    by = {}
    for t in recent:
        by[t["agent"]] = by.get(t["agent"], 0) + t["occurrences"]
    L = ["# Rapport IT — %d derniers jours (%s)" % (jours, time.strftime("%d/%m/%Y")), "",
         "- Tickets ouverts : %d (dont %d bloqués, en attente de Owner)" % (len(ouverts), sum(t["statut"] == "bloqué" for t in ouverts)),
         "- Résolus sur la période : %d · délai moyen : %s" % (len(res), ("%.1f h" % (sum(dur) / len(dur))) if dur else "—"), "",
         "## Agents les plus touchés"] + ["- %s : %d échec(s)" % (a, n) for a, n in sorted(by.items(), key=lambda x: -x[1])[:8]] + ["", "## Tickets ouverts"]
    L += ["- %s [%s · %s] %s — %s : %s" % (t["id"], t["gravite"], t["statut"], t["agent"], t["demande"], t["erreur"][:160]) for t in ouverts] or ["- aucun"]
    L += ["", "## Résolus"] + (["- %s %s — cause : %s · correctif : %s" % (t["id"], t["demande"], t["cause"] or "—", t["correctif"] or "—") for t in res] or ["- aucun"])
    return "\n".join(L)


def cli(argv):
    if not argv or argv[0] in ("aide", "-h", "--help"):
        return print(AIDE)
    cmd = argv[0]
    if cmd == "liste":
        with Store() as d:
            for t in d["tickets"]:
                if "--tous" in argv or t["statut"] in OPEN:
                    print("%s | %s | %s | %s | %s | %s | %s" % (t["id"], t["statut"], t["gravite"], t["agent"], t["demande"][:60], t["categorie"], t["erreur"][:120]))
        return
    if cmd == "rapport":
        return print(rapport(int(_arg(argv, "--jours", "7"))))
    if cmd == "rapport-pdf":
        import rapport_it
        return print(rapport_it.generer(int(_arg(argv, "--jours", "7")))[0])
    if cmd == "bilan-mail":
        _send("[IT] Bilan des tickets — %s" % time.strftime("%d/%m/%Y"), bilan_html(int(_arg(argv, "--jours", "7"))))
        return print("Bilan envoyé à " + MAIL_TO)
    if len(argv) < 2:
        raise SystemExit(AIDE)
    with Store() as d:
        t = find(d, argv[1])
        if cmd == "voir":
            return print(json.dumps(t, ensure_ascii=False, indent=1))
        par, texte = clean(_arg(argv, "--par"), 60), clean(_arg(argv, "--texte"), 1500)
        if not par:
            raise SystemExit("Indique qui agit : --par <ton id d'agent>.")
        if cmd == "note":
            if not texte:
                raise SystemExit("--texte obligatoire.")
            log(t, par, texte)
        elif cmd == "prevention":
            if not texte:
                raise SystemExit("--texte obligatoire : qu'est-ce qui empêchera la panne de revenir ?")
            t["prevention"] = texte[:800]
            if _arg(argv, "--famille"):
                t["famille"] = clean(_arg(argv, "--famille"), 30)
            log(t, par, "Prévention : " + texte)
        elif cmd == "statut":
            st = argv[2] if len(argv) > 2 else ""
            if st not in ("en cours", "corrigé", "résolu", "bloqué"):
                raise SystemExit("Statut possible : en cours, corrigé, résolu, bloqué.")
            for k in ("cause", "correctif", "verification", "prevention", "famille"):
                v = clean(_arg(argv, "--" + k), 800)
                if v:
                    t[k] = v
            if st == "corrigé" and not t["correctif"]:
                raise SystemExit("--correctif obligatoire : qu'as-tu changé (fichier, réglage, sauvegarde) ?")
            if st == "résolu" and not t["verification"]:
                raise SystemExit("--verification obligatoire : quelle preuve montre que ça marche ?")
            if st in ("corrigé", "résolu") and not t.get("prevention"):
                raise SystemExit("--prevention obligatoire : qu'est-ce qui empêchera cette panne de revenir ? (sinon, dis pourquoi rien n'est possible)")
            if st == "bloqué" and not texte:
                raise SystemExit("--texte obligatoire : que doit faire Owner, précisément ?")
            t["statut"] = st
            if st == "résolu":
                t["resolu"] = now()
            if st == "bloqué":
                t["assigne"] = "Owner"
            log(t, par, "Statut « %s ». %s" % (st, texte))
        else:
            raise SystemExit(AIDE)
    print("OK")


if __name__ == "__main__":
    cli(sys.argv[1:])
