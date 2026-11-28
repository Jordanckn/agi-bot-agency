"""Configuration de l'agence : découverte d'OpenClaw et choix faits dans l'assistant."""
import glob, json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "config.json")
HOME = os.path.expanduser(os.environ.get("OPENCLAW_STATE_DIR", "~/.openclaw"))
PALETTE = [("#d4a84b", "#ffe29a", "#3a3022"), ("#4da3ff", "#b8dcff", "#1f2b3d"), ("#e463b0", "#ffc4e6", "#35222f"),
           ("#3ddc97", "#c4ffe0", "#1d3329"), ("#a98bff", "#e2d4ff", "#2a2540"), ("#ff9f5a", "#ffd9ba", "#3a2a1e"),
           ("#5b8def", "#b9cfff", "#1c2a4a"), ("#ff7ac6", "#ffd1ea", "#3a2338"), ("#2ec4b6", "#b8fff2", "#1f3438")]

def openclaw_bin():
    found = os.environ.get("OPENCLAW_BIN") or shutil.which("openclaw")
    if not found:
        others = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/openclaw")))
        found = others[-1] if others else None
    if not found:
        raise RuntimeError("Commande openclaw introuvable. Installe OpenClaw ou définis OPENCLAW_BIN.")
    return found

def state_db():
    return os.path.join(HOME, "state", "openclaw.sqlite")

def agents():
    """Liste les agents déclarés dans OpenClaw (aucun secret n'est lu ni renvoyé)."""
    path = os.path.join(HOME, "openclaw.json")
    if not os.path.exists(path):
        raise RuntimeError("OpenClaw n'est pas trouvé dans %s." % HOME)
    with open(path) as f:
        section = json.load(f).get("agents", {})
    entries = section.get("entries") or {a["id"]: a for a in section.get("list", [])}
    out = {}
    for aid, a in entries.items():
        name = (a.get("identity") or {}).get("name") or a.get("name") or aid
        allow = [x for x in (a.get("subagents") or {}).get("allowAgents", []) if x != aid and x != "*"]
        out[aid] = {"id": aid, "name": name[:60], "allow": allow, "default": bool(a.get("default"))}
    return out

def discover():
    found = agents()
    if not found:
        raise RuntimeError("Aucun agent dans OpenClaw. Crée au moins un agent puis réessaie.")
    lead = max(found.values(), key=lambda a: (len(a["allow"]), a["default"]))["id"]
    children = {x for a in found.values() for x in a["allow"]}
    for a in found.values():
        a["pole"] = a["id"] == lead or bool(a["allow"]) or a["id"] not in children
        a["team"] = len([x for x in a["allow"] if x in found])
    return {"ceo": lead, "agents": list(found.values())}

def short(name):
    return re.sub(r"^(Pôle|Pole)\s+", "", re.split(r"\s[·\-–—|]\s", name)[-1])[:22]

def save(data):
    found = agents()
    agency = str(data.get("agency", "")).strip()[:32]
    owner = str(data.get("owner", "")).strip()[:32]
    ceo = data.get("ceo")
    chosen = [x for x in data.get("poles", []) if x in found and x != ceo][:14]
    if not agency or not owner or ceo not in found:
        raise ValueError("Indique le nom de l'agence, ton prénom et le CEO.")
    with open(FILE + ".tmp", "w") as f:
        json.dump({"agency": agency, "owner": owner, "ceo": ceo, "poles": chosen, "lang": str(data.get("lang") or "fr")[:2]}, f, ensure_ascii=False, indent=1)
    os.replace(FILE + ".tmp", FILE)

def load():
    """Configuration complète, ou None tant que l'assistant n'est pas terminé."""
    try:
        with open(FILE) as f:
            c = json.load(f)
        found = agents()
    except (OSError, ValueError, RuntimeError):
        return None
    ids = [x for x in [c.get("ceo")] + c.get("poles", []) if x in found]
    if not ids or ids[0] != c.get("ceo"):
        return None
    poles = []
    for i, aid in enumerate(ids):
        a = found[aid]
        color, light, floor = PALETTE[i % len(PALETTE)]
        team = [[short(found[x]["name"]) if " · " not in found[x]["name"] else found[x]["name"].split(" · ")[0][:24],
                 "Sous-agent de " + a["name"], x] for x in a["allow"] if x in found and x not in ids]
        poles.append({"id": aid, "name": a["name"], "short": "CEO" if i == 0 else short(a["name"]),
                      "color": color, "light": light, "floor": floor, "team": team})
    return {"agency": c["agency"], "owner": c["owner"], "ceo": c["ceo"], "poles": poles, "lang": c.get("lang", "fr")}

def public():
    c = load() or {"agency": "Agence", "owner": "Fondateur", "ceo": "", "poles": []}
    return dict(c, initial=c["agency"][:1].upper())
