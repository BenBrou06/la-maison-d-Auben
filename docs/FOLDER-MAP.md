# Cartographie des dossiers importants

Cette carte décrit la responsabilité de chaque zone structurante du dépôt. Elle sert de point d'entrée avant une modification ou une exploration détaillée.

## Racine

- `README.md` : vue d'ensemble, lancement rapide et liens vers la documentation.
- `PRODUCTION.md` : procédure de mise en production, secrets, Stripe, e-mails, stockage et exploitation.
- `memory/` : cahier des charges, historique opérationnel et dossiers temporaires documentaires.
- `docs/` : documentation maintenable du projet.
- `frontend/` : application utilisateur et administration.
- `backend/` : API, métier, stockage, paiements et e-mails.
- `test_reports/` : résultats XML/JSON générés par les tests.
- `.github/` : instructions Copilot et instructions spécifiques.

## `frontend/`

### `frontend/src/pages/`
Pages attachées aux routes déclarées dans `App.js`.

- pages publiques : accueil, boutique, produit, articles, contact, FAQ, légales, avis, paiement et téléchargement ;
- `pages/admin/` : authentification et tableau d'administration ;
- `pages/admin/newsletter/` : rédaction, destinataires et historique ;
- `pages/admin/product/` : médias, promotions et champs produits avancés ;
- `pages/admin/site/` : pages éditables, articles et FAQ administrables.

Ces fichiers orchestrent les écrans. La logique d'appel HTTP doit rester dans `lib/api.js` autant que possible.

### `frontend/src/components/`
Composants réutilisables : layout, en-tête, pied de page, SEO, médias, prix, témoignages, formulaires et consentement.

`components/ui/` contient la bibliothèque d'interface bâtie autour de Radix UI et Tailwind.

### `frontend/src/lib/`

- `api.js` : couche unique vers `/api`, token JWT administrateur et URLs média ;
- `content.js` : fusion du contenu distant administrable avec les valeurs par défaut ;
- `i18n.js` : libellés et formatage localisés ;
- `site.js` : URL/site et consentement ;
- `utils.js` : petites fonctions communes.

### `frontend/src/content/`
Définitions des valeurs par défaut et des labels éditoriaux utilisées par les pages et le panneau d'administration.

### `frontend/public/`
Images, polices locales, favicon, `robots.txt`, `sitemap.xml`, pages techniques et fichiers de vérification Google.

## `backend/`

### Point d'entrée et données

- `server.py` : création FastAPI, modèles principaux, routes publiques, checkout, webhook, commandes, fichiers et nombreuses routes admin.
- `database.py` : connexion Motor à MongoDB via `MONGO_URL` et `DB_NAME`.
- `seed_data.py` : initialisation des catégories, produits, contenus et fichier Excel par défaut.
- `auth.py` : mots de passe bcrypt, JWT et résolution de l'administrateur courant.

### Domaine et intégrations

- `product_rules.py` : achats possibles, lookup Stripe, devise et références de produit.
- `merch.py` : promotions, réassurance et médias vidéo.
- `newsletter_admin.py` : abonnés, campagnes et désinscriptions administratives.
- `content_admin.py` : pages éditables, articles, FAQ et sitemap.
- `contact_admin.py` : messages de contact et traitement asynchrone.
- `reviews.py` : invitations, avis, témoignages et modération.
- `download_renewal.py` : renouvellement et renvoi des liens de téléchargement.
- `emailer.py` : templates, sécurité du contenu HTML et fournisseur e-mail.
- `storage.py` : accès au stockage objet Emergent.
- `stripe_keys.py` : choix cohérent des clés Stripe selon l'environnement.
- `request_guard.py` : garde-fou HTTP et en-têtes/sécurité applicative.
- `order_guard.py` : blocage de suppression des commandes encore protégées.

### Utilitaires opérationnels

Les scripts `cleanup_test_data.py`, `backfill_product_refs.py`, `migrate_coming_soon.py` et `update_default_file.py` sont des opérations ponctuelles ou de migration, à exécuter uniquement lorsqu'une documentation ou une demande explicite le nécessite.

## `backend/tests/`

Tests fonctionnels et de sécurité couvrant notamment :

- produits, prix et disponibilité ;
- checkout et webhooks ;
- téléchargement ;
- administration ;
- newsletter, contact et avis ;
- contenu, RGPD et conformité ;
- uploads, garde-fous et origine des requêtes.

Ne pas les confondre avec les scripts UI dans `tests/` à la racine.

## `tests/`

Petite zone racine contenant des scripts de préparation de scénarios UI ou de données de test.

## `memory/`

Historique de conception et d'exploitation. Voir [memory/PRD.md](../memory/PRD.md) pour le cahier des charges et [../PRODUCTION.md](../PRODUCTION.md) pour l'exploitation.

## `test_reports/`

Résultats JUnit/XML produits par les campagnes de tests. Ces fichiers sont des artefacts, pas une source de vérité documentaire.
