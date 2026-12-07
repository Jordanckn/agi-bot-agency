"""Onglet « Ventes » : suivi d'un objectif commercial, à partir de données réelles uniquement.

L'agent commercial est choisi dans Paramètres. Le QG lit, dans son dossier de travail (formats : dossier examples/ventes) :
  livrables/pipeline.json     chiffres réels et objectifs
  livrables/decisions.json    ce qui attend ton arbitrage
  livrables/rapports/*.md     rapports AAAA-MM-JJ-(matin|soir|comite).md
  MANDATS.md                  liste sous « ## Mandats accordés »
Rien n'est estimé : une valeur absente s'affiche « — ».
"""
import json, os, re, sqlite3, time

import config
import meetings
import reglages

ETAPES = [("identifiees", "Entreprises identifiées"), ("qualifiees", "Prospects qualifiés"), ("contactees", "Prospects contactés"),
          ("reponses_positives", "Réponses positives"), ("rdv_programmes", "RDV programmés"), ("rdv_realises", "RDV réalisés"),
          ("propositions", "Propositions"), ("signes", "Clients signés")]


def agent():
    a = reglages.get().get("agent_ventes", "")
    return a if a and meetings.workspace(a) else ""


def espace():
    a = agent()
    return os.path.expanduser(meetings.workspace(a)) if a else ""


def lire(nom, defaut):
    d = espace()
    if not d:
        return defaut
    try:
        with open(os.path.join(d, nom)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return defaut
    return got if isinstance(got, type(defaut)) else defaut


def chaine(a):
    out = []
    if not a:
        return out
    try:
        c = sqlite3.connect("file:%s?mode=ro" % config.state_db(), uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        for r in c.execute("select name,enabled,job_json,state_json from cron_jobs where agent_id=? or owner_agent_id=?", (a, a)):
            job, st = json.loads(r["job_json"] or "{}"), json.loads(r["state_json"] or "{}")
            st, s = st.get("state", st), job.get("schedule", {})
            out.append({"nom": r["name"], "actif": bool(r["enabled"]), "quand": s.get("expr", ""), "prochain": st.get("nextRunAtMs"),
                        "dernier": st.get("lastRunAtMs"), "statut": st.get("lastRunStatus") or st.get("lastStatus"),
                        "erreur": str(st.get("lastError") or "")[:160]})
        c.close()
    except sqlite3.Error:
        pass
    return sorted(out, key=lambda x: x["quand"])


def rapports():
    d = os.path.join(espace(), "livrables", "rapports") if espace() else ""
    try:
        noms = sorted((n for n in os.listdir(d) if re.fullmatch(r"\d{4}-\d{2}-\d{2}-(matin|soir|comite)\.md", n)), reverse=True)
    except OSError:
        return [], ""
    texte = ""
    matin = next((n for n in noms if n.endswith("-matin.md")), None)
    if matin:
        with open(os.path.join(d, matin), errors="replace") as f:
            texte = f.read(9000)
    return [{"nom": n, "at": int(os.path.getmtime(os.path.join(d, n)) * 1000)} for n in noms[:8]], texte


def mandats():
    try:
        with open(os.path.join(espace(), "MANDATS.md"), errors="replace") as f:
            bloc = f.read().split("## Mandats accordés", 1)[1].split("\n## ", 1)[0]
    except (OSError, IndexError):
        return []
    return [x.strip()[2:].strip()[:300] for x in bloc.splitlines() if x.strip().startswith("- ")][:12]


def decisions():
    return [{"type": str(x.get("type", "Décision"))[:40], "titre": str(x["titre"])[:140], "detail": str(x.get("detail", ""))[:300]}
            for x in lire(os.path.join("livrables", "decisions.json"), []) if isinstance(x, dict) and x.get("titre")][:20]


def drapeau():
    return os.path.join(espace(), "livrables", "STOP-PROSPECTION.flag") if espace() else ""


def action(data):
    """Pose ou retire le drapeau d'arrêt de la prospection, que les consignes des agents doivent vérifier."""
    kind = data.get("kind")
    if kind not in ("stop", "reprendre"):
        raise ValueError("Action inconnue.")
    f = drapeau()
    if not f:
        raise ValueError("Choisis d'abord l'agent commercial dans Paramètres.")
    if kind == "stop":
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w") as out:
            out.write("Prospection coupée le %s depuis le QG. Aucun envoi de prospection tant que ce fichier existe.\n" % time.strftime("%d/%m/%Y %H:%M"))
    elif os.path.exists(f):
        os.remove(f)
    return {"stop": os.path.exists(f)}


def info():
    a = agent()
    liste, texte = rapports()
    return {"agent": a, "nom": meetings.label(a) if a else "", "objectif": reglages.get()["objectif_clients"], "etapes": ETAPES,
            "pipeline": lire(os.path.join("livrables", "pipeline.json"), {}), "chaine": chaine(a), "decisions": decisions(),
            "rapports": liste, "rapport_matin": texte, "mandats": mandats(), "drapeau": drapeau(),
            "stop": bool(a) and os.path.exists(drapeau()), "now": int(time.time() * 1000)}
