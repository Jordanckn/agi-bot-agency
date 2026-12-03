"""Onglet « Extensions » : connecteurs MCP, comptes, plugins et navigateurs, avec leur état réellement constaté.
Lecture seule ; aucune clé ni aucun jeton n'est renvoyé à la page."""
import glob, json, os, re, shutil, sqlite3, subprocess, tempfile, threading, time, urllib.request
import config, meetings

HOME = config.HOME
_cache = {"at": 0, "items": [], "en_cours": False}
_lock = threading.Lock()


def _env():
    e = dict(os.environ, PATH=os.path.dirname(config.openclaw_bin()) + ":/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", ""))
    try:
        with open(os.path.join(HOME, ".env")) as f:
            for line in f:
                k, _, v = line.strip().partition("=")
                if k.startswith(("GOG_", "HEYGEN_", "ELEVENLABS_")):
                    e[k] = v.strip().strip("\"'")
    except OSError:
        pass
    return e


def _run(cmd, timeout=90):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=_env())


def _json(cmd):
    r = _run(cmd)
    return json.JSONDecoder().raw_decode(r.stdout[r.stdout.index("{"):])[0]


def _cfg():
    with open(os.path.join(HOME, "openclaw.json")) as f:
        return json.load(f)


def _agents(cfg):
    a = cfg["agents"]
    return a.get("entries") or {x["id"]: x for x in a.get("list", [])}


def _label(a):
    return meetings.label(a) if meetings.known(a) else a


def _who(cfg, server):
    ag = _agents(cfg)
    denied = [a for a, v in ag.items() if any(d.startswith(server + "__") for d in (v.get("tools") or {}).get("deny", []))]
    return "Tous les agents" + (" sauf " + ", ".join(_label(a) for a in denied) if denied else " (%d)" % len(ag))


def _last_use(prefix):
    """Dernier appel réussi d'un outil dans les conversations des agents (preuve que le connecteur marche)."""
    best, by = 0, ""
    for p in glob.glob(os.path.join(HOME, "agents", "*", "agent", "openclaw-agent.sqlite")):
        try:
            db = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=1)
            try:
                row = db.execute("select max(created_at) from transcript_events where created_at>? and event_json like ? and event_json like '%\"isError\":false%'",
                                 (int((time.time() - 14 * 86400) * 1000), '%"toolName":"' + prefix + '%')).fetchone()
            finally:
                db.close()
        except sqlite3.Error:
            continue
        if row and row[0] and row[0] > best:
            best, by = row[0], p.split("/agents/")[1].split("/")[0]
    return best, by


def item(groupe, nom, domaine, etat, detail, qui):
    return {"groupe": groupe, "nom": nom, "domaine": domaine, "etat": etat, "detail": detail, "agents": qui}


def check_mcp(cfg):
    out, status = [], {s["name"]: s for s in _json([config.openclaw_bin(), "mcp", "status", "--json"]).get("servers", [])}
    meta = {"heygen": ("HeyGen (MCP)", "heygen.com"), "github": ("GitHub (MCP)", "github.com"), "notion": ("Notion (MCP)", "notion.so"), "supabase": ("Supabase (MCP)", "supabase.com")}
    for name, s in status.items():
        nom, dom = meta.get(name, (name, ""))
        auth = (s.get("authStatus") or {})
        at, by = _last_use(name + "__")
        used = " Dernier appel réussi : %s par %s." % (time.strftime("%d/%m %H:%M", time.localtime(at / 1000)), _label(by)) if at else ""
        if not s.get("enabled"):
            etat, det = "off", "Désactivé."
        elif s.get("auth") == "oauth":
            ok = auth.get("hasTokens") or auth.get("state") == "authorized"
            etat, det = ("ok", "Compte autorisé." + used) if ok else ("warn", "Connexion à faire : openclaw mcp login " + name)
        elif at:
            etat, det = "ok", used.strip()
        else:
            etat, det = ("warn", "Activé, aucun appel réussi sur les 14 derniers jours.") if s.get("ok") else ("ko", "Configuration en erreur.")
        out.append(item("Connecteurs MCP", nom, dom, etat, det, _who(cfg, name) if s.get("enabled") else "Aucun"))
    return out


