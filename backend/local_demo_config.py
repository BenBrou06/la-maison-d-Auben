import os
from urllib.parse import urlparse


LOCAL_DEMO_DATABASE = "auben_visual_audit"
LOCAL_DEMO_FRONTEND = "http://127.0.0.1:3000"
LOCAL_DEMO_MONGO = "mongodb://127.0.0.1:27017"

EXTERNAL_CREDENTIALS = (
    "STRIPE_SECRET_KEY",
    "STRIPE_PUBLISHABLE_KEY",
    "STRIPE_WEBHOOK_SECRET",
    "NEW_STRIPE_SECRET_KEY",
    "NEW_STRIPE_PUBLISHABLE_KEY",
    "NEW_STRIPE_WEBHOOK_SECRET",
    "STRIPE_ALLOW_LIVE",
    "EMERGENT_LLM_KEY",
    "EMERGENT_EMAIL_KEY",
    "RESEND_API_KEY",
    "EMAIL_FROM_ADDRESS",
    "INTEGRATION_PROXY_URL",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "ADMIN_EMAIL",
    "ADMIN_PASSWORD",
)


class LocalDemoConfigurationError(RuntimeError):
    pass


class LocalDemoIntegrationDisabled(RuntimeError):
    pass


def local_demo_enabled(env=None) -> bool:
    env = os.environ if env is None else env
    return env.get("AUBEN_LOCAL_DEMO_MODE", "").strip() == "1"


def validate_local_demo(env=None) -> bool:
    env = os.environ if env is None else env
    if not local_demo_enabled(env):
        return False

    if env.get("AUBEN_LOCAL_DEMO_RUNNER") != "1":
        raise LocalDemoConfigurationError("Lancez le backend local avec `python local_demo.py`.")

    mongo = urlparse((env.get("MONGO_URL") or "").strip())
    try:
        mongo_port = mongo.port
    except ValueError:
        mongo_port = None
    if (
        mongo.scheme != "mongodb"
        or mongo.hostname != "127.0.0.1"
        or mongo_port != 27017
        or mongo.username
        or mongo.password
        or mongo.path not in ("", "/")
        or mongo.query
        or mongo.fragment
    ):
        raise LocalDemoConfigurationError("Le mode démo exige MongoDB sur 127.0.0.1:27017, sans identifiants.")

    if env.get("DB_NAME") != LOCAL_DEMO_DATABASE:
        raise LocalDemoConfigurationError("Le mode démo exige la base locale dédiée auben_visual_audit.")

    if (env.get("PUBLIC_BASE_URL") or "").rstrip("/") != LOCAL_DEMO_FRONTEND:
        raise LocalDemoConfigurationError("PUBLIC_BASE_URL doit être http://127.0.0.1:3000 en mode démo.")

    if (env.get("CORS_ORIGINS") or "").strip() != LOCAL_DEMO_FRONTEND:
        raise LocalDemoConfigurationError("CORS_ORIGINS doit autoriser uniquement le frontend local.")

    if (env.get("STRIPE_MODE") or "").strip().lower() == "live":
        raise LocalDemoConfigurationError("Le mode Stripe live est interdit en mode démo local.")

    if any((env.get(key) or "").strip() for key in EXTERNAL_CREDENTIALS):
        raise LocalDemoConfigurationError(
            "Retirez les identifiants de services externes et d'administration de l'environnement local."
        )

    return True
