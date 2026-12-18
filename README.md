# La Maison d'Auben

Application e-commerce française pour la vente de produits numériques, notamment des outils Excel et Google Sheets destinés à mieux organiser son quotidien.

## Présentation

La Maison d'Auben propose aujourd'hui un premier produit disponible, « Budget mensuel », ainsi que des fiches « bientôt disponibles » pilotées par les données. Le produit est vendu via Stripe puis livré à l'acheteur par un lien temporaire et un e-mail de confirmation.

Le site comprend aussi :

- une boutique avec recherche, catégories et tri ;
- des fiches produits riches et configurables ;
- des articles/ressources, une FAQ et des pages légales ;
- une newsletter avec consentement ;
- des avis/témoignages ;
- un tableau d'administration ;
- le suivi des commandes et le renvoi des liens de téléchargement ;
- des protections RGPD, Stripe, sécurité et téléchargement.

## Architecture

- `frontend/` : application React 19, CRA/CRACO, Tailwind CSS et composants Radix/shadcn.
- `backend/` : API Python FastAPI, MongoDB Motor, Stripe, stockage objet et e-mails.
- `memory/` : PRD, historique documentaire et éléments de production.
- `docs/` : cartographie, architecture, règles métier et conventions de développement.
- `backend/tests/` : tests backend Pytest.
- `test_reports/` : rapports de tests générés.

Les schémas détaillés sont disponibles dans :

- [Cartographie du dépôt](docs/FOLDER-MAP.md)
- [Architecture globale](docs/ARCHITECTURE.md)
- [Fonctionnement frontend](docs/FRONTEND.md)
- [API et backend](docs/BACKEND.md)
- [Logique métier](docs/BUSINESS-RULES.md)
- [Environnement et lancement](docs/DEVELOPMENT.md)
- [Tests](docs/TESTING.md)
- [Préparation production](PRODUCTION.md)

## Stack

**Frontend** : React, React Router, TanStack Query, Axios, Tailwind CSS, Radix UI, Framer Motion, Lucide.

**Backend** : FastAPI, Pydantic, Motor/MongoDB, PyJWT, bcrypt, Stripe, Pytest, stockage objet Emergent et e-mail Emergent/Resend.

## Lancement rapide

La commande exacte dépend des variables d'environnement et de l'hébergement, mais l'organisation locale est la suivante.

### Frontend

Depuis `frontend/` :

```bash
npm install
npm start
```

Alternatives compatibles avec le gestionnaire déjà configuré : Yarn 1.

Le frontend attend notamment `REACT_APP_BACKEND_URL`.

### Backend

Depuis `backend/` :

```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

Le backend attend notamment MongoDB, JWT, Stripe, stockage, e-mail et les URL publiques nécessaires. Ne pas démarrer en production sans avoir vérifié les variables décrites dans [PRODUCTION.md](PRODUCTION.md).

## Prérequis importants

- Ne jamais placer de secret dans le frontend ou dans Git.
- Toujours séparer les clés Stripe `test` et `live`.
- Ne jamais tester les mécanismes sensibles directement contre la production.
- Préserver l'idempotence des commandes, e-mails et webhooks.
- Les liens de téléchargement ne doivent jamais être remplacés par une URL directe vers le stockage objet.

## Documentation pour les agents

Les règles permanentes du projet se trouvent dans [.github/copilot-instructions.md](.github/copilot-instructions.md). Les instructions spécifiques sont dans [.github/instructions/](.github/instructions/).
