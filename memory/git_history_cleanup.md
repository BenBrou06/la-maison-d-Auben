# Procédure — effacer l'ancien mot de passe administrateur de l'historique GitHub (NON exécutée)

Dépôt : BenBrou06/la-maison-d-Auben (public) — 136 commits. Seul secret trouvé dans l'historique : l'e-mail et le mot de passe
administrateur de test (14 fichiers : 6 tests backend, 8 rapports test_reports/*.json). Aucune clé Stripe, JWT, MongoDB ou e-mail.

## Pré-requis
1. Le mot de passe a déjà été changé en Production (sinon la réécriture ne protège rien).
2. La version Preview nettoyée a été enregistrée sur GitHub (« Save to Github »), pour que `main` ne contienne plus la valeur.

## Étapes (à lancer par le propriétaire, sur son ordinateur)
1. `pip install git-filter-repo`
2. `git clone --mirror https://github.com/BenBrou06/la-maison-d-Auben.git && cd la-maison-d-Auben.git`
3. Créer `remplacements.txt` contenant une seule ligne : `ANCIEN_MOT_DE_PASSE==>[MOT DE PASSE RETIRÉ]`
   (taper la valeur localement, ne jamais l'envoyer par e-mail ou chat ; supprimer ce fichier après usage).
4. `git filter-repo --replace-text remplacements.txt`
5. Vérifier : `git log --all -S'ANCIEN_MOT_DE_PASSE' --oneline` doit être vide.
6. `git push --force --mirror origin`
7. Sur GitHub, fermer/supprimer les anciennes branches de PR et demander au support GitHub de purger les vues mises en cache
   des anciens commits (formulaire « Remove sensitive data »), car les anciens SHA restent consultables par lien direct.

## Conséquences
- Tous les SHA de commits changent : les liens vers d'anciens commits, PR et comparaisons cassent.
- Tout clone existant (vos ordinateurs, Emergent « Save to Github ») doit être recloné ; un ancien clone repoussé réintroduirait le secret.
- Les forks et copies déjà téléchargées gardent l'ancienne valeur : seule la rotation du mot de passe la rend inutile.
- Après la réécriture, refaire un « Save to Github » depuis Emergent peut nécessiter une reconnexion du dépôt.
