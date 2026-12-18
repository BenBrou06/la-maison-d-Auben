---
description: "Use when modifying Python backend, FastAPI routes, MongoDB operations, Stripe checkout, webhooks, authentication or downloads."
applyTo:
  - "backend/**/*.py"
  - "tests/**/*.py"
---

# Backend Python

- Préserver les modèles Pydantic et les valeurs strictes/validées.
- Utiliser les dépendances FastAPI `Depends(get_current_admin)` pour les routes administrateur.
- Ne pas exposer les détails MongoDB, les stack traces ou les clés dans les réponses HTTP.
- Réutiliser `database.db`, `auth.py`, `product_rules.py`, `storage.py`, `emailer.py` et les modules spécialisés.
- Pour une mise à jour produit, préférer les champs explicitement fournis et `exclude_unset` afin de ne pas écraser les données éditoriales.
- Toute route Stripe doit vérifier le produit côté serveur, le montant réel, la lookup key et le consentement requis.
- Toute création de commande ou envoi d'e-mail doit rester rejouable/idempotente.
- Ne jamais construire un lien de téléchargement à partir d'une URL de stockage exposée directement.
- Conserver les garde-fous de montant, de signature webhook, de rate limiting et de validation de fichier.
- Pour les tests, lire `docs/TESTING.md` et ne jamais cibler la production.
