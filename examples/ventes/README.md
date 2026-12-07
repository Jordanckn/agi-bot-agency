# Onglet Ventes : les fichiers attendus

Dans **Paramètres → Ventes**, indique l'identifiant de ton agent commercial. Place ensuite ces fichiers dans son dossier de travail OpenClaw :

| Fichier | Rôle |
|---|---|
| `livrables/pipeline.json` | chiffres réels (`reel`) et objectifs (`objectifs`) ; une valeur absente s'affiche « — » |
| `livrables/decisions.json` | liste `{type, titre, detail}` de ce qui attend ton arbitrage |
| `livrables/rapports/AAAA-MM-JJ-matin.md` | rapport du matin affiché dans l'onglet (aussi `-soir`, `-comite`) |
| `MANDATS.md` | puces sous le titre `## Mandats accordés` |

Le bouton « Stop prospection » crée `livrables/STOP-PROSPECTION.flag`. Ajoute aux consignes des agents qui envoient : « Avant tout envoi de prospection, vérifie que ce fichier n'existe pas. »

Les fichiers de ce dossier sont des exemples fictifs.
