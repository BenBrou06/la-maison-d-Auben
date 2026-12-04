# Identifiants admin des tests : lus dans l'environnement ou backend/.env, jamais écrits dans le dépôt.
import os

from dotenv import dotenv_values

_ENV = {**dotenv_values(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")), **os.environ}


def admin_creds() -> dict:
    return {"email": _ENV["ADMIN_EMAIL"], "password": _ENV["ADMIN_PASSWORD"]}
