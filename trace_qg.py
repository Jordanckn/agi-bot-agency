"""Recopie les échanges du QG dans la conversation principale de chaque agent, pour qu'on les retrouve
directement dans sa page OpenClaw. `chat.inject` ajoute une note sans lancer l'agent (aucun coût)."""
import json, os, queue, subprocess, threading, time
import config

Q = queue.Queue()
_worker = None


def _call(method, params):
    binary = config.openclaw_bin()
    env = dict(os.environ, PATH=os.path.dirname(binary) + ":" + os.environ.get("PATH", ""))
    r = subprocess.run([binary, "gateway", "call", method, "--json", "--params", json.dumps(params), "--timeout", "60000"],
                       capture_output=True, text=True, timeout=120, env=env)
    return r.returncode == 0, r.stdout + r.stderr


def send(agent, text):
    key = "agent:%s:main" % agent
    p = {"sessionKey": key, "message": text[:12000], "label": "QG AGI-BOT"}
    ok, out = _call("chat.inject", p)
    if not ok and "session not found" in out:
        _call("sessions.create", {"key": key, "agentId": agent})
        ok, out = _call("chat.inject", p)
    return ok


def _run():
    while True:
        agent, text = Q.get()
        for essai in range(3):
            try:
                if send(agent, text):
                    break
            except Exception:
                pass
            time.sleep(60)   # Gateway occupé ou arrêté : on réessaie
        Q.task_done()


def note(agent, text):
    global _worker
    if not _worker or not _worker.is_alive():
        _worker = threading.Thread(target=_run, daemon=True)
        _worker.start()
    Q.put((agent, text))
