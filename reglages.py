"""Paramètres du QG, modifiables depuis l'onglet « Paramètres ». Rien de secret ici."""
import json, os, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "meetings", "reglages.json")
DEFAUTS = {"nom_qg": "", "nom_agence": "", "agent_it": "", "agent_ventes": "", "objectif_clients": 10, "mails_actifs": False, "mail_rapports": "", "mail_compte": "",
           "bilan_jour": 4, "bilan_heure": 17, "reunion_minutes": 25, "parole_secondes": 150, "reunions_periodiques": True, "periode_jours": 14}
BORNES = {"objectif_clients": (1, 10000), "bilan_jour": (0, 6), "bilan_heure": (0, 23), "reunion_minutes": (10, 60), "parole_secondes": (60, 300), "periode_jours": (1, 90)}


def get():
    try:
        with open(FILE) as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    return dict(DEFAUTS, **{k: v for k, v in saved.items() if k in DEFAUTS})


def apply():
    """Reporte les réglages dans les modules en cours d'exécution."""
    import meetings, incidents
    r = get()
    meetings.BUDGET, meetings.SPEAK, meetings.EVERY = r["reunion_minutes"] * 60, r["parole_secondes"], r["periode_jours"] * 86400
    meetings.PERIODIQUE = r["reunions_periodiques"]
    incidents.MAIL_TO, incidents.BILAN_JOUR, incidents.BILAN_HEURE = r["mail_rapports"], r["bilan_jour"], r["bilan_heure"]
    incidents.MAILS = bool(r["mails_actifs"] and r["mail_rapports"] and r["mail_compte"])
    incidents.IT, incidents.COMPTE = r["agent_it"], r["mail_compte"]


def save(data):
    old, new = get(), get()
    for k, d in DEFAUTS.items():
        if k not in data:
            continue
        v = data[k]
        if isinstance(d, bool):
            new[k] = bool(v)
        elif isinstance(d, int):
            lo, hi = BORNES[k]
            try:
                v = int(v)
            except (TypeError, ValueError):
                raise ValueError("Nombre attendu pour « %s »." % k)
            if not lo <= v <= hi:
                raise ValueError("« %s » doit être entre %d et %d." % (k.replace("_", " "), lo, hi))
            new[k] = v
        else:
            v = str(v).strip()
            if k in ("mail_rapports", "mail_compte"):
                if v and not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", v):
                    raise ValueError("Adresse e-mail invalide (une seule adresse).")
            elif k in ("agent_it", "agent_ventes"):
                if v and not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", v):
                    raise ValueError("Identifiant d'agent invalide.")
            elif len(v) > 40:
                raise ValueError("40 caractères maximum pour un nom.")
            new[k] = v
    with open(FILE + ".tmp", "w") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
    os.replace(FILE + ".tmp", FILE)
    apply()
    if new["periode_jours"] != old["periode_jours"] or (new["reunions_periodiques"] and not old["reunions_periodiques"]):
        with open(os.path.join(HERE, "meetings", "calendrier.json"), "w") as f:
            json.dump({"next": time.time() + new["periode_jours"] * 86400}, f)
    return new
