=== debut | Comprendre | 🧭 | Le QG en deux minutes
Le QG est le **bureau de direction** de ton agence. Il montre ce que font tes agents, te permet de leur parler et de décider.

## Les trois couches
- **OpenClaw, le moteur.** Il tourne sur ta machine (le « Gateway »). C'est lui qui fait réellement travailler les agents.
- **Les agents, ton entreprise.** Un CEO, des responsables de pôle et leurs employés. Chacun a un dossier avec ses consignes.
- **Le QG, ton tableau de bord.** Il ne fait pas le travail des agents : il l'affiche et transmet tes demandes.

## Ce qui est réel et ce qui est décor
- **Réel :** les conversations, les réunions, les tâches programmées, les tickets, les fichiers produits.
- **Décor :** la ville, les passants, les animations. Elles ne prouvent aucun travail.
- Une mission n'est vraiment faite que s'il existe un livrable ou une preuve.

## La règle d'or
Rien n'est publié, envoyé, signé ou dépensé en dehors de ce que tu as autorisé.

=== hierarchie | Comprendre | 👥 | La chaîne de commandement
## Qui commande qui
- **Toi** : tu décides.
- **Le CEO** : il fixe des missions générales et les confie aux managers.
- **Les managers de pôle** : ils découpent la mission, la répartissent, contrôlent, puis exécutent l'action externe autorisée.
- **Les employés** : chacun a un métier et un livrable. Il ne répond qu'à son manager.

## Ton privilège
Tu peux parler directement à n'importe quel agent, employés compris.

=== conversations | Au quotidien | 💬 | Parler à un agent
## Les façons de parler
- **Conversations** : écrit, avec toute l'équipe, un manager ou un employé. Le signe `@` choisit l'interlocuteur.
- **Bureau** : sélectionne un agent puis « Parler à ».
- **Parler en direct** : à voix haute.

## Toute l'équipe
**Nouvelle conversation** s'ouvre sur « Toute l'équipe » : tu écris une fois, le CEO consulte les pôles utiles (quatre au plus) et répond d'une seule voix.

## Des conversations indépendantes
Chaque conversation a son propre fil. Tu peux en changer sans attendre : celle qui travaille continue en arrière-plan (● dans la liste).

## Valider une mission
En tête-à-tête, clique sur **✓ Valider la mission** : l'agent rédige un brief, son responsable est informé, puis **il réalise la mission** et te rend compte au même endroit. Valider n'ajoute aucune autorisation. Une mission déjà validée n'est pas redemandée.

## Les cartes sous la conversation
Une croix les ferme, le détail est replié, et un lien les réaffiche.

=== apercu | Au quotidien | 👁️ | Ouvrir un fichier cité dans la conversation
## Comment ça marche
Quand un agent cite un fichier, une **pastille** apparaît sous son message. Un clic l'ouvre dans un **panneau à droite** (✕ ou Échap pour fermer, ↗ nouvel onglet, ⬇ télécharger).

## Formats
PDF, Word, Excel (`.xlsx`, avec le module Python `openpyxl`), CSV, texte, images, vidéos, audio, pages web. Certaines conversions utilisent des outils de macOS.

## Limites
Seuls les fichiers des dossiers de tes agents sont visibles ; les secrets, clés et bases de données ne le sont jamais. Pour ajouter un dossier : variable `AGIBOT_PREVIEW_ROOTS`.

