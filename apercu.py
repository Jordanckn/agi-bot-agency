"""Aperçu des fichiers cités dans les conversations : résolution sûre des chemins, conversion Word/Excel en HTML, vignettes.
Lecture seule. Rien n'est servi hors des dossiers de l'agence, ni les fichiers de secrets."""
import base64, hashlib, html, io, json, mimetypes, os, re, subprocess, tempfile, threading, time

import config
import meetings as M

HOME = os.path.expanduser("~")
WS = os.path.join(config.HOME, "workspace")


def racines():
    """Dossiers des agents et médias OpenClaw ; AGIBOT_PREVIEW_ROOTS (séparés par « : ») en ajoute."""
    out = [WS, os.path.join(config.HOME, "media")]
    try:
        out += [os.path.expanduser(w) for w in (M.workspace(a) for a in config.agents()) if w]
    except (RuntimeError, OSError, ValueError):
        pass
    out += [os.path.expanduser(x) for x in os.environ.get("AGIBOT_PREVIEW_ROOTS", "").split(":") if x]
    # jamais la racine du disque, le dossier personnel ni l'état d'OpenClaw en entier
    interdits = {os.path.realpath(x) for x in ("/", HOME, config.HOME)}
    return [r for r in dict.fromkeys(os.path.realpath(x) for x in out) if r not in interdits]
SAUF = {"node_modules", ".git", "venv", ".venv", "__pycache__", "browser", "tmp", "inbound", "agents", "credentials", "state", "memory", "sessions"}
EXT = {"pdf": "pdf", "docx": "word", "doc": "word", "rtf": "word", "odt": "word", "pages": "word", "xlsx": "excel", "xlsm": "excel", "xls": "excel", "numbers": "excel",
       "csv": "csv", "pptx": "slides", "ppt": "slides", "key": "slides", "md": "texte", "txt": "texte", "json": "texte", "log": "texte",
       "png": "image", "jpg": "image", "jpeg": "image", "webp": "image", "gif": "image", "svg": "image", "mp4": "video", "mov": "video", "webm": "video", "m4v": "video",
       "mp3": "audio", "wav": "audio", "m4a": "audio", "html": "web", "htm": "web"}
SECRET = re.compile(r"(^|/)(\.env(\..*)?|id_rsa.*|id_ed25519.*|.*\.pem|.*\.p12|.*\.key|.*\.sqlite.*|.*\.db|credentials(\.json)?|client_credentials.*|auth-profiles.*|.*token.*\.json|.*secret.*)$", re.I)
MAXI = 200 * 1024 * 1024
lock = threading.Lock()
index = {"at": 0, "par_nom": {}}
cache_dir = os.path.join(tempfile.gettempdir(), "qg-apercu")


def type_de(chemin):
    return EXT.get(os.path.splitext(chemin)[1].lower().lstrip("."))


def autorise(chemin):
    """Chemin réel, dans les dossiers de l'agence, de type connu, hors secrets."""
    try:
        r = os.path.realpath(chemin)
    except (OSError, ValueError):
        return None
    if not os.path.isfile(r) or not type_de(r) or SECRET.search(r) or os.path.getsize(r) > MAXI:
        return None
    bases = racines()
    if not any(r.startswith(x + os.sep) for x in bases):
        return None
    base = next(x for x in bases if r.startswith(x + os.sep))
    if any(part.startswith(".") for part in r[len(base):].split(os.sep) if part):
        return None
    return r


def indexer():
    """Index des noms de fichiers de l'espace de travail (rafraîchi toutes les 90 s)."""
    with lock:
        if time.time() - index["at"] < 90:
            return index["par_nom"]
        par = {}
        n = 0
        for racine in racines():
            for d, dirs, files in os.walk(racine):
                dirs[:] = [x for x in dirs if x not in SAUF and not x.startswith(".")]
                for f in files:
                    if type_de(f) and not SECRET.search(f):
                        par.setdefault(f.lower(), []).append(os.path.join(d, f))
                        n += 1
                if n > 60000:
                    break
        index.update(at=time.time(), par_nom=par)
        return par


def dossier_agent(who):
    if not who:
        return None
    d = os.path.expanduser(M.workspace(str(who)) or "")
    return d if os.path.isdir(d) else None


