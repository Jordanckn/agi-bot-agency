"""Médiathèque : toutes les vidéos, photos, audios et documents produits par les agents, classés par pôle et par type.
Les fichiers ne sont jamais déplacés ; un dossier rangé (liens) est tenu à jour sur le dossier du QG."""
import hashlib, json, mimetypes, os, re, threading, time
import config

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = config.HOME
SHELF = os.path.join(HERE, "livrables")   # dossier rangé, ignoré par git
TYPES = {"Vidéos": (".mp4", ".mov", ".webm", ".m4v"), "Photos": (".png", ".jpg", ".jpeg", ".webp", ".gif"),
         "Audios": (".mp3", ".m4a", ".wav", ".ogg"), "Documents": (".pdf", ".docx", ".pptx", ".xlsx")}
SKIP = {"node_modules", "venv", ".venv", ".git", "__pycache__", "inbound", "browser", "tmp"}
PERSO = os.environ.get("AGIBOT_PRIVATE_AGENT", "")   # agent dont les fichiers restent hors médiathèque
EXTRA = []
_cache = {"at": 0, "items": []}
_lock = threading.Lock()


def _agents():
    with open(os.path.join(HOME, "openclaw.json")) as f:
        a = json.load(f)["agents"]
    e = a.get("entries") or {x["id"]: x for x in a.get("list", [])}
    return {k: (os.path.realpath(os.path.expanduser(v.get("workspace") or "")) if v.get("workspace") else "", v.get("name", k)) for k, v in e.items()}


def _owners():
    """agent -> (pôle, poste)"""
    import meetings
    out = {a: (n, "Manager") for a, n in meetings.NAMES.items()}
    out.update({e: (meetings.NAMES.get(m, m), poste) for e, (poste, m) in meetings.staff().items()})
    return out


def scan(force=False):
    with _lock:
        if not force and time.time() - _cache["at"] < 30:
            return _cache["items"]
        agents, owners = _agents(), _owners()
        spaces = {ws: a for a, (ws, _) in agents.items() if ws and os.path.isdir(ws)}
        seen, items = set(), []
        roots = [(ws, a) for ws, a in spaces.items() if a != PERSO] + EXTRA
        for root, owner in sorted(roots, key=lambda r: -len(r[0])):   # le dossier le plus précis d'abord
            for base, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".") and os.path.join(base, d) not in spaces]
                for n in files:
                    ext = os.path.splitext(n)[1].lower()
                    kind = next((k for k, v in TYPES.items() if ext in v), None)
                    p = os.path.join(base, n)
                    if not kind or p in seen or os.path.islink(p):
                        continue
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    seen.add(p)
                    pole, poste = owners.get(owner, ("Envois OpenClaw" if not owner else agents.get(owner, ("", owner))[1], ""))
                    items.append({"id": hashlib.sha1(p.encode()).hexdigest()[:16], "nom": n, "chemin": p, "type": kind, "agent": owner,
                                  "pole": pole, "poste": poste, "at": int(st.st_mtime * 1000), "taille": st.st_size})
        items.sort(key=lambda x: -x["at"])
        _cache.update(at=time.time(), items=items)
        return items


def shelf():
    """Dossier rangé : Pôle / Type / date - nom (liens vers les originaux)."""
    wanted = {}
    for x in scan(True):
        safe = lambda s: re.sub(r"[/:]+", "-", s).strip() or "Divers"
        name = "%s - %s" % (time.strftime("%Y-%m-%d", time.localtime(x["at"] / 1000)), x["nom"])
        dest = os.path.join(SHELF, safe(x["pole"]), x["type"], name)
        if dest in wanted:
            dest = os.path.join(SHELF, safe(x["pole"]), x["type"], x["id"][:4] + " " + name)
        wanted[dest] = x["chemin"]
    for base, _, files in os.walk(SHELF):
        for n in files:
            p = os.path.join(base, n)
            if os.path.islink(p) and wanted.get(p) != os.readlink(p):
                os.remove(p)   # seuls nos liens sont retirés, jamais un vrai fichier
    for dest, src in wanted.items():
        if not os.path.lexists(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            os.symlink(src, dest)
    return len(wanted)


def run():
    while True:
        try:
            shelf()
        except Exception:
            pass
        time.sleep(300)


def serve(h, ident):
    """Envoie un fichier de la médiathèque (et lui seul), avec lecture partielle pour les vidéos."""
    x = next((i for i in scan() if i["id"] == ident), None)
    if not x or not os.path.isfile(x["chemin"]):
        return h.send_error(404)
    size = os.path.getsize(x["chemin"])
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
    h.send_response(code)
    h.send_header("Content-Type", mimetypes.guess_type(x["chemin"])[0] or "application/octet-stream")
    h.send_header("Content-Length", str(end - start + 1))
    h.send_header("Accept-Ranges", "bytes")
    h.send_header("X-Content-Type-Options", "nosniff")
    if not x["chemin"].lower().endswith(".pdf"):
        h.send_header("Content-Security-Policy", "sandbox")
    if code == 206:
        h.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
    h.end_headers()
    try:
        with open(x["chemin"], "rb") as f:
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
