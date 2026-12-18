# Cartographie du backend

## Point d'entrée : `backend/server.py`

`server.py` est l'application FastAPI principale. Il contient :

- la configuration Stripe et les validations des clés ;
- les modèles Pydantic principaux ;
- les routes publiques : settings, catégories, produits, articles, FAQ, newsletter, contact ;
- les routes de paiement, webhook, statut et commandes ;
- les routes administrateur : login, produits, fichiers, commandes et uploads ;
- les routines de seed, démarrage et arrêt ;
- les middlewares de sécurité et gestion globale des erreurs.

## Routers spécialisés

| Module | Responsabilité | Dossiers frontend associés |
|---|---|---|
| `auth.py` | Hash, JWT, admin actif | `pages/admin/AdminLogin.jsx`, `AdminDashboard.jsx` |
| `product_rules.py` | Prix, devise, fichier réel, Lookup Stripe | boutique, fiche produit, produits admin |
| `merch.py` | Promotions, réassurance, médias vidéo | `PromotionEditor`, `TrustPanel` |
| `newsletter_admin.py` | Abonnés, campagnes, désinscriptions | `NewsletterPanel`, `newsletter/` |
| `content_admin.py` | Contenu, articles, FAQ, sitemap | `SitePagesPanel`, `ArticlesPanel`, `FaqPanel` |
| `contact_admin.py` | Files de contact, réponses, notifications | `MessagesPanel` |
| `reviews.py` | Invitations, avis, témoignages | `ReviewPage`, `TestimonialsAdmin` |
| `download_renewal.py` | Renouvellement et renvoi des liens | `OrdersPanel` |
| `emailer.py` | Rendu et envoi des e-mails | paiement, contact, commandes, newsletter |
| `storage.py` | Stockage objet Emergent | uploads admin, téléchargements |

## Collections et données principales

Les noms exacts sont visibles dans les modules MongoDB. Les familles principales sont :

- `settings`, `categories`, `faq` : configuration publique ;
- `products` : fiche produit, prix, statut, fichier, galerie et SEO ;
- `orders` : commande, acheteur, token de téléchargement et états d'e-mail ;
- `payment_transactions` : état du paiement Stripe ;
- `users` : authentification administrateur ;
- `newsletter` : abonnés, consentements et token de désinscription ;
- `articles` : ressources éditoriales et anciens slugs ;
- `contact_messages` : demandes de contact et travaux asynchrones ;
- `review_invites`, `testimonials` : avis et modération ;
- `promotions`, `reassurance` : informations commerciales.

## Authentification

`create_access_token()` produit un JWT HS256 valable 12 heures. `get_current_admin()` vérifie :

- la présence d'un Bearer token ;
- le type `access` ;
- l'expiration ;
- l'utilisateur MongoDB ;
- le rôle `admin` ;
- la correspondance avec `ADMIN_EMAIL` ;
- la date de changement de mot de passe via `sessions_valid_after`.

## Produits

`ProductUpdateInput` est volontairement partial : seuls les champs transmis sont appliqués via `exclude_unset`. Cette précaution évite d'effacer les descriptions ou fonctionnalités lors d'un PUT administratif.

Un produit est achetable quand :

- un fichier réel est enregistré ;
- le fichier n'est pas marqué comme placeholder ;
- le prix est positif ;
- la devise est valide ;
- une lookup key cohérente est disponible.

## Paiement

La session Stripe doit être créée avec des montants issus du backend. Le frontend envoie uniquement une lookup key et l'origine pour l'interface ; les URLs sensibles utilisent `PUBLIC_BASE_URL`.

La logique principale vérifie :

- l'unicité de la lookup key ;
- le consentement de renonciation ;
- un Stripe Price conforme ;
- le montant facturé par Stripe ;
- l'expiration des sessions incohérentes ;
- l'idempotence des transactions et commandes.

## Téléchargements

Le fichier réel n'est pas exposé directement. Le backend associe à la commande un token aléatoire, puis applique :

- une durée de validité ;
- une limite de téléchargements ;
- une vérification du paiement ;
- un état renouvelable pour l'administration.

Pour un produit ZIP, le backend peut personnaliser en mémoire le nom d'un classeur `.xlsx`
à partir du prénom conservé sur la commande. L'archive d'origine et le nom du ZIP téléchargé
restent inchangés ; si le classeur cible est absent ou ambigu, le ZIP original est renvoyé.

## E-mails

`emailer.py` fournit des fonctions de rendu et des garde-fous contre les liens dangereux, données sensibles et contenus de formulaire. Le fournisseur peut être Emergent ou Resend, selon les variables d'environnement.

Les envois transactionnels doivent rester rejouables et idempotents. Les états `pending`, `sending`, `sent`, `failed` ou `skipped` permettent de reprendre un traitement.

## Démarrage

Le hook de startup initialise notamment :

- les index de newsletter, commandes, avis et rate limiting ;
- les données seed ;
- le fichier Excel par défaut ;
- les anciens chemins d'images ;
- le catalogue Stripe ;
- les campagnes interrompues ;
- le worker de contact.

## Gestion des erreurs

Le handler global ne renvoie pas de stack trace ni de détail interne au navigateur. Les erreurs métier HTTP restent sous forme de `HTTPException` avec un message français compréhensible.
