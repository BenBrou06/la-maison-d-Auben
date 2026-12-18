# Backend La Maison d'Auben

API FastAPI du catalogue, des paiements, des téléchargements, de l'administration, des e-mails et du contenu éditorial.

## Point d'entrée

- `server.py` : application FastAPI, routes principales et démarrage.
- `database.py` : connexion MongoDB Motor.
- `requirements.txt` : dépendances Python.
- `pytest.ini` : configuration des tests.

## Modules

- `auth.py` : mots de passe, JWT et administrateur actif.
- `product_rules.py` : disponibilité, lookup Stripe, devise et achat possible.
- `merch.py` : promotions, réassurance et médias.
- `newsletter_admin.py` : abonnés et campagnes.
- `content_admin.py` : contenu, articles, FAQ et sitemap.
- `contact_admin.py` : messages et réponses.
- `reviews.py` : invitations et témoignages.
- `download_renewal.py` : renouvellement de liens.
- `emailer.py` : e-mails et validation anti-abus.
- `storage.py` : stockage objet.
- `seed_data.py` : données initiales.

## Lancement

```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

## Documentation

- [API et modules](../docs/BACKEND.md)
- [Architecture](../docs/ARCHITECTURE.md)
- [Règles métier](../docs/BUSINESS-RULES.md)
- [Tests](../docs/TESTING.md)
- [Production](../PRODUCTION.md)
