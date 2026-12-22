# Architecture globale

## Vue d'ensemble

La Maison d'Auben est une application monopage React connectée à une API FastAPI. MongoDB contient les données métier et éditoriales. Stripe gère les paiements. Le stockage objet conserve les fichiers téléchargeables et certains médias. Les e-mails sont envoyés par une intégration Emergent ou par Resend.

```text
Navigateur React
    ├── React Router : pages publiques / admin
    ├── TanStack Query : chargement/caching des données
    └── Axios api.js : appels /api
              │
              ▼
API FastAPI (/api)
    ├── server.py : routes principales
    ├── routers spécialisés : newsletter, contenu, contact, avis, merchandising
    ├── auth.py : JWT administrateur
    ├── MongoDB Motor : produits, commandes, utilisateurs, articles, messages...
    ├── Stripe : Price, Checkout, webhook
    ├── Storage : fichiers Excel / images / vidéos
    └── Emailer : confirmations et notifications
```

## Frontend

`frontend/src/index.js` initialise React, ReactDOM et le `QueryClient`. `App.js` déclare toutes les routes et enveloppe les pages publiques dans `Layout`.

Les données sont récupérées via les fonctions exportées de `lib/api.js`. L'état d'administration repose également sur des appels API avec jeton Bearer stocké dans `localStorage`, sous `auben_admin_token`.

Le contenu éditorial utilise deux niveaux :

1. des valeurs par défaut définies côté frontend ou seedées côté backend ;
2. des valeurs persistées dans MongoDB et chargées par `useContent()` ou les panneaux d'administration.

## Backend

`server.py` construit l'application FastAPI, définit les modèles Pydantic principaux et expose les routes `/api`. Plusieurs fonctionnalités sont séparées en APIRouter spécialisés inclus ensuite dans l'application.

Les zones spécialisées sont :

- contenu et articles : `content_admin.py` ;
- newsletter : `newsletter_admin.py` ;
- contact : `contact_admin.py` ;
- avis/témoignages : `reviews.py` ;
- promotions/réassurance : `merch.py` ;
- renouvellement des liens : `download_renewal.py`.

## MongoDB

Les principales familles de données sont :

- paramètres, catégories, FAQ ;
- produits et fichiers associés ;
- commandes et transactions de paiement ;
- utilisateurs/admins ;
- newsletter, campagnes et consentements ;
- messages de contact ;
- articles et redirections de slug ;
- avis, invitations et témoignages ;
- promotions et éléments de confiance ;
- journaux de limitation et de traitement administratif.

Une granularité exacte des documents n'est pas entièrement centralisée dans des modèles Pydantic. Les opérations MongoDB dans les modules restent donc une référence importante.

## Paiement et livraison

Le backend vérifie que le produit possède un vrai fichier, un prix positif, une devise et une clé Lookup utilisable. Il crée ou réutilise un Stripe Price conforme puis une session Checkout Stripe.

À la confirmation :

1. Stripe appelle le webhook signé ;
2. le backend vérifie ou crée la commande de manière atomique ;
3. un token de téléchargement aléatoire est associé à la commande ;
4. les e-mails client et vendeur sont réclamés de façon idempotente ;
5. la page de succès interroge le statut si nécessaire.

Le webhook signé reste la livraison principale. Le polling frontend est un mécanisme de secours contrôlé par le backend.

## Sécurité

- JWT Bearer pour l'administration ;
- seul l'e-mail `ADMIN_EMAIL` est accepté comme administrateur actif ;
- validation Pydantic des entrées ;
- protections contre les données sensibles dans les e-mails ;
- rate limiting en mémoire par processus ;
- webhooks Stripe vérifiés par signature ;
- fichier payant jamais exposé via une URL objet publique ;
- URLs de retour construites à partir de `PUBLIC_BASE_URL`, jamais prises aveuglément depuis le client.

## Exécution

Au démarrage, FastAPI initialise les index MongoDB, seed les données si nécessaire, initialise le stockage, vérifie le catalogue Stripe et récupère certaines tâches interrompues.

Une instance unique est supposée pour le fonctionnement actuel du rate limiting in-memory. Une hausse du nombre de workers ou d'instances nécessiterait de déplacer ce garde-fou dans MongoDB ou Redis.

### Mode d'audit visuel local

`backend/local_demo.py` est un lanceur distinct de l'exécution standard. Il valide une connexion MongoDB loopback et la base `auben_visual_audit` avant d'importer l'application, puis lie FastAPI à `127.0.0.1:8765`. Dans ce mode, `local_demo_seed.py` n'insère que des données fictives, et le démarrage standard (seed réel, stockage, tâches d'e-mail et contrôle Stripe) est contourné. Un garde-fou HTTP bloque les écritures et les routes admin; les routes de paiement, commande et téléchargement sont indisponibles. Les adapters stockage et e-mail refusent également toute tentative de sortie réseau.
