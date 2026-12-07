#!/usr/bin/env python3
"""Tableau de bord local AGI-BOT : lecture seule des données OpenClaw."""
import json, os, re, sqlite3, subprocess, threading, time
import config
import onboard
import meetings
import cascade
import recruit
import fils
import fiche
import statistiques
import gardien
import journal, incidents, livrables, reglages, extensions, rh
import apercu, guide, immersif, pole, ventes
import urllib.parse as up
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HOME = config.HOME
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("AGIBOT_PORT", "8788"))

def clean(text, n=160):
    if not text:
        return ""
    t = re.sub(r"\s+", " ", str(text))
    t = re.sub(r"(sk-|sb_|EAA|Bearer )[A-Za-z0-9_\-\.]{8,}|[A-Za-z0-9_\-]{40,}", "[masqué]", t)
    return t[:n]

def clean_lines(text, n=420):
    """Comme clean, en gardant les retours à la ligne."""
    return "\n".join(filter(None, (clean(x, n) for x in str(text).splitlines())))[:n]

def rows(path, sql, args=()):
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=2)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute(sql, args)]
    finally:
        db.close()

def jobs_fixed(job, st):
    """Automatisation déjà rebranchée (par le gardien ou à la main) depuis son dernier échec : plus « bloquée »."""
    return (st.get("lastRunStatus") or st.get("lastStatus")) == "error" and (job.get("updatedAtMs") or 0) > (st.get("lastRunAtMs") or 0)

