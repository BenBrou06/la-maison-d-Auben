---
description: "Use when modifying React pages, components, Tailwind styles, React Query, API calls or frontend administration."
applyTo:
  - "frontend/src/**/*.js"
  - "frontend/src/**/*.jsx"
---

# Frontend React

- Centraliser les appels HTTP dans `frontend/src/lib/api.js`.
- Conserver React Router et les routes françaises décrites dans `frontend/src/App.js`.
- Utiliser TanStack Query pour les données chargées depuis l'API.
- Utiliser `useContent()` pour les contenus éditoriaux administrables.
- Utiliser `Seo` pour les métadonnées publiques plutôt que modifier plusieurs zones HTML.
- Ne jamais afficher ou envoyer un prix comme preuve du montant payé : le montant réel est validé côté backend/Stripe.
- Préserver le consentement de renonciation avant tout lancement Checkout.
- Préserver les états noindex des pages paiement, téléchargement, administration et 404.
- Ne jamais ajouter de secret dans le frontend ou dans `REACT_APP_*`.
- Préserver les composants Radix/Tailwind existants et les identifiants `data-testid` lorsqu'ils participent aux tests.
