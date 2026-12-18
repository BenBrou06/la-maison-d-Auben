# Frontend La Maison d'Auben

Application React du site public et du tableau d'administration de La Maison d'Auben.

## Rôle

Le frontend gère :

- les routes publiques et SEO ;
- la boutique, les fiches produits et les articles ;
- le lancement du paiement Stripe via l'API ;
- la confirmation de paiement et l'affichage du téléchargement ;
- l'inscription/désinscription newsletter ;
- la connexion administrateur et toutes les interfaces d'administration.

Documentation détaillée : [../docs/FRONTEND.md](../docs/FRONTEND.md) et [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md).

## Scripts

```bash
npm start       # serveur CRA/CRACO local
npm test        # tests frontend interactifs
npm run build   # build de production
```

Le fichier [src/App.js](src/App.js) est le registre central des routes. Les appels HTTP sont centralisés dans [src/lib/api.js](src/lib/api.js).

## Organisation

- `src/pages/` : pages publiques.
- `src/pages/admin/` : administration.
- `src/components/` : composants visuels réutilisables.
- `src/components/ui/` : composants d'interface Radix/shadcn.
- `src/lib/` : API, contenu, SEO et utilitaires.
- `src/content/` : schémas et contenus administrables.
- `src/constants/testIds/` : identifiants utilisés par les tests UI.
- `public/` : assets, robots, sitemap et métadonnées statiques.

## Variables

- `REACT_APP_BACKEND_URL` : URL de base du backend. Elle ne doit pas contenir `/api`.
- Ne jamais ajouter de secret, clé Stripe live ou mot de passe ici.

## Patterns importants

- React Router fournit les chemins français lisibles.
- TanStack Query assure le chargement et le cache des données.
- `useContent()` fusionne les valeurs administrables avec les valeurs par défaut du code.
- `Seo` centralise les métadonnées, canoniques et données structurées.
- `mediaUrl()` transforme un chemin de stockage en URL publique/API.
- Les composants d'administration suivent le pattern par onglet via `AdminDashboard`.
