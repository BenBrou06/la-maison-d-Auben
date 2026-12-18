# Développement local

## Prérequis

- Node.js compatible avec CRA/CRACO et Yarn 1 ou npm.
- Python récent compatible avec FastAPI et les versions déclarées dans `backend/requirements.txt`.
- Accès à une base MongoDB de test.
- Variables Stripe test pour les parcours de paiement.
- Accès de test au stockage et aux e-mails lorsque les fonctionnalités concernées sont utilisées.

## Variables frontend

- `REACT_APP_BACKEND_URL` : URL publique du backend, sans suffixe `/api`.

Ne jamais placer de secret Stripe live, JWT, MongoDB ou e-mail dans `frontend/.env`.

## Variables backend principales

- `MONGO_URL`, `DB_NAME` : MongoDB.
- `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` : authentification.
- `STRIPE_MODE`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` : paiements.
- `PUBLIC_BASE_URL` : base publique HTTPS en production.
- `EMERGENT_LLM_KEY` : stockage objet Emergent.
- `EMERGENT_EMAIL_KEY`, `EMAIL_FROM_NAME`, `OWNER_EMAIL` : e-mails Emergent.
- `RESEND_API_KEY`, `EMAIL_FROM_ADDRESS`, `EMAIL_REPLY_TO` : alternative/option Resend.
- `CORS_ORIGINS` : origines autorisées.

Ne jamais documenter une vraie valeur secrète dans un fichier Markdown.

Voir [../PRODUCTION.md](../PRODUCTION.md) pour la séparation preview/live complète.

## Frontend

```bash
cd frontend
npm install
npm start
```

```bash
npm run build
npm test
```

Le build utilise CRACO. Les alias `@/` sont associés à `src/`.

## Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

L'application FastAPI est située dans `server.app`.

## Organisation du travail

Avant une modification :

1. lire la carte du dossier concerné ;
2. lire la règle métier correspondante ;
3. chercher les fonctions existantes au lieu de créer une seconde implémentation ;
4. distinguer seed, données existantes et migration ponctuelle ;
5. prévoir les tests ciblés avant modification.

## Conventions

- Python : FastAPI, Pydantic, fonctions asynchrones, données MongoDB en dictionnaires.
- React : JSX, composants fonctionnels, hooks, exports nommés ou défaut selon le rôle existant.
- API : ajouter les fonctions exportées dans `frontend/src/lib/api.js` plutôt que coder Axios dans chaque page.
- Mise à jour MongoDB partielle : utiliser `exclude_unset` ou des `$set` ciblés.
- i18n : conserver les libellés français, sans brancher une nouvelle couche i18n complexe sans besoin.
- SEO : utiliser `Seo`, ne pas dupliquer les balises dans les pages.
- Tests : identifier les `data-testid` existants avant d'en ajouter.

## Scripts sensibles

Les scripts de migration ou nettoyage peuvent modifier les données :

- ne pas les exécuter contre production sans demande explicite ;
- relire leur comportement ;
- faire une sauvegarde ou un environnement de test ;
- ne pas les convertir en routes publiques.

## Documentation

Lorsqu'une architecture ou une règle change, mettre à jour au minimum :

- `docs/ARCHITECTURE.md` pour un nouveau flux ou module ;
- `docs/BUSINESS-RULES.md` pour une règle produit/paiement/téléchargement ;
- `docs/BACKEND.md` ou `docs/FRONTEND.md` pour une responsabilité déplacée ;
- `PRODUCTION.md` pour une nouvelle dépendance ou variable ;
- `README.md` pour un changement de lancement global.
