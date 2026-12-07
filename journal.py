"""Journal de travail d'un agent : toutes ses conversations OpenClaw (réunions, automatisations, tickets IT,
tâches déléguées, contrôles), lues en lecture seule dans sa base. L'interface OpenClaw n'ouvre que la session
principale d'un agent ; le travail réel est rangé dans d'autres sessions, d'où ce journal."""
import json, os, re, sqlite3, subprocess, time
import config, fiche

HOME = config.HOME
ZSTD = next((p for p in ("/opt/homebrew/bin/zstd", "/usr/local/bin/zstd") if os.path.exists(p)), None)


def _db(aid):
    if aid not in config.agents():
        raise ValueError("Agent inconnu.")
    p = os.path.join(HOME, "agents", aid, "agent", "openclaw-agent.sqlite")
    if not os.path.exists(p):
        raise ValueError("Cet agent n'a encore rien fait dans OpenClaw.")
    return p


def _jobs():
    try:
        return {r["job_id"]: r["name"] for r in fiche._ro(HOME + "/state/openclaw.sqlite", "select job_id,name from cron_jobs")}
    except Exception:
        return {}


def _names():
    try:
        return {k: v["name"] for k, v in config.agents().items()}
    except Exception:
        return {}


def _kind(key, jobs, names, spawned):
    rest = key.split(":", 2)[2] if key.count(":") >= 2 else key
    day = lambda ms: time.strftime("%d/%m %Hh%M", time.localtime(int(ms) / 1000)) if ms else ""
    if rest == "main":
        return "principale", "Conversation principale"
    if rest.startswith("cron:"):
        jid = rest.split(":")[1]
        return "automatisation", "Automatisation · " + jobs.get(jid, "supprimée")
    m = re.match(r"incident-(bug-\d+)", rest)
    if m:
        return "ticket", "Ticket " + m.group(1).upper()
    if rest.startswith("subagent:") or spawned:
        by = names.get((spawned or "").split(":")[1] if spawned and spawned.count(":") else "", "")
        return "delegation", "Tâche déléguée" + (" par " + by if by else "")
    if rest.startswith("reunion-immersif-"):
        return "reunion", "Discussion sur une action (Immersive View)"
    if rest.startswith("reunion-titre"):
        return "systeme", "Titre de réunion (automatique)"
    m = re.match(r"reunion-([rc])-(\d{8})-(\d{4})", rest)
    if m:
        d = m.group(2)
        lab = ("Réunion" if m.group(1) == "r" else "Conversation QG") + " du %s/%s %sh%s" % (d[6:], d[4:6], m.group(3)[:2], m.group(3)[2:])
        return "reunion", lab + (" · mission" if rest.endswith("-mission") else "")
    if rest.startswith("controle-"):
        return "systeme", "Contrôle du QG"
    return "autre", rest


def listing(aid):
    rows = fiche._ro(_db(aid), "select w.session_key, max(coalesce(t.created_at,w.updated_at)) updated_at, count(t.seq) n, "
                     "n.status, n.spawned_by, n.label, n.display_name, n.archived_at from session_windows w "
                     "join transcript_events t on t.session_id=w.session_id and t.message_role in ('user','assistant') "
                     "left join session_nodes n on n.session_key=w.session_key group by w.session_key order by updated_at desc limit 300")
    jobs, names, out = _jobs(), _names(), []
    for r in rows:
        kind, title = _kind(r["session_key"], jobs, names, r["spawned_by"])
        out.append({"key": r["session_key"], "type": kind, "titre": title if kind != "autre" and (not (r["label"] or r["display_name"]) or " " not in (r["label"] or r["display_name"]) or kind == "automatisation") else (r["label"] or r["display_name"]), "etat": r["status"] or "",
                    "at": r["updated_at"], "messages": r["n"], "archivee": bool(r["archived_at"])})
    return {"id": aid, "nom": names.get(aid, aid), "sessions": out}


def _unzip(blob):
    if not ZSTD or not blob:
        return None
    try:
        return subprocess.run([ZSTD, "-dc"], input=blob, capture_output=True, timeout=10).stdout.decode("utf-8", "replace")
    except Exception:
        return None


def _text(msg):
    c = msg.get("content")
    if isinstance(c, str):
        return c, []
    parts, tools = [], []
    for x in c or []:
        if not isinstance(x, dict):
            continue
        if x.get("type") == "text" and x.get("text"):
            parts.append(x["text"])
        elif x.get("type") in ("toolCall", "tool_use"):
            tools.append(x.get("name") or "outil")
    return "\n".join(parts), tools


def session(aid, key):
    if not re.fullmatch(r"agent:[a-z0-9-]+:[A-Za-z0-9:._-]{1,200}", key or "") or key.split(":")[1] != aid:
        raise ValueError("Conversation inconnue.")
    p = _db(aid)
    rows = fiche._ro(p, "select message_role,event_json,event_zstd,created_at from transcript_events where session_id in "
                     "(select session_id from session_windows where session_key=?) and message_role in ('user','assistant') "
                     "order by created_at desc, seq desc limit 300", (key,))
    if not rows:
        raise ValueError("Conversation vide ou introuvable.")
    msgs = []
    for r in reversed(rows):
        raw = r["event_json"] or _unzip(r["event_zstd"])
        if not raw:
            continue
        try:
            m = json.loads(raw).get("message") or {}
        except ValueError:
            continue
        t, tools = _text(m)
        t = t.strip()
        if not t and not tools:
            continue
        if t in ("NO_REPLY", "HEARTBEAT_OK"):
            continue
        msgs.append({"role": r["message_role"], "texte": t[:6000], "outils": tools[:12], "at": r["created_at"]})
    return {"key": key, "messages": msgs}
