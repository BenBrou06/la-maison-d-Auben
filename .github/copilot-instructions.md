# Instructions Copilot — La Maison d'Auben

## Toujours respecter

- Ce dépôt contient un site e-commerce réel. Ne jamais exposer ou modifier les secrets, mots de passe, clés Stripe, clés MongoDB ou clés e-mail.
- Ne jamais tester contre la production : utiliser Preview, des mocks ou une base isolée.
- Préserver les règles Stripe : le montant payé vient du backend, jamais du frontend ou d'un champ client.
- Préserver l'idempotence des commandes, téléchargements et e-mails.
- Préserver les consentements newsletter et de renonciation au droit de rétractation.
- Ne jamais remplacer un téléchargement sécurisé par une URL publique directe vers le stockage objet.
- Ne pas faire de refactorisation large ou non demandée.

## Utilisation de Stripe MCP

- Utiliser exclusivement un contexte Stripe Test (`livemode=false`) pour tout développement ou test.
- Les contextes Stripe Live sont strictement réservés aux diagnostics et analyses en lecture seule. Ne jamais y créer, modifier ou supprimer de ressource, ni lancer d'opération financière.
- Avant toute interaction Stripe, vérifier le contexte et son mode avec l'outil de liste des comptes; ne jamais supposer qu'un contexte Test est sélectionné.
- Ne jamais modifier les autorisations OAuth ni la configuration MCP. Respecter les permissions réellement accordées et signaler toute impossibilité de confirmer leur portée.
- Ne jamais exposer de secrets Stripe dans les fichiers, journaux ou rapports.

## Documentation de référence

- Vue générale : `README.md`
- Architecture : `docs/ARCHITECTURE.md`
- Frontend : `docs/FRONTEND.md`
- Backend : `docs/BACKEND.md`
- Règles métier : `docs/BUSINESS-RULES.md`
- Développement : `docs/DEVELOPMENT.md`
- Tests : `docs/TESTING.md`
- Production : `PRODUCTION.md`
- Carte des dossiers : `docs/FOLDER-MAP.md`

## Architecture

- Les appels HTTP frontend doivent passer par `frontend/src/lib/api.js` autant que possible.
- Les routes React publiques sont déclarées dans `frontend/src/App.js`.
- Le backend principal est FastAPI dans `backend/server.py` ; les domaines spécialisés possèdent des routers propres.
- MongoDB est accessible via le module `backend/database.py`.
- Les règles d'achat appartiennent à `backend/product_rules.py`.
- Toute nouvelle valeur de produit issue du backend doit être vérifiée côté serveur avant checkout.

## Modifications produit/paiement

Avant de modifier un produit, un prix, un checkout ou un téléchargement :

1. lire `docs/BUSINESS-RULES.md` ;
2. vérifier les fonctions déjà existantes dans `product_rules.py`, `server.py`, `merch.py` et `download_renewal.py` ;
3. vérifier les tests associés sous `backend/tests/` ;
4. éviter les mises à jour de produits non partielles qui pourraient effacer les champs éditoriaux.

## Administration

- Utiliser les routes `/api/admin/...` existantes.
- Préserver le JWT Bearer et `is_active_admin`.
- Ne pas élargir silencieusement les permissions ou ajouter un second rôle administrateur.
- Préserver les confirmations de suppression sensibles.

## Tests

- Lancer le test le plus petit couvrant la modification.
- Ne pas lancer un test contre la production.
- Pour les fichiers backend, suivre `backend/pytest.ini` : éviter les conflits de base preview avec `-n 2`.
- Tester les webhooks, paiements et téléchargements uniquement avec les environnements test et données isolées.
- Un changement documentation seul ne nécessite pas de build ou test sauf demande explicite.

## Documentation

Lorsqu'une nouvelle zone structurante ou règle apparaît, mettre à jour la cartographie correspondante dans `docs/` plutôt que seulement un commentaire local. Ne pas dupliquer les secrets ni les données réelles de production dans les fichiers Markdown.

## Règles d'utilisation des outils et MCP

1. **Ne jamais inventer le nom d'un outil, d'une fonction ou d'un serveur MCP.**
2. **Utiliser uniquement les outils réellement disponibles dans Copilot.**
3. **Vérifier le schéma de chaque outil avant son utilisation.**
4. **Fournir tous les paramètres obligatoires, sans exception.**
5. **Pour GitHub MCP, utiliser systématiquement `owner: BenBrou06` et `repo: la-maison-d-Auben`.**
6. **Ne jamais utiliser un outil web pour lire un fichier local.**
7. **Utiliser les outils de fichiers appropriés pour explorer et lire le projet.**
8. **Avant toute commande Git, vérifier le répertoire courant avec `Get-Location` et la racine du dépôt avec `git rev-parse --show-toplevel`.**
9. **En cas d'échec d'un outil, analyser l'erreur avant de réessayer.**
10. **Ne jamais prétendre qu'une opération a réussi si elle a échoué.**

## Utilisation de Git et du terminal

- `git` est un programme de gestion de versions, pas un outil MCP ni un outil d'exécution de commandes.
- Les commandes PowerShell (`Get-Location`, `Get-ChildItem`, etc.) doivent être exécutées avec le véritable outil de terminal disponible dans Copilot.
- Les commandes Git (`git status`, `git log`, `git rev-parse`, etc.) doivent également être exécutées dans ce terminal.
- Les outils GitHub MCP servent aux opérations GitHub distantes : commits, branches, fichiers, pull requests, etc.

## Gestion de la progression des analyses longues

Tous les agents doivent utiliser le fichier `.copilot/ANALYSE_PROGRESS.md` pour sauvegarder leur état d'avancement lors des analyses longues. Ce fichier doit être vidé à la fin de chaque analyse terminée.