def check_accounts(cfg):
    out, env = [], _env()
    ag = _agents(cfg)
    users = {}
    for a, v in ag.items():
        m = v.get("model") or cfg["agents"].get("defaults", {}).get("model") or {}
        m = m.get("primary", "") if isinstance(m, dict) else str(m)
        users.setdefault(m.split("/")[0] or "openai", []).append(a)
    for prov, nom, dom in (("openai", "ChatGPT / OpenAI", "openai.com"), ("anthropic", "Claude (Anthropic)", "anthropic.com")):
        l = users.get(prov, [])
        at = 0
        for a in l:
            p = os.path.join(HOME, "agents", a, "agent", "openclaw-agent.sqlite")
            try:
                db = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=1)
                try:
                    row = db.execute("select max(created_at) from transcript_events where created_at>? and message_role='assistant' and event_json not like '%\"stopReason\":\"error\"%'",
                                     (int((time.time() - 2 * 86400) * 1000),)).fetchone()
                finally:
                    db.close()
                at = max(at, row[0] or 0)
            except sqlite3.Error:
                pass
        out.append(item("Modèles d'IA", nom, dom, "ok" if at else ("warn" if l else "off"),
                        ("Dernière réponse : " + time.strftime("%d/%m %H:%M", time.localtime(at / 1000))) if at else "Aucune réponse récente.",
                        "%d agents : %s" % (len(l), ", ".join(_label(a) for a in l[:8]) + ("…" if len(l) > 8 else "")) if l else "Aucun"))
    gog = shutil.which("gog", path=env["PATH"])
    if gog:
        found = sorted(set(re.findall(r"[\w.+-]+@[\w.-]+\.\w+", _run([gog, "auth", "list"], 30).stdout)))
        for mail in found[:6]:
            r = _run([gog, "-a", mail, "--no-input", "gmail", "search", "newer_than:7d", "--max", "1", "--json"], 40)
            out.append(item("Comptes", "Gmail · " + mail, "mail.google.com", "ok" if not r.returncode else "warn",
                            "Lecture vérifiée." if not r.returncode else "Accès Gmail non vérifié.", "Agents qui utilisent gog"))
    k11 = env.get("ELEVENLABS_API_KEY")
    if k11:
        try:
            urllib.request.urlopen(urllib.request.Request("https://api.elevenlabs.io/v1/voices?page_size=1", headers={"xi-api-key": k11}), timeout=30).read()
            out.append(item("Comptes", "ElevenLabs (voix off)", "elevenlabs.io", "ok", "Clé valide.", "Agents vidéo"))
        except Exception:
            out.append(item("Comptes", "ElevenLabs (voix off)", "elevenlabs.io", "warn", "Clé présente, accès non vérifié.", "Agents vidéo"))
    key = env.get("HEYGEN_API_KEY")
    if key:
        try:
            req = urllib.request.Request("https://api.heygen.com/v3/users/me", headers={"x-api-key": key})
            d = json.load(urllib.request.urlopen(req, timeout=30))["data"]
            solde = (d.get("wallet") or {}).get("remaining_balance")
            out.append(item("Comptes", "HeyGen (clé API)", "heygen.com", "ok" if solde else "warn",
                            "Clé valide. Solde API : %s $%s" % (solde, "" if solde else " : aucun rendu possible par ce chemin."), "Agents vidéo"))
        except Exception:
            out.append(item("Comptes", "HeyGen (clé API)", "heygen.com", "ko", "La clé ne répond pas.", "Agents vidéo"))
    try:
        r = _run([config.openclaw_bin(), "channels", "status", "--json"], 60)
        t = r.stdout[r.stdout.index("{"):]
        d = json.JSONDecoder().raw_decode(t)[0]
        tg = (d.get("channels") or {}).get("telegram") or {}
        ok = bool(tg.get("running") or tg.get("connected"))
        out.append(item("Comptes", "Telegram", "telegram.org", "ok" if ok else "warn", "Canal actif." if ok else "Canal non confirmé.", "Messages des agents"))
    except Exception:
        out.append(item("Comptes", "Telegram", "telegram.org", "warn", "État illisible pour le moment.", "Messages des agents"))
    ts = shutil.which("tailscale", path=env["PATH"])
    if ts:
        r = _run([ts, "status"], 20)
        on = not r.returncode and "stopped" not in r.stdout.lower()
        out.append(item("Infrastructure", "Tailscale", "tailscale.com", "ok" if on else "ko", "Connecté." if on else "Coupé : OpenClaw ne pourra pas redémarrer.", "Gateway OpenClaw"))
    try:
        urllib.request.urlopen("http://127.0.0.1:18789/", timeout=10).read(10)
        out.append(item("Infrastructure", "Gateway OpenClaw", "openclaw.ai", "ok", "En ligne.", "Tous les agents"))
    except Exception:
        out.append(item("Infrastructure", "Gateway OpenClaw", "openclaw.ai", "ko", "Arrêté.", "Tous les agents"))
    return out


