"""Statistiques de travail des agents, lues dans les bases OpenClaw (lecture seule) :
temps actif (horodatage des événements, pauses de plus de 5 min exclues), tokens (champ usage de chaque réponse),
modèles, outils appelés, et demandes d'extensions repérées dans leurs réponses. Recalcul toutes les 15 minutes."""
import json, os, re, sqlite3, threading, time
import config

HOME = config.HOME
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "meetings", "statistiques.json")
DAYS, GAP = 30, 300_000
ASK = re.compile(r"[^.\n]*\b(plugin|extension|connecteur|skill|serveur MCP|MCP|installer|install|autorisation d'accès|accès à l'API|clé d'API|cl[ée] API|"
                 r"il me faudrait|il faudrait (?:un|une|l')|besoin d(?:'un|'une|e l')\s*(?:accès|outil|connecteur|plugin|extension|application))\b[^.\n]*", re.I)
NOISE = re.compile(r"crm_|aucun(e)? (plugin|extension)", re.I)
lock = threading.Lock()


def _ro(path, sql, args=()):
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=3)
    try:
        return db.execute(sql, args).fetchall()
    finally:
        db.close()


def _day(ms):
    return time.strftime("%Y-%m-%d", time.localtime(ms / 1000))


def tool_family(name):
    n = name or "?"
    if "__" in n:
        return "MCP " + n.split("__")[0]
    if "." in n and not n.startswith("codex_apps."):
        return "MCP " + n.split(".")[0]
    if n.startswith("codex_apps."):
        return "Application " + n.split(".")[1].capitalize()
    for k, v in (("heartbeat", "Veille automatique"), ("dispatch_action", "Actions d'interface"), ("view_image", "Lecture d'images"),
                 ("screen", "Contrôle de l'ordinateur"), ("subagents", "Délégation (sessions)"), ("tool_search", "Recherche d'outils"),
                 ("tool_describe", "Recherche d'outils"), ("secrets", "Coffre de secrets"), ("nodes", "Appareils reliés"), ("pdf", "PDF"),
                 ("openclaw", "Commandes OpenClaw"), ("ls", "Fichiers")):
        if n.lower().startswith(k):
            return v
    for k, v in (("skill", "Skills"), ("automations", "Automatisations"), ("computer", "Contrôle de l'ordinateur"),
                 ("agents_wait", "Attente de l'équipe"), ("wait", "Attente de l'équipe"), ("progress_card", "Suivi de progression"),
                 ("session_status", "Suivi de progression"), ("process", "Processus système"), ("sessions_", "Délégation (sessions)"), ("browser", "Navigateur"), ("exec", "Terminal"), ("bash", "Terminal"),
                 ("read", "Fichiers"), ("write", "Fichiers"), ("edit", "Fichiers"), ("apply_patch", "Fichiers"), ("web_", "Recherche web"),
                 ("firecrawl", "Firecrawl"), ("meta", "Meta (Instagram/Facebook)"), ("canva", "Canva"), ("heygen", "HeyGen"),
                 ("comfy", "ComfyUI"), ("memory", "Mémoire"), ("cron", "Automatisations"), ("message", "Messagerie")):
        if n.lower().startswith(k) or k in n.lower():
            return v
    return n


def compute():
    cfg = json.load(open(HOME + "/openclaw.json"))
    entries = cfg["agents"].get("entries") or {x["id"]: x for x in cfg["agents"].get("list", [])}
    conf = config.load() or {"poles": [], "ceo": ""}
    boss = {it[2]: p["id"] for p in conf["poles"] for it in p.get("team", []) if len(it) > 2}
    title = {it[2]: it[0] for p in conf["poles"] for it in p.get("team", []) if len(it) > 2}
    title.update({p["id"]: p["short"] for p in conf["poles"]})
    since = (time.time() - DAYS * 86400) * 1000
    out = {"generated": int(time.time() * 1000), "days": [_day((time.time() - i * 86400) * 1000) for i in range(DAYS - 1, -1, -1)],
           "agents": {}, "plugins": sorted(k for k, v in (cfg.get("plugins") or {}).get("entries", {}).items() if v.get("enabled", True)),
           "mcp": sorted(k for k, v in (cfg.get("mcp") or {}).get("servers", {}).items() if v.get("enabled", True)), "compressed": 0, "toolFamily": {}}
    for aid, e in entries.items():
        p = "%s/agents/%s/agent/openclaw-agent.sqlite" % (HOME, aid)
        if aid not in boss and aid not in title:
            continue   # agent hors de l'agence configurée
        kind = "employé" if aid in boss else "CEO" if aid == conf["ceo"] else "manager"
        a = {"name": title.get(aid) or e.get("name", aid), "pole": boss.get(aid, aid), "kind": kind, "model": e.get("model", "") if isinstance(e.get("model"), str) else "",
             "daily": {}, "models": {}, "tools": {}, "families": {}, "requests": [], "replies": 0}
        out["agents"][aid] = a
        if not os.path.exists(p):
            continue
        try:
            last = {}
            for sid, at in _ro(p, "select session_id, created_at from transcript_events where created_at>=? order by session_id, created_at", (since,)):
                prev = last.get(sid)
                if prev and 0 < at - prev <= GAP:
                    d = a["daily"].setdefault(_day(at), [0, 0, 0])
                    d[0] += (at - prev) / 60000
                last[sid] = at
            for raw, at, comp in _ro(p, "select event_json, created_at, event_json is null from transcript_events "
                                        "where created_at>=? and message_role='assistant'", (since,)):
                if comp:
                    out["compressed"] += 1
                    continue
                m = (json.loads(raw).get("message") or {})
                a["replies"] += 1
                u = m.get("usage") or {}
                d = a["daily"].setdefault(_day(at), [0, 0, 0])
                d[1] += int(u.get("input") or 0)
                d[2] += int(u.get("output") or 0)
                if m.get("model"):
                    a["models"][m["model"]] = a["models"].get(m["model"], 0) + 1
                for c in m.get("content") or []:
                    if not isinstance(c, dict):
                        continue
                    if c.get("type") == "toolCall":
                        n = c.get("name") or "?"
                        a["tools"][n] = a["tools"].get(n, 0) + 1
                        f = tool_family(n)
                        a["families"][f] = a["families"].get(f, 0) + 1
                    elif c.get("type") == "text" and len(a["requests"]) < 12:
                        for g in ASK.finditer(c.get("text") or ""):
                            s = g.group(0).strip(" -*#>`")
                            if 25 < len(s) < 300 and not NOISE.search(s) and s not in [r["text"] for r in a["requests"]]:
                                a["requests"].append({"at": at, "text": s})
        except Exception as ex:
            a["error"] = str(ex)[:200]
        for d in a["daily"].values():
            d[0] = round(d[0], 1)
        for n in a["tools"]:
            out["toolFamily"][n] = tool_family(n)
    tmp = CACHE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(tmp, CACHE)
    return out


def get():
    try:
        with open(CACHE) as f:
            return json.load(f)
    except Exception:
        with lock:
            return compute()


def run():
    while True:
        try:
            with lock:
                if config.load():
                    compute()
        except Exception:
            pass
        time.sleep(900)
