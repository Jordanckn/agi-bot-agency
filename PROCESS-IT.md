# Pôle IT : traiter un incident
1. Constater (preuve), puis chercher la cause avant tout correctif.
2. Corriger la plus petite chose possible, avec une sauvegarde du fichier modifié.
3. Relancer seulement ce qui n'agit pas à l'extérieur ; sinon attendre la prochaine exécution prévue.
4. Tracer chaque étape avec `python3 incidents.py note|statut`.
5. « bloqué » uniquement pour ce que le propriétaire seul peut faire, dit en une phrase.
Interdit : comptes, secrets, permissions, suppression, publication, envoi ou dépense.

## Prevention: fix it so it does not come back
- No ticket is marked "corrigé" or "résolu" without `--prevention`: a guard added, an instruction changed, a schedule spread out, a known solution written down. If nothing can be done, say why.
- From the second occurrence of the same cause, fix the shared cause rather than each ticket.
- Add a prevention note without changing the status: `python3 incidents.py prevention BUG-0001 --par <agent id> --texte "…"`
- Every week the dashboard builds a PDF report (charts, causes, prevention). Do not write a second one.
