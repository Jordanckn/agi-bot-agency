# Build Your Agency with AGI-BOT

Tableau de bord local qui présente tes agents [OpenClaw](https://docs.openclaw.ai) comme une agence : ville et tour, bureaux, organigramme, suivi des missions, réunions et conversations.

## Prérequis
- OpenClaw installé et au moins un agent configuré
- Python 3.9 ou plus récent (aucune dépendance)
- Testé sur macOS uniquement

## Démarrer
    python3 server.py
puis ouvrir http://127.0.0.1:8788 (ou double-cliquer sur `start.command`).
L'assistant (français, anglais, chinois, espagnol, hébreu, arabe, russe, allemand, italien) demande l'accord pour se connecter à OpenClaw, puis :
1. le nom de ta société ;
2. ton site web, si tu en as un ;
3. sinon, ce que fait ton agence.

L'IA propose une organisation (CEO, managers, agents). Après validation, les agents sont ajoutés à OpenClaw, sans modifier les existants. Un tutoriel s'affiche ensuite (bouton « ? »). Tu peux aussi organiser des agents déjà créés.

## Variables
`AGIBOT_PORT`, `OPENCLAW_STATE_DIR`, `OPENCLAW_BIN`

## Ce que fait l'application
- Lit les bases OpenClaw en lecture seule.
- **Écrit dans la configuration OpenClaw uniquement pour ajouter les agents que tu valides** (sauvegarde ton `openclaw.json` avant).
- Si tu donnes un site web, sa page d'accueil est téléchargée et son texte envoyé à ton modèle.
- Réunions, messages et missions validées appellent `openclaw agent` : tes agents agissent selon leurs propres droits et consomment ton abonnement.
- Écoute uniquement sur 127.0.0.1. Ne l'expose pas sur un réseau : il n'y a pas d'authentification.
- La dictée et la lecture vocale utilisent les services du navigateur ; selon le navigateur, la voix peut être envoyée à un tiers.

## Limites
- Les textes du tableau de bord sont traduits en partie ; les phrases composées restent en français.
- Traductions non relues par des locuteurs natifs.
Les structures internes d'OpenClaw peuvent changer d'une version à l'autre et casser la lecture.
Pour recommencer la configuration, supprimer `config.json`.
