"""Gardien des automatisations : quand un compte ChatGPT est reconnecté, OpenClaw bloque les tâches qui y étaient liées.
On les rebranche sur le même compte, toutes les 10 minutes. Un compte supprimé ou déconnecté demande le propriétaire : on le signale seulement."""
import json, os, re, sqlite3, subprocess, time
import config, meetings as M

LOG = os.path.join(M.DIR, "gardien.json")
RELOGGED = "was signed in again or replaced"
GONE = "was removed or signed out"

def jobs():
    db = sqlite3.connect("file:%s?mode=ro" % config.state_db(), uri=True, timeout=5)
    try:
        return [(i, n, dict(json.loads(j or "{}"), updatedAtMs=u), json.loads(s or "{}")) for i, n, j, s, u in
                db.execute("select job_id, name, job_json, state_json, updated_at from cron_jobs where enabled=1")]
    finally:
        db.close()

def note(entry):
    log = []
    try:
        with open(LOG) as f:
            log = json.load(f)
    except (OSError, ValueError):
        pass
    log = (log + [dict(entry, at=int(time.time() * 1000))])[-50:]
    with open(LOG + ".tmp", "w") as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
    os.replace(LOG + ".tmp", LOG)

def check():
    for jid, name, job, st in jobs():
        st = st.get("state", st)
        err = str(st.get("lastError") or "")
        if st.get("lastRunStatus") != "error" or (job.get("updatedAtMs") or 0) > (st.get("lastRunAtMs") or 0):
            continue   # pas en erreur, ou déjà modifiée depuis l'échec
        if RELOGGED in err:
            got = re.search(r"on account (\S+?), which", err)
            if not got:
                continue
            model = ((job.get("payload") or {}).get("model") or "").split("@")[0]
            if not model:
                continue   # modèle inconnu : on ne devine pas
            r = subprocess.run([config.openclaw_bin(), "automations", "edit", jid, "--model", "%s@%s" % (model, got.group(1))],
                               capture_output=True, text=True, timeout=120)
            note({"tache": name, "action": "rebranchée sur le même compte" if r.returncode == 0 else "échec du rebranchement"})
        elif GONE in err:
            note({"tache": name, "action": "compte déconnecté : reconnexion par le propriétaire nécessaire"})

def run():
    while True:
        try:
            if config.load():
                check()
        except Exception as e:
            note({"tache": "gardien", "action": "erreur : %s" % str(e)[:150]})
        time.sleep(600)