def check_browsers():
    out = []
    for prof in sorted(glob.glob(os.path.join(HOME, "browser", "*", "user-data"))):
        name = prof.split(os.sep)[-2]
        has = os.path.exists(os.path.join(prof, "Default", "Cookies"))
        out.append(item("Navigateurs", "Profil " + name, "google.com", "ok" if has else "warn", "Profil initialisé." if has else "Jamais ouvert.", "Agents avec navigateur"))
    return out


def check_plugins(cfg):
    out = []
    for p in _json([config.openclaw_bin(), "plugins", "list", "--json"]).get("plugins", []):
        if p.get("origin") == "bundled" and p["id"] not in ("browser", "telegram"):
            continue
        etat = "off" if not p.get("enabled") else ("ok" if p.get("status") == "loaded" and not p.get("error") else "ko")
        det = {"ok": "Plugin chargé (version %s)." % (p.get("version") or "?"), "off": "Désactivé.", "ko": "Erreur de chargement."}[etat]
        out.append(item("Plugins OpenClaw", p.get("name") or p["id"], p["id"] + ".com" if p["id"] in ("canva", "firecrawl", "github", "heygen", "telegram") else "openclaw.ai", etat, det, "Tous les agents" if etat == "ok" else "Aucun"))
    return out


def _refresh():
    try:
        cfg, items = _cfg(), []
        for title, fn in (("Connecteurs MCP", lambda: check_mcp(cfg)), ("Comptes", lambda: check_accounts(cfg)),
                          ("Navigateurs", check_browsers), ("Plugins OpenClaw", lambda: check_plugins(cfg))):
            try:
                items += fn()
            except Exception as e:
                items.append(item(title, title, "", "warn", "Vérification impossible pour le moment (%s)." % type(e).__name__, ""))
            _cache["items"] = items + [x for x in _cache["items"] if x["groupe"] not in {y["groupe"] for y in items}]
        _cache.update(items=items, at=int(time.time() * 1000))
    finally:
        _cache["en_cours"] = False


def get(force=False):
    with _lock:
        if not _cache["en_cours"] and (force or time.time() * 1000 - _cache["at"] > 600000):
            _cache["en_cours"] = True
            threading.Thread(target=_refresh, daemon=True).start()
    return dict(_cache)


def for_agent(aid):
    """Extensions auxquelles un agent a accès (pour sa fiche)."""
    j, cfg = get(), _cfg()
    ag = _agents(cfg)
    if aid not in ag:
        return {"items": [], "en_cours": False}
    m = ag[aid].get("model") or cfg["agents"].get("defaults", {}).get("model") or {}
    provider = (m.get("primary", "") if isinstance(m, dict) else str(m)).split("/")[0] or "openai"
    boss = meetings.boss_of(aid)
    pole = aid if aid in meetings.NAMES else boss
    words = [meetings.NAMES.get(pole or "", "")] if pole else []
    if aid == getattr(meetings, "PERSO", ""):
        words = ["Emploi"]
    deny = (ag[aid].get("tools") or {}).get("deny", [])
    servers = {n for n, v in cfg.get("mcp", {}).get("servers", {}).items() if v.get("enabled", True) and not any(d.startswith(n + "__") for d in deny)}
    out = []
    for x in j["items"]:
        who, g = x.get("agents", ""), x["groupe"]
        if x["etat"] == "off" or g == "Infrastructure":
            continue
        if g == "Connecteurs MCP":
            low = x["nom"].lower()
            ok = any(n in low for n in servers) and not (who.startswith("Tous les agents sauf") and any(w and w in who for w in words))
        elif g == "Modèles d'IA":
            ok = ("anthropic" in x["domaine"]) == (provider == "anthropic") and x["domaine"].split(".")[0] in ("openai", "anthropic")
        else:
            ok = (who.startswith("Tous les agents") or (who == "Agents OpenAI" and provider == "openai")
                  or any(w and w.lower() in who.lower() for w in words))
        if ok:
            out.append({k: x[k] for k in ("nom", "domaine", "etat", "detail", "groupe")})
    return {"items": out, "en_cours": j["en_cours"]}