def resoudre(ref, who=None):
    ref = ref.strip().strip("`'\"()[]<>,;:")
    if not ref:
        return None
    if ref.startswith("~/"):
        ref = os.path.join(HOME, ref[2:])
    cands = []
    if os.path.isabs(ref):
        cands.append(ref)
    else:
        bases = [dossier_agent(who)] + racines()
        for b in bases:
            if b:
                cands.append(os.path.join(b, ref))
    for c in cands:
        r = autorise(c)
        if r:
            return r
    # dernier recours : le nom de fichier, s'il désigne un seul fichier (ou le plus récent) ; jamais pour un chemin absolu
    if not os.path.isabs(ref):
        trouves = [p for p in indexer().get(os.path.basename(ref).lower(), []) if p.endswith(ref) or os.sep not in ref]
        if trouves:
            trouves = [t for t in trouves if autorise(t)]
            if trouves:
                return autorise(max(trouves, key=lambda p: os.path.getmtime(p)))
    return None


def fiche(chemin):
    st = os.stat(chemin)
    return {"path": chemin, "nom": os.path.basename(chemin), "ext": os.path.splitext(chemin)[1].lower().lstrip("."), "kind": type_de(chemin), "taille": st.st_size, "modif": int(st.st_mtime * 1000)}


def verifier(refs):
    out, vus = [], set()
    for x in refs[:40]:
        r = resoudre(str(x.get("ref", ""))[:300], x.get("who"))
        if r:
            f = fiche(r)
            f["ref"] = x.get("ref")
            out.append(f)
            vus.add(r)
    return out


# ---------- rendu ----------

STYLE = ("body{font:14px/1.6 -apple-system,Helvetica,Arial,sans-serif;color:#222;background:#fff;margin:0;padding:22px 26px;max-width:900px}"
         "table{border-collapse:collapse;margin:10px 0;font-size:13px}td,th{border:1px solid #cfd4dc;padding:4px 9px;vertical-align:top}th{background:#eef1f6;text-align:left;position:sticky;top:0}"
         "img{max-width:100%}h1,h2,h3{line-height:1.25}.note{color:#667;font-size:12px;margin:6px 0}h2.f{background:#eef1f6;padding:6px 10px;border-radius:6px;font-size:14px;margin-top:22px}")


LARGE = "body{max-width:none;padding:14px 16px}table{width:max-content}td,th{max-width:300px;font-size:12.5px;line-height:1.4}"


def page(corps, large=False):
    return ("<!doctype html><meta charset=utf-8><style>%s%s</style>%s" % (STYLE, LARGE if large else "", corps)).encode()


def rendu_word(chemin):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["/usr/bin/textutil", "-convert", "html", "-output", os.path.join(d, "o.html"), chemin], capture_output=True, text=True, timeout=60)
        sortie = os.path.join(d, "o.html")
        if r.returncode or not os.path.exists(sortie):
            raise ValueError("Conversion impossible (%s)." % (r.stderr or "format non lu")[:120])
        with open(sortie, encoding="utf-8", errors="replace") as f:
            h = f.read()
        def inline(m):
            p = os.path.join(d, m.group(1))
            if os.path.isfile(p):
                mt = mimetypes.guess_type(p)[0] or "image/png"
                with open(p, "rb") as f:
                    return 'src="data:%s;base64,%s"' % (mt, base64.b64encode(f.read()).decode())
            return m.group(0)
        h = re.sub(r'src="([^"]+)"', inline, h)
        h = re.sub(r"(?is)<style.*?</style>", "", h)
        corps = re.search(r"(?is)<body[^>]*>(.*)</body>", h)
        return page(corps.group(1) if corps else h)


def rendu_excel(chemin):
    import openpyxl
    wb = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    out = ["<p class=note>%d feuille(s). Valeurs calculées telles qu'enregistrées ; aperçu limité à 200 lignes et 30 colonnes par feuille.</p>" % len(wb.sheetnames)]
    for nom in wb.sheetnames[:12]:
        ws = wb[nom]
        out.append("<h2 class=f>%s</h2><table>" % html.escape(nom))
        n = 0
        for row in ws.iter_rows(values_only=True):
            if n >= 200:
                out.append("</table><p class=note>… lignes suivantes non affichées.</p><table>")
                break
            cells = list(row[:30])
            if not any(c not in (None, "") for c in cells):
                continue
            tag = "th" if n == 0 else "td"
            out.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, html.escape("" if c is None else (("%g" % c) if isinstance(c, float) else str(c))), tag) for c in cells))
            n += 1
        out.append("</table>")
    wb.close()
    return page("".join(out), True)


