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

### Démo visuelle locale isolée (Windows)

Le parcours standard ci-dessus utilise les intégrations configurées pour l'environnement de déploiement. Pour l'audit visuel local, utiliser exclusivement le lanceur isolé :

1. Installer MongoDB localement et le laisser lié à `127.0.0.1:27017`.
2. Créer le venv puis installer les dépendances publiques disponibles depuis `requirements.txt` :

   ```powershell
   py -3.12 -m venv .venv
   $requirementsFile = Join-Path $env:TEMP ("auben-requirements-" + [guid]::NewGuid().ToString("N") + ".txt")
   try {
     Get-Content requirements.txt |
       Where-Object { $_ -notmatch '^emergentintegrations==0\.2\.0$' } |
       Set-Content -Path $requirementsFile -Encoding utf8
     .\.venv\Scripts\python.exe -m pip install -r $requirementsFile
   }
   finally {
     if (Test-Path -LiteralPath $requirementsFile) {
       Remove-Item -LiteralPath $requirementsFile
     }
   }
   ```

   `emergentintegrations==0.2.0` est privé et n'est importé par aucun module backend ; cette commande l'omet uniquement pour le venv local, sans modifier `requirements.txt`. Pour un environnement complet, utiliser l'index privé autorisé.
3. Copier `.env.example` vers `.env` (fichier local ignoré par Git) et conserver uniquement les valeurs de démonstration documentées.
4. Depuis `backend`, lancer :

   ```powershell
   .\.venv\Scripts\python.exe local_demo.py
   ```

Le lanceur force `127.0.0.1:8765`, utilise uniquement MongoDB `127.0.0.1:27017` et la base `auben_visual_audit`, et refuse les autres hôtes, bases, modes Stripe Live ou identifiants externes. Le frontend doit être lancé avec `REACT_APP_BACKEND_URL=http://127.0.0.1:8765` (par exemple dans un `frontend/.env.local` ignoré par Git).

Ce mode est en lecture seule : les données de démonstration fictives sont insérées seulement si elles n'existent pas déjà; elles ne contiennent ni commandes, ni comptes, ni jetons ou fichiers téléchargeables. Les routes d'écriture, l'API admin, Stripe, les e-mails et le stockage objet sont désactivés. Les images de démo proviennent des assets locaux du frontend. Ne pas utiliser `uvicorn server:app` avec ces variables : seul `local_demo.py` valide la configuration avant l'import du backend.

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
