"""Rapport hebdomadaire du pôle IT en PDF : chiffres, courbes et explications simples, sans liste de tickets.

Les données viennent d'OpenClaw (exécutions des automatisations), du suivi des bugs (incidents.json) et des statistiques
du QG. Le PDF est fabriqué avec Google Chrome sans fenêtre. Un instantané de chaque semaine est gardé pour comparer.

  python3 rapport_it.py              fabrique le PDF et affiche son chemin
  python3 rapport_it.py --envoyer    le fabrique et l'envoie par mail
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, time

import config
import incidents as I
import reglages

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "meetings", "rapports-it")
CHROME = [os.environ.get("CHROME_BIN") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chromium-browser"]
DAY = I.DAY
BLEU, AQUA, BON, ALERTE, CRITIQUE, VIOLET, GRIS = "#257de0", "#00b894", "#0aac23", "#fbb315", "#dc3c3d", "#6a4ce2", "#b9bec7"

# Familles de problèmes, expliquées sans jargon. « protection » dit ce qui empêche le retour :
#   auto = le QG le répare tout seul ; fix = la cause a été corrigée ; veille = on surveille, rien ne l'empêche vraiment
FAMILLES = {
    "quota": ("🔋", "Quota de l'abonnement IA épuisé", "Tous les agents partagent le même compte : quand sa limite est atteinte, plus rien ne démarre.",
              "veille", "Modèles plus économes attribués selon la mission. Aucun compte de secours : la panne peut revenir.",
              r"quota|usage limit|temporarily unavailable"),
    "liaison": ("🔗", "Compte IA reconnecté ou remplacé", "Après une reconnexion, les tâches programmées restaient attachées à l'ancien accès.",
                "auto", "Un gardien vérifie toutes les 10 minutes et rebranche les tâches. Un compte supprimé reste à reconnecter à la main.",
                r"signed in again|reconnect|replaced|removed or signed out|auth order|profil.*(retiré|expiré|remplacé)|refresh_failed"),
    "verrou": ("🔒", "Navigateur d'un agent bloqué", "Un « verrou » resté après une fermeture ratée empêchait le navigateur de redémarrer.",
               "auto", "Le QG retire seul ces verrous abandonnés, toutes les 5 minutes.", r"verrou|singletonlock|profile lock"),
    "navigateur": ("🌐", "Pages web lentes ou illisibles", "L'agent n'arrivait pas à lire une page dans le temps imparti.",
                   "veille", "Consignes de reprise limitées à la lecture, sans jamais rejouer un envoi.", r"browser|navigateur|page.*illisible"),
    "moteur": ("⚙️", "Moteur saturé ou tâche trop longue", "Trop de travail en même temps sur la machine : une tâche ne démarre pas ou dépasse son délai.",
               "veille", "Nombre d'agents plafonné. La puissance de la machine reste la limite.",
               r"gateway|setup timed out|not admitted|semantic_stall|deadline|timed out|délai|saturation|overloaded"),
    "meta": ("📊", "Autorisations Facebook / Instagram", "La plateforme refusait certaines lectures (statistiques, messages) ou une mesure n'existait plus.",
             "fix", "Nouvelle autorisation avec accès aux statistiques, méthode de collecte mise à jour, messages lus par le navigateur.",
             r"insights|meta|code 10|code ?100|instagram_manage|read_insights|post_impressions"),
    "google": ("✉️", "Connexion Google expirée", "Google a coupé l'accès à une boîte mail. Tant que l'application reste en mode « test », cela revient environ tous les 7 jours.",
               "veille", "Aucune protection tant que l'application Google n'est pas passée « en production » puis reconnectée.", r"invalid_grant|jeton google|gmail.*(expir|révoqu)"),
    "consigne": ("📝", "Consigne mal comprise", "Un ordre sans date de fin continuait d'être appliqué et bloquait un travail quotidien.",
                 "fix", "Décision clarifiée et consigne corrigée.", r"consigne|instruction"),
    "fausse": ("🔔", "Fausse alerte", "Le compte rendu contenait un mot comme « indisponible » alors que le travail était fait.",
               "veille", "L'IT sait les reconnaître. Le détecteur, basé sur des mots, peut encore se tromper.", r"faux positif|faux blocage|lexical"),
    "vide": ("💬", "Réponse de réunion mal lue", "Un responsable avait confié le travail à son équipe, mais la mission s'affichait en échec.",
             "fix", "Ces missions s'affichent désormais « confiée à l'équipe ».", r"réponse vide|extraction"),
    "outil": ("🧰", "Service externe indisponible", "Un outil annexe (CRM, visuels, recherche web) n'a pas répondu.",
              "veille", "Le travail principal continue ; la trace manquante est signalée au responsable.", r"crm|canva|firecrawl|connecteur"),
    "autre": ("🗂️", "Divers et anciennes tâches", "Incidents ponctuels ou tâches programmées qui n'existent plus.",
              "veille", "Tâches obsolètes désactivées.", r"$^"),
}
ORDRE = ("google", "quota", "verrou", "liaison", "meta", "vide", "consigne", "fausse", "outil", "navigateur", "moteur")


def famille(t):
    if t.get("famille") in FAMILLES:
        return t["famille"]
    for text in (t.get("cause") or "", "%s %s" % (t.get("erreur", ""), t.get("demande", ""))):
        for k in ORDRE:
            if re.search(FAMILLES[k][5], text, re.I):
                return k
    return "autre"


def e(x):
    return str(x if x is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def jour(ms):
    return time.strftime("%Y-%m-%d", time.localtime(ms / 1000))


def court(d):
    t = time.strptime(d, "%Y-%m-%d")
    return "%s %s" % (("lun", "mar", "mer", "jeu", "ven", "sam", "dim")[t.tm_wday], time.strftime("%d/%m", t))


def nombre(n):
    if n >= 1e6:
        return ("%.1f M" % (n / 1e6)).replace(".", ",")
    return "{:,}".format(int(n)).replace(",", " ")


def icone(nom):
    for mot, ico in (("ceo", "👑"), ("linkedin", "💼"), ("instagram", "📸"), ("facebook", "👍"), ("mail", "✉️"), ("vidéo", "🎬"), ("video", "🎬"),
                     ("créa", "🎨"), ("crea", "🎨"), ("compt", "🧮"), ("jurid", "⚖️"), ("dev", "💻"), ("référ", "🔎"), ("refer", "🔎"),
                     ("publi", "📣"), ("it", "🛠️"), ("emploi", "🧭")):
        if re.search(r"(^|[-_ ·])%s" % mot, nom.lower()):
            return ico
    return "🤖"


def agents_noms():
    """identifiant -> (nom lisible, pôle)"""
    boss, title = I.roles()
    poles = {p["id"]: p["short"] for p in (config.load() or {}).get("poles", [])}
    try:
        ids = config.agents()
    except (OSError, ValueError, RuntimeError):
        ids = {}
    out = {}
    for aid, v in ids.items():
        pole = poles.get(boss.get(aid, aid)) or title.get(boss.get(aid, aid)) or v.get("name", aid)
        if aid in poles:
            name = "Pôle %s" % poles[aid] if poles[aid] != "CEO" else "CEO"
        else:
            name = "%s (%s)" % (title.get(aid) or v.get("name", aid), pole) if aid in boss else (title.get(aid) or v.get("name", aid))
        out[aid] = (name.replace("Pôle Pôle ", "Pôle "), pole)
    return out


# ---------- collecte ----------

def collecte(jours=7):
    fin = I.now()
    debut = fin - jours * DAY
    days = [jour(fin - i * DAY) for i in range(jours - 1, -1, -1)]
    debut = int(time.mktime(time.strptime(days[0], "%Y-%m-%d")) * 1000)
    with I.Store() as d:
        tk = json.loads(json.dumps(d["tickets"]))
    noms = agents_noms()

    # automatisations
    par_jour = {x: {"ok": 0, "partiel": 0, "echec": 0} for x in days}
    echecs, runs_agents = {}, {}
    try:
        rows = I._ro(I.DB, "select agent_id,status,coalesce(ended_at,created_at) t,terminal_summary s from task_runs "
                           "where runtime='cron' and created_at>=? and status not in ('running','queued')", (debut,))
    except Exception:
        rows = []
    for r in rows:
        k = "echec" if r["status"] != "succeeded" else "partiel" if I.partial(r["s"]) else "ok"
        if jour(r["t"]) in par_jour:
            par_jour[jour(r["t"])][k] += 1
        runs_agents[r["agent_id"]] = runs_agents.get(r["agent_id"], 0) + 1
        if k != "ok":
            echecs[r["agent_id"]] = echecs.get(r["agent_id"], 0) + 1
    tot = {k: sum(v[k] for v in par_jour.values()) for k in ("ok", "partiel", "echec")}
    total = sum(tot.values())

    # tickets
    dans = [t for t in tk if t["derniere"] >= debut or t.get("resolu", 0) >= debut or t["statut"] in I.OPEN]
    ouverts_sem = [t for t in tk if t["ouvert"] >= debut]
    clos = [t for t in tk if t.get("resolu", 0) >= debut and t["statut"] in ("résolu", "fermé")]
    corrige = lambda t: bool(t.get("correctif")) and not re.match(r"\s*aucun", t["correctif"], re.I)
    issue = {"action": sum(t["statut"] == "résolu" and corrige(t) for t in clos),
             "seul": sum(t["statut"] == "résolu" and not corrige(t) for t in clos),
             "classe": sum(t["statut"] == "fermé" for t in clos)}
    encore = [t for t in tk if t["statut"] in I.OPEN]
    herites = sum(t["ouvert"] < debut for t in tk if t["statut"] in I.OPEN or t.get("resolu", 0) >= debut)
    courbe, a, b = [], herites, 0
    for x in days:
        a += sum(jour(t["ouvert"]) == x for t in ouverts_sem)
        b += sum(jour(t["resolu"]) == x for t in clos)
        courbe.append((a, b))
    delais = [(t["resolu"] - t["ouvert"]) / 3600000 for t in clos if t["statut"] == "résolu"]

    # actions du pôle IT
    h = [(t, x) for t in tk for x in t["historique"] if x["at"] >= debut]
    equipe = I.it_team()
    est = lambda q: q in equipe
    actions = {"prises": len({t["id"] for t, x in h if x["qui"] == I.IT and "en cours" in x["texte"][:25]}),
               "diagnostics": sum("diag" in x["qui"] for _, x in h),
               "verifications": sum(re.search("relance|verif|check|test", x["qui"]) is not None for _, x in h),
               "traces": sum(est(x["qui"]) for _, x in h),
               "auto": sum(x["qui"] == "Surveillance" and x["texte"].startswith(("Vérifié après correctif", "Rétabli")) for _, x in h),
               "mails": sum(x["texte"].startswith("Mail «") for _, x in h),
               "rechutes": sum("Rechute" in x["texte"] or "n'a pas suffi" in x["texte"] for _, x in h),
               "toi": sum(x["qui"] == "Owner" for _, x in h)}
    preventions = [t for t in clos if t.get("prevention")]

    # familles
    fam = {}
    for t in dans:
        f = fam.setdefault(famille(t), {"n": 0, "occ": 0, "bloque": 0, "encours": 0, "corrige": 0, "rechutes": 0, "dernier": 0, "prevention": ""})
        f["n"] += 1
        f["occ"] += t["occurrences"]
        f["bloque"] += t["statut"] == "bloqué"
        f["encours"] += t["statut"] in ("nouveau", "en cours")
        f["corrige"] += t["statut"] == "corrigé"
        f["rechutes"] += sum(x["at"] >= debut and ("Rechute" in x["texte"] or "n'a pas suffi" in x["texte"]) for x in t["historique"])
        f["dernier"] = max(f["dernier"], t["derniere"])
        if t.get("prevention"):
            f["prevention"] = t["prevention"]

    # activité de l'agence
    activite = {x: {"min": 0.0, "tokens": 0} for x in days}
    actifs, reponses = set(), 0
    try:
        with open(os.path.join(HERE, "meetings", "statistiques.json")) as f:
            stats = json.load(f)
    except (OSError, ValueError):
        stats = {"agents": {}}
    for aid, s in stats.get("agents", {}).items():
        for x, v in s.get("daily", {}).items():
            if x in activite and any(v):
                activite[x]["min"] += v[0]
                activite[x]["tokens"] += v[1] + v[2]
                actifs.add(aid)
    actifs |= set(runs_agents)
    reunions = 0
    mdir = os.path.join(HERE, "meetings")
    for n in os.listdir(mdir) if os.path.isdir(mdir) else []:
        m = re.match(r"r-(\d{8}-\d{6})\.json$", n)
        if m and time.mktime(time.strptime(m.group(1), "%Y%m%d-%H%M%S")) * 1000 >= debut:
            reunions += 1
    fichiers = 0
    try:
        import livrables
        fichiers = sum(x["at"] >= debut for x in livrables.scan())
    except Exception:
        pass

    touches = {}
    for t in dans:
        if t["derniere"] >= debut or t["statut"] in I.OPEN:
            v = touches.setdefault(t["agent"], {"problemes": 0, "restants": 0})
            v["problemes"] += 1
            v["restants"] += t["statut"] in I.OPEN
    for aid in echecs:
        touches.setdefault(aid, {"problemes": 0, "restants": 0})
    for aid, v in touches.items():
        v["echecs"] = echecs.get(aid, 0)
    sains = sorted(a for a in actifs if a not in touches and a in noms)
    repos = sorted(a for a in noms if a not in actifs and a not in touches)

    attente = []
    for t in encore:
        if t["statut"] == "bloqué":
            attente.append((famille(t), I.demande_owner(t)))

    return {"debut": debut, "fin": fin, "days": days, "par_jour": par_jour, "tot": tot, "total": total,
            "fiabilite": round(100 * tot["ok"] / total) if total else None, "nouveaux": len(ouverts_sem), "herites": herites, "clos": len(clos), "issue": issue,
            "encore": len(encore), "bloques": sum(t["statut"] == "bloqué" for t in encore), "corriges": sum(t["statut"] == "corrigé" for t in encore),
            "courbe": courbe, "delai": sum(delais) / len(delais) if delais else None, "actions": actions, "preventions": len(preventions),
            "familles": fam, "activite": activite, "actifs": len(actifs & set(noms)), "effectif": len(noms), "reunions": reunions, "fichiers": fichiers,
            "touches": touches, "sains": sains, "repos": repos, "noms": noms, "attente": attente}


# Actions qui reviennent à la direction, dites sans commande technique
SIMPLE = {"google": "Reconnecter la boîte Gmail concernée. Pour que cela ne revienne plus tous les 7 jours : passer d'abord l'application Google « en production » (console Google Cloud)."}


def etat(k, f):
    """(couleur, icône, libellé) : ce qu'on peut honnêtement dire pour l'avenir."""
    if f["bloque"]:
        return CRITIQUE, "✋", "Attend ton action"
    if f["encours"]:
        return ALERTE, "⏳", "En cours de traitement"
    if f["corrige"]:
        return VIOLET, "🧪", "Corrigé, à confirmer"
    p = FAMILLES[k][3]
    if p == "auto":
        return BON, "🛡️", "Réglé et protégé"
    if p == "fix":
        return BON, "✅", "Cause corrigée"
    return ALERTE, "👁️", "Réglé, mais peut revenir"


# ---------- graphiques (SVG) ----------

def _axe(maxi, y0, h, w, x0):
    pas = max(1, int(math.ceil(maxi / 4.0)))
    for m in (5, 10, 20, 25, 50, 100, 250, 500):
        if maxi / 4.0 <= m and maxi > 8:
            pas = m
            break
    haut = pas * max(1, int(math.ceil(maxi / float(pas))))
    g = ""
    for v in range(0, haut + 1, pas):
        y = y0 - h * v / float(haut)
        g += '<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/><text x="%d" y="%.1f" class="axe" text-anchor="end">%d</text>' % (
            x0, x0 + w, y, y, "#c2c2c2" if v == 0 else "#ececec", x0 - 6, y + 3, v)
    return g, haut


def barres_jours(d):
    W, x0, w, y0, h = 680, 34, 636, 178, 150
    maxi = max([sum(v.values()) for v in d["par_jour"].values()] + [1])
    g, haut = _axe(maxi, y0, h, w, x0)
    slot = w / float(len(d["days"]))
    for i, x in enumerate(d["days"]):
        v, y = d["par_jour"][x], y0
        cx = x0 + slot * i + slot / 2
        parts = [(v["ok"], BON), (v["partiel"], ALERTE), (v["echec"], CRITIQUE)]
        for n, c in parts:
            if n:
                hh = h * n / float(haut)
                y -= hh
                g += '<rect x="%.1f" y="%.1f" width="34" height="%.1f" rx="2" fill="%s" stroke="#fff" stroke-width="1.5"/>' % (cx - 17, y, hh, c)
        g += '<text x="%.1f" y="%.1f" class="val" text-anchor="middle">%s</text>' % (cx, y - 5, sum(v.values()) or "")
        g += '<text x="%.1f" y="194" class="axe" text-anchor="middle">%s</text>' % (cx, court(x))
    return '<svg viewBox="0 0 %d 200">%s</svg>' % (W, g)


def courbe_fiabilite(d):
    x0, w, y0, h = 34, 636, 132, 110
    g = ""
    for v in (0, 25, 50, 75, 100):
        y = y0 - h * v / 100.0
        g += '<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/><text x="28" y="%.1f" class="axe" text-anchor="end">%d %%</text>' % (
            x0, x0 + w, y, y, "#c2c2c2" if not v else "#ececec", y + 3, v)
    slot, pts = w / float(len(d["days"])), []
    for i, x in enumerate(d["days"]):
        v = d["par_jour"][x]
        cx, n = x0 + slot * i + slot / 2, sum(v.values())
        g += '<text x="%.1f" y="148" class="axe" text-anchor="middle">%s</text>' % (cx, court(x))
        if n:
            pts.append((cx, y0 - h * v["ok"] / float(n), round(100 * v["ok"] / n)))
    if pts:
        g += '<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (BLEU, " ".join("%.1f,%.1f" % p[:2] for p in pts))
        for cx, y, p in pts:
            g += '<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#fff" stroke-width="2"/><text x="%.1f" y="%.1f" class="val" text-anchor="middle">%d %%</text>' % (cx, y, BLEU, cx, y - 9, p)
    return '<svg viewBox="0 0 680 154">%s</svg>' % g


def courbe_tickets(d):
    x0, w, y0, h = 34, 600, 142, 118
    maxi = max([max(p) for p in d["courbe"]] + [1])
    g, haut = _axe(maxi, y0, h, w, x0)
    slot = w / float(len(d["days"]))
    for i, x in enumerate(d["days"]):
        g += '<text x="%.1f" y="158" class="axe" text-anchor="middle">%s</text>' % (x0 + slot * i + slot / 2, court(x))
    fins = []
    for idx, c, nom in ((0, BLEU, "à traiter"), (1, AQUA, "réglés ou classés")):
        pts = [(x0 + slot * i + slot / 2, y0 - h * p[idx] / float(haut)) for i, p in enumerate(d["courbe"])]
        g += '<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (c, " ".join("%.1f,%.1f" % p for p in pts))
        g += "".join('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#fff" stroke-width="2"/>' % (p + (c,)) for p in pts)
        fins.append([pts[-1][1], d["courbe"][-1][idx], nom, pts[-1][0], c])
    fins.sort()
    if len(fins) == 2 and fins[1][0] - fins[0][0] < 14:
        fins[1][0] = fins[0][0] + 14
    for y, n, nom, x, c in fins:
        g += '<text x="%.1f" y="%.1f" class="val">%d</text>' % (x + 9, y + 4, n)
    return '<svg viewBox="0 0 680 164">%s</svg>' % g


def barres_h(lignes, couleur, unite=""):
    maxi = max([n for _, n in lignes] + [1])
    return '<table class="bh">%s</table>' % "".join(
        '<tr><td class="l">%s</td><td><div class="b" style="width:%.1f%%;background:%s"></div></td><td class="n">%s%s</td></tr>'
        % (l, max(2, 100.0 * n / maxi), couleur, nombre(n), unite) for l, n in lignes)


def mini(d, cle, couleur, titre, fmt):
    maxi = max([d["activite"][x][cle] for x in d["days"]] + [1])
    g = ""
    for i, x in enumerate(d["days"]):
        v = d["activite"][x][cle]
        hh = 62 * v / float(maxi)
        cx = 23 + 45 * i
        g += '<rect x="%d" y="%.1f" width="22" height="%.1f" rx="3" fill="%s"/>' % (cx - 11, 80 - hh, max(hh, 0.5), couleur)
        g += '<text x="%d" y="%.1f" class="val" text-anchor="middle">%s</text>' % (cx, 75 - hh, fmt(v) if v else "")
        g += '<text x="%d" y="94" class="axe" text-anchor="middle">%s</text>' % (cx, x[8:] + "/" + x[5:7])
    return '<div><h4>%s</h4><svg viewBox="0 0 315 98">%s</svg></div>' % (titre, g)


# ---------- mise en page ----------

CSS = """
@page{size:A4;margin:0} *{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#191919;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:296.5mm;padding:13mm 13mm 12mm;position:relative;overflow:hidden;page-break-after:always}
.page:last-child{page-break-after:auto}
.top{background:#14192a;color:#fff;border-radius:14px;padding:22px 26px;display:flex;justify-content:space-between;align-items:center}
.top small{color:#e6c34a;letter-spacing:.1em;text-transform:uppercase;font-size:10px;font-weight:700}
.top h1{font-size:27px;margin:5px 0 3px} .top p{color:#b9c3d8;font-size:12px}
.score{text-align:center} .score b{display:block;font-size:44px;line-height:1} .score span{font-size:10px;color:#b9c3d8}
h2{font-size:17px;margin:20px 0 4px;display:flex;gap:8px;align-items:center} h3{font-size:13px;margin:14px 0 2px} h4{font-size:11px;color:#666;font-weight:600;margin-bottom:3px}
.sous{font-size:11.5px;color:#666;margin-bottom:8px;line-height:1.45}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:12px}
.kpi{border:1px solid #e7e7e7;border-radius:11px;padding:11px 12px} .kpi i{font-style:normal;font-size:17px} .kpi b{display:block;font-size:24px;margin-top:3px} .kpi span{font-size:10.5px;color:#666;line-height:1.3;display:block}
.bref{background:#f5f8fd;border-radius:12px;padding:14px 16px;margin-top:6px}
.bref p{font-size:12.5px;line-height:1.55;display:flex;gap:10px;margin:5px 0}
svg{width:100%;display:block} .axe{font-size:9.5px;fill:#666} .val{font-size:10px;fill:#191919;font-weight:600}
.leg{display:flex;gap:16px;font-size:11px;color:#444;margin:2px 0 6px} .leg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
table.t{width:100%;border-collapse:collapse;font-size:10px;font-variant-numeric:tabular-nums;margin-top:4px} .t td,.t th{border-bottom:1px solid #eee;padding:2.5px 6px;text-align:right} .t td:first-child,.t th:first-child{text-align:left;color:#666} .t th{color:#666;font-weight:600}
table.bh{width:100%;border-collapse:collapse;font-size:11px} .bh td{padding:3px 0} .bh .l{width:43%;padding-right:8px;white-space:nowrap;overflow:hidden} .bh .n{width:44px;text-align:right;font-weight:600} .bh .b{height:11px;border-radius:0 4px 4px 0}
.fam{border:1px solid #e7e7e7;border-left-width:5px;border-radius:10px;padding:8px 12px;margin-bottom:7px;display:grid;grid-template-columns:30px 1fr 128px;gap:10px;align-items:start}
.fam .i{font-size:20px} .fam b{font-size:12px} .fam p{font-size:10.5px;color:#444;line-height:1.4;margin-top:2px} .fam .pr{color:#191919}
.badge{font-size:10px;font-weight:700;border:1.5px solid;border-radius:20px;padding:4px 8px;text-align:center;line-height:1.25} .fam small{display:block;text-align:center;font-size:9.5px;color:#666;margin-top:4px}
.deux{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.puces{display:flex;flex-wrap:wrap;gap:5px} .puce{border:1px solid #d9ecd9;background:#f3fbf3;border-radius:20px;padding:3px 9px;font-size:10px}
.puce.r{border-color:#e7e7e7;background:#fafafa;color:#666}
.barre{display:flex;height:22px;border-radius:6px;overflow:hidden;gap:2px;margin:6px 0} .barre div{color:#fff;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center}
.todo{border:1px solid #f3caca;background:#fdf3f3;border-radius:11px;padding:10px 14px;margin-bottom:7px;font-size:11.5px;line-height:1.5}
.next{display:flex;gap:11px;border:1px solid #e7e7e7;border-radius:11px;padding:9px 13px;margin-bottom:7px;font-size:11.5px;line-height:1.45} .next i{font-style:normal;font-size:19px}
.note{font-size:10px;color:#666;line-height:1.5;border-top:1px solid #e7e7e7;padding-top:8px;margin-top:12px}
.pied{position:absolute;bottom:6mm;left:13mm;right:13mm;display:flex;justify-content:space-between;font-size:9px;color:#999}
"""


def phrases(d, avant):
    out = []
    n, t = d["total"], d["tot"]
    if n:
        out.append(("📅", "Les tâches programmées se sont lancées <b>%d fois</b>. <b>%d</b> ont abouti sans réserve, <b>%d</b> avec une réserve signalée et <b>%d</b> ont échoué."
                    % (n, t["ok"], t["partiel"], t["echec"])))
    rec = d["days"][-2:]
    a = sum(sum(d["par_jour"][x].values()) for x in rec)
    b = sum(sum(d["par_jour"][x].values()) for x in d["days"][:-2])
    if a and b:
        ra = 100.0 * sum(d["par_jour"][x]["ok"] for x in rec) / a
        rb = 100.0 * sum(d["par_jour"][x]["ok"] for x in d["days"][:-2]) / b
        out.append(("📈" if ra >= rb else "📉", "Sur les deux derniers jours, la fiabilité est de <b>%d %%</b>, contre %d %% le reste de la semaine : la situation %s."
                    % (round(ra), round(rb), "s'améliore" if ra > rb + 5 else "se dégrade" if ra < rb - 5 else "reste stable")))
    out.append(("🛠️", "<b>%d problèmes</b> suivis (%d nouveaux, %d hérités d'avant) : <b>%d</b> réglés ou classés, <b>%d</b> encore ouverts, dont <b>%d</b> en attente de toi."
                % (d["nouveaux"] + d["herites"], d["nouveaux"], d["herites"], d["clos"], d["encore"], d["bloques"])))
    if d["familles"]:
        k, f = max(d["familles"].items(), key=lambda x: x[1]["occ"])
        out.append(("🎯", "Première cause de pannes : <b>%s</b> (%d incidents sur %d)." % (FAMILLES[k][1], f["occ"], sum(x["occ"] for x in d["familles"].values()))))
    if avant and avant.get("fiabilite") is not None and d["fiabilite"] is not None:
        out.append(("🔁", "Par rapport au rapport précédent : fiabilité de %d %% → <b>%d %%</b>, problèmes signalés %d → <b>%d</b>."
                    % (avant["fiabilite"], d["fiabilite"], avant["nouveaux"], d["nouveaux"])))
    return out


def prochaines(d):
    out = []
    f = d["familles"]
    if "google" in f and f["google"]["bloque"]:
        out.append(("✉️", "<b>Régler Gmail pour de bon.</b> Passer l'application Google « en production », puis reconnecter la boîte une fois. Sans la première étape, la coupure reviendra."))
    if "quota" in f:
        out.append(("🔋", "<b>Ne plus dépendre d'un seul compte IA.</b> Prévoir un compte ou un modèle de secours, ou étaler les tâches les plus gourmandes."))
    if "moteur" in f:
        out.append(("⏱️", "<b>Étaler les horaires.</b> Éviter plusieurs tâches lourdes à la même minute pour ménager la machine."))
    if "fausse" in f:
        out.append(("🔔", "<b>Réduire les fausses alertes.</b> Faire écrire aux agents un verdict clair (réussi, partiel, échec) plutôt que de deviner à partir des mots."))
    if d["corriges"]:
        out.append(("🧪", "<b>Confirmer %d correctif(s)</b> à la prochaine exécution réussie." % d["corriges"]))
    out.append(("🧠", "<b>Prévention obligatoire.</b> L'IT note désormais, pour chaque panne réglée, ce qui l'empêchera de revenir. Le rapport suivant le mesurera."))
    return out[:5]


def html(d, avant=None):
    agence = reglages.get().get("nom_agence") or (config.load() or {}).get("agency") or "Agence"
    periode = "du %s au %s" % (time.strftime("%d/%m", time.localtime(d["debut"] / 1000)), time.strftime("%d/%m/%Y", time.localtime(d["fin"] / 1000)))
    nom = lambda a: d["noms"].get(a, (a, ""))[0]
    ico_a = lambda a: icone(d["noms"].get(a, ("", a))[1])
    kpi = lambda i, v, l: '<div class="kpi"><i>%s</i><b>%s</b><span>%s</span></div>' % (i, v, l)
    fia = d["fiabilite"]
    meteo = "—" if fia is None else "☀️" if fia >= 85 else "⛅" if fia >= 65 else "🌧️"
    pages = []

    pages.append(
        '<div class="top"><div><small>%s · Pôle IT</small><h1>Rapport de la semaine</h1><p>%s</p></div>'
        '<div class="score"><b>%s %s</b><span>des tâches programmées<br>abouties sans réserve</span></div></div>' % (e(agence), periode, meteo, "%d %%" % fia if fia is not None else "")
        + '<h2>📌 En bref</h2><div class="bref">%s</div>' % "".join("<p><span>%s</span><span>%s</span></p>" % p for p in phrases(d, avant))
        + '<h2>🔢 La semaine en chiffres</h2><div class="kpis">%s</div>' % "".join((
            kpi("⚙️", d["total"], "lancements de tâches programmées"), kpi("🚨", d["nouveaux"], "nouveaux problèmes"),
            kpi("✅", d["clos"], "réglés ou classés"), kpi("✋", d["bloques"], "en attente de toi"),
            kpi("👥", "%d / %d" % (d["actifs"], d["effectif"]), "agents qui ont travaillé"), kpi("🤝", d["reunions"], "réunions et discussions ouvertes dans le QG"),
            kpi("📁", d["fichiers"], "fichiers produits (vidéos, images, documents)"),
            kpi("⏱️", ("%.0f h" % d["delai"]) if d["delai"] is not None else "—", "délai moyen entre la panne et sa résolution")))
        + '<h2>🛠️ Ce que le pôle IT a fait</h2><div class="kpis">%s</div>' % "".join((
            kpi("📥", d["actions"]["prises"], "problèmes pris en charge"), kpi("🔬", d["actions"]["diagnostics"], "notes de diagnostic"),
            kpi("🧪", d["actions"]["verifications"], "contrôles de vérification"), kpi("🧾", d["actions"]["traces"], "actions tracées par l'équipe IT"),
            kpi("🤖", d["actions"]["auto"], "retours à la normale constatés par la surveillance"), kpi("🔁", d["actions"]["rechutes"], "réapparitions d\'un problème déjà vu"),
            kpi("📧", d["actions"]["mails"], "mails de suivi envoyés"), kpi("🛡️", d["preventions"], "préventions documentées")))
    )

    tab = "<tr><th>Jour</th>%s</tr>" % "".join("<th>%s</th>" % court(x) for x in d["days"])
    for k, l in (("ok", "Abouties"), ("partiel", "Avec réserve"), ("echec", "Échecs")):
        tab += "<tr><td>%s</td>%s</tr>" % (l, "".join("<td>%d</td>" % d["par_jour"][x][k] for x in d["days"]))
    pages.append(
        '<h2>📊 Les tâches programmées, jour par jour</h2><p class="sous">Une barre = tous les lancements de la journée. Plus il y a de vert, mieux l\'agence a tourné.</p>'
        '<div class="leg"><span><i style="background:%s"></i>Aboutie</span><span><i style="background:%s"></i>Avec réserve</span><span><i style="background:%s"></i>Échec</span></div>' % (BON, ALERTE, CRITIQUE)
        + barres_jours(d) + '<table class="t">%s</table>' % tab
        + '<h2>🎯 Fiabilité</h2><p class="sous">Part des lancements abouties sans aucune réserve. Objectif : rester au-dessus de 85 %.</p>' + courbe_fiabilite(d)
        + '<h2>🧯 Problèmes signalés et réglés</h2><p class="sous">Total cumulé, problèmes hérités compris. L\'écart entre les deux courbes = ce qui reste à régler.</p>'
        '<div class="leg"><span><i style="background:%s"></i>À traiter</span><span><i style="background:%s"></i>Réglés ou classés</span></div>' % (BLEU, AQUA) + courbe_tickets(d)
        + '<div class="deux" style="margin-top:12px">%s%s</div>' % (
            mini(d, "min", BLEU, "⏱️ Heures de travail des agents, par jour", lambda v: "%.0f h" % (v / 60) if v >= 60 else "%d min" % v),
            mini(d, "tokens", VIOLET, "🪙 Consommation de l'IA (tokens), par jour", lambda v: "%.0f M" % (v / 1e6) if v >= 1e6 else "%.0f k" % (v / 1e3)))
    )

    fam = sorted(d["familles"].items(), key=lambda x: (-bool(x[1]["bloque"]), -x[1]["occ"]))
    cartes = []
    for k, f in fam:
        ico, titre, simple, _, protection, _rx = FAMILLES[k]
        c, i, l = etat(k, f)
        if f["rechutes"] and l in ("Réglé et protégé", "Cause corrigée"):
            detail = "%d incident(s) · est revenu %d fois avant d'être réglé" % (f["occ"], f["rechutes"])
        else:
            detail = "%d incident(s)" % f["occ"]
        cartes.append('<div class="fam" style="border-left-color:%s"><div class="i">%s</div><div><b>%s</b><p>%s</p><p class="pr">🛡️ <b style="font-size:10.5px">Pour l\'avenir :</b> %s%s</p></div>'
                      '<div><div class="badge" style="border-color:%s">%s %s</div><small>%s</small></div></div>'
                      % (c, ico, titre, simple, protection, (" " + e(f["prevention"][:160])) if f["prevention"] else "", c, i, l, detail))
    causes = barres_h([("%s %s" % (FAMILLES[k][0], FAMILLES[k][1]), f["occ"]) for k, f in sorted(d["familles"].items(), key=lambda x: -x[1]["occ"])], BLEU)
    intro = '<h2>🧩 D\'où viennent les pannes ?</h2><p class="sous">Nombre d\'incidents par famille de causes, répétitions comprises (problèmes actifs cette semaine).</p>' + causes
    # première page des causes : le graphique puis les cartes qui tiennent
    place = 5
    pages.append(intro + '<h2>🔍 Chaque famille expliquée simplement</h2>' + "".join(cartes[:place]))
    reste = cartes[place:]
    for i in range(0, len(reste), 9):
        pages.append('<h2>🔍 Chaque famille expliquée simplement (suite)</h2>' + "".join(reste[i:i + 9]))

    tou = sorted(d["touches"].items(), key=lambda x: -(x[1]["echecs"] + x[1]["problemes"]))[:12]
    pages.append(
        '<h2>⚠️ Les agents qui ont eu des problèmes <span style="font-size:11px;color:#666;font-weight:400">(%d)</span></h2>' % len(d["touches"])
        + '<div class="deux"><div><h4>Lancements ratés ou avec réserve</h4>%s</div><div><h4>Problèmes suivis par l\'IT</h4>%s</div></div>' % (
            barres_h([("%s %s" % (ico_a(a), e(nom(a))), v["echecs"]) for a, v in tou if v["echecs"]] or [("Aucun", 0)], CRITIQUE),
            barres_h([("%s %s" % (ico_a(a), e(nom(a))), v["problemes"]) for a, v in sorted(tou, key=lambda x: -x[1]["problemes"]) if v["problemes"]] or [("Aucun", 0)], BLEU))
        + '<h2>🌟 Les agents qui ont travaillé sans aucun problème <span style="font-size:11px;color:#666;font-weight:400">(%d)</span></h2>' % len(d["sains"])
        + '<div class="puces">%s</div>' % ("".join('<span class="puce">%s %s</span>' % (ico_a(a), e(nom(a))) for a in d["sains"]) or "Aucun.")
        + '<h2>💤 Les agents non sollicités <span style="font-size:11px;color:#666;font-weight:400">(%d)</span></h2>' % len(d["repos"])
        + '<div class="puces">%s</div>' % ("".join('<span class="puce r">%s %s</span>' % (ico_a(a), e(nom(a))) for a in d["repos"]) or "Aucun.")
    )

    iss = d["issue"]
    s = max(1, sum(iss.values()))
    parts = [(iss["action"], BLEU, "Réglés par une action"), (iss["seul"], AQUA, "Revenus à la normale sans correctif"), (iss["classe"], "#7d8491", "Classés (anciens ou périmés)")]
    attente = "".join('<div class="todo">%s <b>%s</b><br>%s</div>' % (FAMILLES[k][0], FAMILLES[k][1], e(SIMPLE.get(k) or x[:420])) for k, x in d["attente"]) or '<div class="next"><i>🎉</i><div>Rien ne dépend de toi cette semaine.</div></div>'
    prot = {"Réglé et protégé": 0, "Cause corrigée": 0, "Corrigé, à confirmer": 0, "Réglé, mais peut revenir": 0, "En cours de traitement": 0, "Attend ton action": 0}
    for k, f in d["familles"].items():
        prot[etat(k, f)[2]] += 1
    pages.append(
        '<h2>🧭 Comment les problèmes se sont terminés</h2><div class="barre">%s</div><div class="leg">%s</div>' % (
            "".join('<div style="width:%.1f%%;background:%s">%d</div>' % (100.0 * n / s, c, n) for n, c, _ in parts if n),
            "".join('<span><i style="background:%s"></i>%s : %d</span>' % (c, l, n) for n, c, l in parts))
        + '<h2>🔮 Et pour l\'avenir ?</h2><p class="sous">Sur les %d familles de pannes de la semaine :</p>' % len(d["familles"])
        + '<div class="kpis">%s</div>' % "".join(kpi(i, prot[l], l.lower()) for i, l in (("🛡️", "Réglé et protégé"), ("✅", "Cause corrigée"), ("👁️", "Réglé, mais peut revenir"), ("✋", "Attend ton action")))
        + ('<p class="sous" style="margin-top:6px">Et %d à confirmer, %d en cours.</p>' % (prot["Corrigé, à confirmer"], prot["En cours de traitement"]) if prot["Corrigé, à confirmer"] or prot["En cours de traitement"] else "")
        + '<h2>✋ Ce qui dépend de toi</h2>' + attente
        + '<h2>🚀 Les priorités de la semaine prochaine</h2>' + "".join('<div class="next"><i>%s</i><div>%s</div></div>' % p for p in prochaines(d))
        + '<div class="note"><b>Comment lire ce rapport.</b> « Avec réserve » veut dire que la tâche s\'est terminée mais que son compte rendu signale un blocage ; la détection repose sur des mots et peut se tromper. '
        '« Protégé » veut dire qu\'un mécanisme automatique existe, pas que la panne est impossible. Les problèmes classés n\'ont pas forcément été réparés. '
        'Un agent compte comme ayant travaillé dès qu\'il a répondu au moins une fois, essais compris. Le détail de chaque ticket reste dans l\'onglet IT · Bugs du QG.</div>'
    )

    body = "".join('<div class="page">%s<div class="pied"><span>%s · Rapport IT %s</span><span>%d / %d</span></div></div>' % (p, e(agence), periode, i + 1, len(pages))
                   for i, p in enumerate(pages))
    return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Rapport IT %s</title><style>%s</style></head><body>%s</body></html>' % (periode, CSS, body)


# ---------- fabrication et envoi ----------

def dossier():
    try:
        with open(os.path.join(I.HOME, "openclaw.json")) as f:
            a = json.load(f)["agents"]
        ws = (a.get("entries") or {x["id"]: x for x in a.get("list", [])})[I.IT]["workspace"]
        return os.path.join(os.path.expanduser(ws), "livrables", "documents")
    except (OSError, ValueError, KeyError):
        return SNAP


def chrome():
    for c in CHROME:
        p = c if os.path.isabs(c) else shutil.which(c)
        if p and os.path.exists(p):
            return p
    raise RuntimeError("Google Chrome est nécessaire pour fabriquer le PDF.")


def pdf(source, cible):
    tmp = tempfile.mkdtemp(prefix="rapport-it-")
    try:
        page = os.path.join(tmp, "rapport.html")
        with open(page, "w") as f:
            f.write(source)
        out = os.path.join(tmp, "rapport.pdf")
        p = subprocess.Popen([chrome(), "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", "--user-data-dir=" + os.path.join(tmp, "profil"),
                              "--print-to-pdf=" + out, "file://" + page], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        size, fin = -1, time.time() + 90
        while time.time() < fin:          # Chrome ne rend pas toujours la main : on attend un fichier stable
            time.sleep(1)
            now = os.path.getsize(out) if os.path.exists(out) else -1
            if p.poll() is not None or (now > 0 and now == size):
                break
            size = now
        if p.poll() is None:
            p.kill()
            p.wait()
        if not os.path.exists(out) or os.path.getsize(out) < 1000:
            raise RuntimeError("Chrome n'a pas produit le PDF.")
        os.makedirs(os.path.dirname(cible), exist_ok=True)
        shutil.copyfile(out, cible)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def generer(jours=7):
    d = collecte(jours)
    semaine = time.strftime("%G-S%V", time.localtime(d["fin"] / 1000))
    avant = None
    try:
        anciens = sorted(n for n in os.listdir(SNAP) if n.endswith(".json") and n[:-5] < semaine)
        with open(os.path.join(SNAP, anciens[-1])) as f:
            avant = json.load(f)
    except (OSError, ValueError, IndexError):
        pass
    cible = os.path.join(dossier(), "Rapport-IT-%s.pdf" % semaine)
    pdf(html(d, avant), cible)
    os.makedirs(SNAP, exist_ok=True)
    with open(os.path.join(SNAP, semaine + ".json"), "w") as f:
        json.dump({k: d[k] for k in ("fiabilite", "nouveaux", "clos", "encore", "bloques", "total", "preventions")}, f)
    return cible, d, avant


def resume_mail(d, avant):
    lignes = "".join('<p style="margin:7px 0;font-size:14px;line-height:1.5">%s&nbsp; %s</p>' % p for p in phrases(d, avant))
    todo = "".join('<li style="margin:4px 0">%s : %s</li>' % (e(FAMILLES[k][1]), e(SIMPLE.get(k) or x[:300])) for k, x in d["attente"])
    return I._page("Rapport de la semaine", "Le rapport complet, avec courbes et explications, est en pièce jointe (PDF).",
                   lignes + ('<h3 style="font-size:14px;margin:18px 0 6px">✋ Ce qui dépend de toi</h3><ul style="font-size:13px">%s</ul>' % todo if todo else ""))


def envoyer(jours=7, apercu=False):
    cible, d, avant = generer(jours)
    sujet = "[IT] %s · semaine %s" % ("Aperçu du rapport PDF" if apercu else "Rapport hebdomadaire", time.strftime("%V/%Y"))
    I._send(sujet, resume_mail(d, avant), attach=cible)
    return cible


if __name__ == "__main__":
    reglages.apply()
    if "--envoyer" in sys.argv:
        print(envoyer(apercu="--apercu" in sys.argv))
    else:
        print(generer()[0])