def rendu_csv(chemin):
    import csv
    with open(chemin, newline="", encoding="utf-8", errors="replace") as f:
        echant = f.read(4096); f.seek(0)
        try:
            dia = csv.Sniffer().sniff(echant, delimiters=",;\t|")
        except csv.Error:
            dia = csv.excel
        lignes = []
        for i, row in enumerate(csv.reader(f, dia)):
            if i >= 500:
                lignes.append("</table><p class=note>… lignes suivantes non affichées.</p>")
                break
            t = "th" if i == 0 else "td"
            lignes.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (t, html.escape(c[:300]), t) for c in row[:40]))
    return page("<table>%s</table>" % "".join(lignes), True)


def vignette(chemin):
    """Première page / aperçu Quick Look en PNG (diaporamas, anciens formats). Mis en cache selon la date du fichier."""
    os.makedirs(cache_dir, exist_ok=True)
    cle = hashlib.sha1(("%s|%s" % (chemin, os.path.getmtime(chemin))).encode()).hexdigest()
    png = os.path.join(cache_dir, cle + ".png")
    if not os.path.exists(png):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["/usr/bin/qlmanage", "-t", "-s", "1600", "-o", d, chemin], capture_output=True, timeout=60)
            sortie = os.path.join(d, os.path.basename(chemin) + ".png")
            if not os.path.exists(sortie):
                raise ValueError("Pas d'aperçu disponible pour ce format.")
            os.replace(sortie, png)
    with open(png, "rb") as f:
        return f.read()


def envoyer(h, bloc, mime, csp=None):
    h.send_response(200)
    h.send_header("Content-Type", mime)
    h.send_header("Content-Length", str(len(bloc)))
    h.send_header("X-Content-Type-Options", "nosniff")
    h.send_header("Content-Security-Policy", csp or "default-src 'none'; style-src 'unsafe-inline'; img-src data: 'self'")
    h.end_headers()
    h.wfile.write(bloc)


def serve(h, chemin_param, mode):
    """mode : fichier (brut, lecture partielle), html (converti), vignette (png)."""
    r = autorise(chemin_param)
    if not r:
        return h.send_error(404)
    try:
        if mode == "html":
            k = type_de(r)
            ext = os.path.splitext(r)[1].lower()
            if k == "word":
                return envoyer(h, rendu_word(r), "text/html; charset=utf-8")
            if k == "excel" and ext in (".xlsx", ".xlsm"):
                return envoyer(h, rendu_excel(r), "text/html; charset=utf-8")
            if k == "csv":
                return envoyer(h, rendu_csv(r), "text/html; charset=utf-8")
            return h.send_error(415)
        if mode == "vignette":
            return envoyer(h, vignette(r), "image/png", "default-src 'none'")
    except Exception as e:
        return envoyer(h, page("<p class=note>Aperçu impossible : %s</p>" % html.escape(str(e)[:200])), "text/html; charset=utf-8")
    size = os.path.getsize(r)
    start, end, code = 0, size - 1, 200
    got = re.fullmatch(r"bytes=(\d*)-(\d*)", h.headers.get("Range") or "")
    if got and (got.group(1) or got.group(2)):
        if got.group(1):
            start, end = int(got.group(1)), min(int(got.group(2) or end), end)
        else:
            start = max(0, size - int(got.group(2)))
        if start > end:
            return h.send_error(416)
        code = 206
    mime = mimetypes.guess_type(r)[0] or "application/octet-stream"
    if mime.startswith("text/") or mime in ("application/json",):
        mime += "; charset=utf-8"
    h.send_response(code)
    h.send_header("Content-Type", mime)
    h.send_header("Content-Length", str(end - start + 1))
    h.send_header("Accept-Ranges", "bytes")
    h.send_header("X-Content-Type-Options", "nosniff")
    if type_de(r) != "pdf":   # pages et SVG produits par un agent : aucun script avec les droits du QG
        h.send_header("Content-Security-Policy", "sandbox")
    if code == 206:
        h.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
    if "dl=1" in (h.path or ""):
        h.send_header("Content-Disposition", 'attachment; filename="%s"' % os.path.basename(r).replace('"', ""))
    h.end_headers()
    try:
        with open(r, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                h.wfile.write(chunk)
                left -= len(chunk)
    except (BrokenPipeError, ConnectionResetError):
        pass