=== resume | Au quotidien | 📄 | Le manager qui sait tout et son résumé PDF
## Sa mémoire
Le QG relève ce qui se passe dans chaque pôle (tâches, missions, fichiers, réponses de l'équipe, tickets). Ce relevé est joint à chaque prise de parole du manager et enregistré dans `ETAT-DU-POLE.md`.

## Demander un résumé
Écris « fais-moi un résumé en PDF de ton pôle », ou clique sur **📄 Résumé PDF du pôle**.

## Ce qui se passe
Le manager interroge jusqu'à deux collaborateurs, rédige, puis le QG fabrique le PDF (Google Chrome nécessaire) avec les rendus.

## À garder en tête
Un fichier existant ne prouve ni sa validation ni sa publication.

=== reunions | Au quotidien | 🏛️ | Les réunions façon comité
## Le déroulé
Objectif et ordre du jour, positions, débat, options avec recommandation, **ta décision**, plan d'action (qui, quoi, quand, indicateur) et compte rendu.

## Après
Les missions ne partent qu'après ta validation (✓).

## Durée
Un maître du temps limite chaque prise de parole et la réunion entière (Paramètres).

=== immersive | Au quotidien | ✦ | Immersive View : la frise de ce qui a été fait
## L'ouvrir
Onglet **Automatisations**, bouton **✦ Immersive View** en haut à droite. ✕ ou Échap pour revenir.

## La frise
Chaque carte est une action réelle : automatisation exécutée, mission validée, fichiers livrés ou panne réglée, avec l'agent, l'heure, le résultat et les aperçus. En pointillés après « Maintenant » : ce qui est prévu.
Molette ou glisser pour avancer, flèches ← → pour passer d'une action à l'autre, **▶ Rejouer** pour revoir le film des dernières actions. Filtres par pôle, période, fichiers, échecs.

## Les statuts
**Terminée** : la tâche est allée au bout. **Bloquée** ou **partielle** : son compte rendu annonce que le travail n'est pas fait ou pas fini. **En échec** : elle a planté. Le filtre « À revoir » réunit les trois derniers. C'est une lecture du début du compte rendu : ouvre la carte pour vérifier.

## Une action en détail
Clique sur une carte : compte rendu complet, fichiers, passages précédents de la tâche, prochaine exécution, et son travail pas à pas.

## Discuter avec l'agent
**💬 Discuter avec lui** ouvre une conversation à droite, propre à cette action : il reçoit son compte rendu et ses fichiers. Par défaut il explique et propose sans rien exécuter. Coche **Le laisser retravailler le résultat** pour qu'il produise une nouvelle version dans ses livrables : rien n'est publié, envoyé ni dépensé.

## Donner un feedback
**★ Donner un feedback** (ou « En feedback » sous la saisie) écrit ta consigne dans son `FEEDBACK.md`, qu'il relit avant chaque tâche, et informe son responsable. La frise indique quand l'agent l'a relu, si sa trace permet de le confirmer.

## À savoir
Un fichier est rattaché à une action quand il a été écrit pendant son exécution ; en cas de doute il apparaît seul. OpenClaw efface ses exécutions au bout d'environ une semaine : le QG les archive, la frise grandit donc avec le temps.

=== automatisations | Au quotidien | ⏰ | Les tâches programmées
Une automatisation lance un agent à heure fixe. Onglet **Automatisations** : un interrupteur active ou met en pause. Un gardien rebranche les tâches restées attachées à un ancien accès après une reconnexion.

=== rh | Au quotidien | 🧑‍💼 | Recruter, remplacer, retirer
Onglet **Ressources humaines** : tu parles au CEO de l'effectif, il propose, tu confirmes. Un retrait est réversible : les dossiers sont conservés.

=== livrables | Au quotidien | 📁 | Retrouver ce que les agents produisent
Onglet **Livrables** : vidéos, photos, audios et documents par pôle. Dans la fiche d'un agent, « Voir ses livrables ».

=== ventes | Au quotidien | 💼 | L'onglet Ventes
## Configurer
Dans **Paramètres → Ventes**, indique ton agent commercial et ton objectif mensuel. Les fichiers attendus sont décrits dans `examples/ventes/README.md`.

## Ce que tu vois
Objectif, tunnel réel contre objectif, simulateur, automatisations de l'agent, décisions en attente, mandats et rapport du matin. Rien n'est estimé : « — » quand la donnée manque.

## Le bouton Stop
Il crée un fichier drapeau. Il n'agit que sur les agents dont les consignes demandent de le vérifier : la règle à copier est affichée dans l'onglet.

=== it | Fiabilité | 🐞 | Le pôle IT et le rapport du vendredi
## Surveillance
Un programme sans IA contrôle les résultats toutes les cinq minutes. Une panne ouvre un ticket ; l'agent IT choisi dans Paramètres le traite. Quand le quota du moteur est atteint, le nouvel essai attend la réinitialisation annoncée.

## Le rapport
Le rapport PDF résume la semaine, les causes et la prévention. Le QG doit être lancé.

=== autorisations | Réglages et sécurité | 🔐 | Ce que les agents ont le droit de faire
Les agents sont instruits de ne rien publier, envoyer, engager ou dépenser sans ton accord. **Ce sont des consignes écrites, pas des verrous techniques** : vérifie les permissions de chaque agent dans OpenClaw et surveille les actions sensibles.

=== guide | Réglages et sécurité | 💡 | Le Guide : ce qu'il lit et où ça part
Le Guide est Claude Haiku, appelé par la commande `claude` de ta machine, **sans aucun outil** : il explique, il n'agit jamais. À chaque question, le QG lui envoie un dossier (articles, agents, consignes concernées, tâches, tickets, réunions), secrets masqués au mieux. Ces données partent donc chez Anthropic. Si tu ne le souhaites pas, lis seulement les articles.

=== depannage | Réglages et sécurité | 🆘 | Dépannage
## Le QG ne répond pas
Clique sur l'icône du Dock si tu l'as créée (`./make-dock-app.sh`), sinon lance `start.command`.

## Un affichage semble ancien
Recharge avec Cmd+Maj+R.

## Un agent « ne peut pas »
Ouvre une nouvelle conversation : un ancien fil peut répéter une ancienne limite.