def toggle_job(data):
    """Active ou met en pause une automatisation OpenClaw existante (un clic dans l'onglet Automatisations)."""
    jid, on = str(data.get("id", "")), data.get("on")
    if not re.fullmatch(r"[0-9a-f-]{8,64}", jid) or not isinstance(on, bool):
        raise ValueError("Demande invalide.")
    if not rows(config.state_db(), "select 1 from cron_jobs where job_id=?", (jid,)):
        raise ValueError("Automatisation introuvable.")
    r = subprocess.run([config.openclaw_bin(), "automations", "enable" if on else "disable", jid], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise ValueError("OpenClaw a refusé : " + clean((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else "erreur"))
    return {"ok": True, "on": on}

def snapshot():
    errors = []
    conf = config.load()
    agents = {p["id"]: {"id": p["id"], "name": p["name"], "last": 0, "work": []} for p in conf["poles"]}
    state = HOME + "/state/openclaw.sqlite"
    jobs, tasks = [], []
    try:
        for r in rows(state, "select * from cron_jobs"):
            job, st = dict(json.loads(r["job_json"] or "{}"), updatedAtMs=r["updated_at"] if "updated_at" in r.keys() else 0), json.loads(r["state_json"] or "{}")
            st = st.get("state", st)
            s = job.get("schedule", {})
            jobs.append({"id": r["job_id"], "agent": r["agent_id"] or r["owner_agent_id"] or "", "name": clean(r["name"], 90),
                         "enabled": bool(r["enabled"]),
                         "team": sorted(set(re.findall(r"emp-[a-z0-9-]+", (job.get("payload") or {}).get("message", "")))),
                         "when": " ".join(str(x) for x in (s.get("expr") or s.get("everyMs") or s.get("at"), s.get("tz")) if x),
                         "next": st.get("nextRunAtMs"), "lastRun": st.get("lastRunAtMs"),
                         "status": "réparée" if jobs_fixed(job, st) else st.get("lastRunStatus") or st.get("lastStatus"),
                         "running": bool(st.get("runningAtMs")), "error": "" if jobs_fixed(job, st) else clean(st.get("lastError"))})
        # une exécution peut finir sans planter alors que le travail n'est pas fait : le compte rendu le dit
        for j in jobs:
            if j["status"] in ("ok", "succeeded"):
                dernier = rows(state, "select terminal_summary s from task_runs where runtime='cron' and source_id=? and status='succeeded' order by created_at desc limit 1", (j["id"],))
                j["resultat"] = incidents.verdict(dernier[0]["s"]) if dernier else ""
    except Exception as e:
        errors.append("automatisations : " + clean(e))
    try:
        for r in rows(state, "select agent_id,label,status,created_at,ended_at,last_event_at,last_tool_name,error,terminal_outcome "
                             "from task_runs order by coalesce(last_event_at,created_at) desc limit 40"):
            tasks.append({"agent": r["agent_id"] or "", "label": clean(r["label"] or "Tâche", 90), "status": r["status"],
                          "outcome": r["terminal_outcome"], "at": r["last_event_at"] or r["created_at"],
                          "tool": r["last_tool_name"], "error": clean(r["error"])})
    except Exception as e:
        errors.append("tâches : " + clean(e))
    for aid, a in agents.items():
        p = "%s/agents/%s/agent/openclaw-agent.sqlite" % (HOME, aid)
        if not os.path.exists(p):
            continue
        try:
            for r in rows(p, "select session_key,status,updated_at,label,display_name from session_nodes "
                             "where archived_at is null order by updated_at desc limit 25"):
                a["last"] = max(a["last"], r["updated_at"] or 0)
                key = r["session_key"]
                kind = "employé" if ":subagent:" in key else "automatisation" if ":cron:" in key else "conversation"
                a["work"].append({"title": clean(r["label"] or r["display_name"] or "Conversation principale", 80),
                                  "kind": kind, "status": r["status"], "at": r["updated_at"]})
        except Exception as e:
            errors.append(aid + " : " + clean(e))
    roles = {p["id"]: p["team"] for p in conf["poles"]}
    for aid, a in agents.items():
        a["roles"] = roles.get(aid, [])
        a["live"] = {}
        for item in a["roles"]:
            if len(item) < 3:
                continue
            p = "%s/agents/%s/agent/openclaw-agent.sqlite" % (HOME, item[2])
            if os.path.exists(p):
                try:
                    got = rows(p, "select coalesce(label,display_name,'Tâche') t from session_nodes where status='running' limit 1")
                    if got:
                        a["live"][item[2]] = clean(got[0]["t"], 80)
                except Exception:
                    pass
    for aid, a in agents.items():
        p = "%s/agents/%s/agent/openclaw-agent.sqlite" % (HOME, aid)
        a["said"] = []
        if not os.path.exists(p):
            continue
        try:
            for r in rows(p, "select event_json, created_at from transcript_events where message_role='assistant' "
                             "and event_json is not null order by created_at desc limit 40"):
                content = (json.loads(r["event_json"]).get("message") or {}).get("content")
                text = content if isinstance(content, str) else " ".join(
                    x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text")
                if text.strip() and text.strip() not in ("OK", "NO_REPLY"):
                    a["said"].append({"text": clean_lines(text), "at": r["created_at"]})
                if len(a["said"]) >= 5:
                    break
        except Exception as e:
            errors.append(aid + " : " + clean(e))
    staff = {}
    for a in agents.values():
        for item in a["roles"]:
            if len(item) < 3:
                continue
            p = "%s/agents/%s/agent/openclaw-agent.sqlite" % (HOME, item[2])
            info = staff[item[2]] = {"said": [], "work": []}
            if not os.path.exists(p):
                continue
            try:
                for w in rows(p, "select coalesce(label,display_name,'Tâche') t, status, updated_at from session_nodes order by updated_at desc limit 8"):
                    info["work"].append({"title": clean(w["t"], 80), "status": w["status"], "at": w["updated_at"]})
                for m in rows(p, "select event_json, created_at from transcript_events where message_role='assistant' and event_json is not null order by created_at desc limit 12"):
                    c = (json.loads(m["event_json"]).get("message") or {}).get("content")
                    t = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")
                    if t.strip():
                        info["said"].append({"text": clean_lines(t), "at": m["created_at"]})
                    if len(info["said"]) >= 3:
                        break
            except Exception as e:
                errors.append(item[2] + " : " + clean(e))
    links = []
    try:
        for r in rows(state, "select requester_agent_id a, agent_id b, label, status, coalesce(last_event_at,created_at) t "
                             "from task_runs where requester_agent_id is not null and requester_agent_id != agent_id "
                             "order by t desc limit 20"):
            if r["status"] == "running" or time.time() * 1000 - (r["t"] or 0) < 120000:
                links.append({"from": r["a"], "to": r["b"], "label": clean(r["label"], 60)})
    except Exception as e:
        errors.append("échanges : " + clean(e))
    return {"staff": staff, "links": links, "meeting": meetings.info(), "cascade": cascade.info(), "now": int(time.time() * 1000), "agents": agents, "jobs": jobs, "tasks": tasks, "errors": errors}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Refuse les noms d'hôte étrangers (protection contre le DNS rebinding).
        if self.headers.get("Host") not in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT):
            return self.send_error(403)
        if self.path == "/config.js":
            body, kind = ("window.QG=" + json.dumps(config.public()).replace("<", "\\u003c") + ";").encode(), "text/javascript; charset=utf-8"
        elif self.path in ("/i18n.js", "/guide"):
            name = {"/i18n.js": "i18n.js", "/guide": "setup.html"}[self.path]
            with open(os.path.join(HERE, name), "rb") as f:
                body = f.read()
            kind = "text/javascript; charset=utf-8" if name.endswith(".js") else "text/html; charset=utf-8"
        elif self.path.split("?")[0] == "/setup":
            with open(os.path.join(HERE, "setup.html"), "rb") as f:
                body, kind = f.read(), "text/html; charset=utf-8"
        elif self.path == "/" and not config.load():
            self.send_response(302)
            self.send_header("Location", "/setup")
            return self.end_headers()
        elif self.path != "/" and not config.load():
            return self.send_error(409)
        elif self.path == "/statistiques" and config.load():
            body, kind = json.dumps(statistiques.get()).encode(), "application/json"
        elif self.path.startswith("/fiche?id=") and config.load():
            try:
                got = fiche.get(self.path[10:])
            except Exception as e:
                got = {"error": clean(e)}
            body, kind = json.dumps(got).encode(), "application/json"
        elif self.path in ("/salle.js", "/voix.js", "/fils.js", "/fiche.js", "/statistiques.js", "/recrutement"):
            name = "recrutement.html" if self.path == "/recrutement" else self.path[1:]
            with open(os.path.join(HERE, name), "rb") as f:
                body = f.read()
            kind = "text/html; charset=utf-8" if name.endswith(".html") else "text/javascript; charset=utf-8"
        elif self.path in ("/aide", "/ventes", "/immersif", "/apercu.js"):
            name = self.path[1:] if "." in self.path else self.path[1:] + ".html"
            with open(os.path.join(HERE, name), "rb") as f:
                body = f.read()
            kind = ("text/javascript" if name.endswith(".js") else "text/html") + "; charset=utf-8"
        elif self.path.split("?")[0] in ("/immersif.json", "/immersif/action", "/immersif/fil"):
            u = up.urlsplit(self.path)
            q = {k: v[0] for k, v in up.parse_qs(u.query).items()}
            try:
                got = (immersif.frise(q.get("jours", 7)) if u.path == "/immersif.json" else
                       immersif.detail(q.get("id")) if u.path == "/immersif/action" else immersif.fil(q.get("id")))
            except Exception as e:
                got = {"error": clean(e)}
            body, kind = json.dumps(got).encode(), "application/json"
        elif self.path in ("/aide.json", "/aide/etat", "/ventes.json"):
            try:
                got = ventes.info() if self.path == "/ventes.json" else guide.info() if self.path == "/aide.json" else guide.conversation()
            except Exception as e:
                got = {"error": clean(e)}
            body, kind = json.dumps(got).encode(), "application/json"
        elif self.path.startswith("/apercu/") and "?p=" in self.path:
            u = up.urlsplit(self.path)
            mode = u.path[8:]
            if mode not in ("fichier", "html", "vignette"):
                return self.send_error(404)
            return apercu.serve(self, (up.parse_qs(u.query).get("p") or [""])[0], mode)
        elif self.path == "/rh.json":
            try:
                body, kind = json.dumps(rh.info()).encode(), "application/json"
            except Exception as e:
                body, kind = json.dumps({"error": clean(e)}).encode(), "application/json"
        elif self.path == "/recrutement/etat":
            body, kind = json.dumps(recruit.info()).encode(), "application/json"
        elif self.path == "/fils" or self.path.startswith("/fils?id="):
            try:
                got = fils.listing() if self.path == "/fils" else fils.get(self.path[9:])
            except Exception:
                return self.send_error(404)
            body, kind = json.dumps(got).encode(), "application/json"
        elif self.path.startswith("/media?i="):
            return livrables.serve(self, self.path[9:])
        elif self.path == "/livrables.json":
            body, kind = json.dumps({"items": livrables.scan()}).encode(), "application/json"
        elif self.path == "/reglages.json":
            body, kind = json.dumps(reglages.get()).encode(), "application/json"
        elif re.fullmatch(r"/extensions/agent\?id=[A-Za-z0-9_-]{1,80}", self.path):
            body, kind = json.dumps(extensions.for_agent(self.path.split("=", 1)[1])).encode(), "application/json"
        elif self.path in ("/extensions.json", "/extensions.json?refresh=1"):
            body, kind = json.dumps(extensions.get(self.path.endswith("1"))).encode(), "application/json"
        elif self.path.split("?")[0] in ("/livrables", "/parametres", "/extensions", "/page.css", "/incidents.js"):
            name = self.path.split("?")[0][1:]
            name = name if "." in name else name + ".html"
            kind = {"css": "text/css", "js": "text/javascript", "html": "text/html"}[name.rsplit(".", 1)[1]] + "; charset=utf-8"
            with open(os.path.join(HERE, name), "rb") as f:
                body = f.read()
        elif self.path == "/incidents":
            body, kind = json.dumps(incidents.get()).encode(), "application/json"
        elif self.path.startswith("/journal?"):
            from urllib.parse import parse_qs
            q = {k: x[0] for k, x in parse_qs(self.path.split("?", 1)[1]).items()}
            try:
                got = journal.session(q.get("id", ""), q["key"]) if "key" in q else journal.listing(q.get("id", ""))
            except Exception as e:
                got = {"error": clean(e)}
            body, kind = json.dumps(got).encode(), "application/json"
        elif self.path == "/api":
            try:
                body, kind = json.dumps(snapshot()).encode(), "application/json"
            except Exception as e:
                return self.send_error(500, clean(e).encode("ascii", "ignore").decode())
        elif self.path.startswith("/history"):
            got = re.fullmatch(r"/history(?:\?before=(r-[0-9]{8}-[0-9]{6}))?", self.path)
            if not got:
                return self.send_error(404)
            body, kind = json.dumps(meetings.history(got.group(1))).encode(), "application/json"
        elif self.path == "/":
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                body, kind = f.read(), "text/html; charset=utf-8"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Seule la page du QG peut agir : même origine et en-tête dédié (anti-CSRF).
        host = self.headers.get("Host")
        if (host not in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT) or self.path not in ("/meeting", "/fils", "/recrutement", "/rh", "/automatisation", "/fiche", "/incident", "/reglages", "/aide", "/apercu/verifier", "/ventes", "/immersif", "/setup/connect", "/setup/save", "/setup/propose", "/setup/create")
                or self.headers.get("Origin") != "http://" + host or self.headers.get("X-QG") != "1"):
            return self.send_error(403)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 40000:
                raise ValueError("Message trop long.")
            data = json.loads(self.rfile.read(n))
            out = {}
            if self.path == "/setup/connect":
                out = config.discover()
            elif self.path == "/setup/save":
                config.save(data)
                meetings.reload()
            elif self.path == "/setup/propose":
                out = onboard.propose(data)
            elif self.path == "/setup/create":
                out = onboard.create(data.get("answers") or {}, data.get("plan") or {})
                meetings.reload()
            elif config.load():
                if self.path == "/reglages":
                    out = reglages.save(data)
                elif self.path == "/aide":
                    out = guide.action(data)
                elif self.path == "/immersif":
                    out = immersif.action(data)
                elif self.path == "/ventes":
                    out = ventes.action(data)
                elif self.path == "/apercu/verifier":
                    out = {"fichiers": apercu.verifier([x for x in (data.get("refs") or []) if isinstance(x, dict)])}
                elif self.path == "/rh":
                    out = rh.action(data)
                    meetings.reload()
                elif self.path == "/incident":
                    out = incidents.action(data)
                elif self.path == "/fils":
                    out = fils.action(data)
                elif self.path == "/automatisation":
                    out = toggle_job(data)
                elif self.path == "/fiche":
                    out = fiche.save(data)
                elif self.path == "/recrutement":
                    recruit.action(data)
                else:
                    (cascade if data.get("kind") in ("cascade", "produce", "retry") else meetings).action(data)
            else:
                raise ValueError("Configuration à terminer.")
            code = 200
        except Exception as e:
            code, out = 400, {"error": clean(e)}
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(out).encode())

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer.request_queue_size = 64   # la page charge de nombreux fichiers à la fois
    print("QG AGI-BOT : http://127.0.0.1:%d  (Ctrl+C pour arrêter)" % PORT)
    threading.Thread(target=meetings.scheduler, daemon=True).start()
    threading.Thread(target=fils.titler, daemon=True).start()
    threading.Thread(target=gardien.run, daemon=True).start()
    threading.Thread(target=statistiques.run, daemon=True).start()
    reglages.apply()
    if config.load():
        rh.roster()   # prépare la lecture de l'activité
    threading.Thread(target=incidents.run, daemon=True).start()
    threading.Thread(target=livrables.run, daemon=True).start()
    threading.Thread(target=pole.run, daemon=True).start()
    threading.Thread(target=immersif.run, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
