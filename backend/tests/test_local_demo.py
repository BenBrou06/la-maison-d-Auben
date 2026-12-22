import asyncio

import pytest

import emailer
import storage
from local_demo_config import (
    LOCAL_DEMO_DATABASE,
    LOCAL_DEMO_FRONTEND,
    LOCAL_DEMO_MONGO,
    LocalDemoConfigurationError,
    LocalDemoIntegrationDisabled,
    validate_local_demo,
)
from local_demo_seed import DEMO_ARTICLES, DEMO_CATEGORIES, DEMO_FAQ, DEMO_PRODUCTS, DEMO_SETTINGS
from stripe_keys import select_stripe_keys


def local_env():
    return {
        "AUBEN_LOCAL_DEMO_MODE": "1",
        "AUBEN_LOCAL_DEMO_RUNNER": "1",
        "MONGO_URL": LOCAL_DEMO_MONGO,
        "DB_NAME": LOCAL_DEMO_DATABASE,
        "PUBLIC_BASE_URL": LOCAL_DEMO_FRONTEND,
        "CORS_ORIGINS": LOCAL_DEMO_FRONTEND,
        "STRIPE_MODE": "test",
    }


def test_local_demo_requires_loopback_and_dedicated_database():
    env = local_env()
    assert validate_local_demo(env) is True

    env.pop("AUBEN_LOCAL_DEMO_RUNNER")
    with pytest.raises(LocalDemoConfigurationError, match="local_demo.py"):
        validate_local_demo(env)

    env = local_env()
    env["MONGO_URL"] = "mongodb://example.invalid:27017"
    with pytest.raises(LocalDemoConfigurationError, match="127.0.0.1"):
        validate_local_demo(env)

    env = local_env()
    env["DB_NAME"] = "production"
    with pytest.raises(LocalDemoConfigurationError, match="base locale dédiée"):
        validate_local_demo(env)


def test_local_demo_refuses_external_credentials_without_echoing_them():
    env = local_env()
    env["STRIPE_SECRET_KEY"] = "sk_live_do_not_display"

    with pytest.raises(LocalDemoConfigurationError) as error:
        validate_local_demo(env)

    assert "sk_live_do_not_display" not in str(error.value)


def test_local_demo_stripe_configuration_is_disabled_and_preview_selection_is_unchanged():
    assert select_stripe_keys(local_env()) == {
        "environment": "local-demo",
        "secret": "",
        "publishable": "",
        "webhook": "",
        "source": "disabled",
    }

    preview = {
        "PUBLIC_BASE_URL": "https://auben-preview-shop.preview.emergentagent.com",
        "NEW_STRIPE_SECRET_KEY": "sk_test_local_regression",
        "NEW_STRIPE_PUBLISHABLE_KEY": "pk_test_local_regression",
        "NEW_STRIPE_WEBHOOK_SECRET": "whsec_local_regression",
    }
    assert select_stripe_keys(preview)["environment"] == "preview"
    assert select_stripe_keys(preview)["secret"] == "sk_test_local_regression"


def test_local_demo_storage_methods_never_make_http_requests(monkeypatch):
    monkeypatch.setenv("AUBEN_LOCAL_DEMO_MODE", "1")
    storage._storage_key = None

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(storage.requests, "post", lambda *args, **kwargs: pytest.fail("unexpected storage request"))
        patch.setattr(storage.requests, "put", lambda *args, **kwargs: pytest.fail("unexpected storage request"))
        patch.setattr(storage.requests, "get", lambda *args, **kwargs: pytest.fail("unexpected storage request"))
        patch.setattr(storage.requests, "delete", lambda *args, **kwargs: pytest.fail("unexpected storage request"))
        for operation in (
            lambda: storage.init_storage(),
            lambda: storage.put_object("demo/path", b"demo", "text/plain"),
            lambda: storage.get_object("demo/path"),
            lambda: storage.delete_object("demo/path"),
        ):
            with pytest.raises(LocalDemoIntegrationDisabled):
                operation()


def test_local_demo_email_sender_never_creates_http_client(monkeypatch):
    monkeypatch.setenv("AUBEN_LOCAL_DEMO_MODE", "1")

    def forbidden_client(*args, **kwargs):
        pytest.fail("unexpected email request")

    monkeypatch.setattr(emailer.httpx, "AsyncClient", forbidden_client)
    result = asyncio.run(emailer.send_email_result(
        to="demo@example.invalid",
        subject="Message de démonstration",
        html="<p>Contenu fictif.</p>",
    ))

    assert result["id"] is None
    assert result["kind"] == "refused_local"


def test_seed_data_is_fictional_and_has_no_orders_or_downloadable_files():
    assert DEMO_SETTINGS["demo"] is True
    assert all(item["demo"] for item in DEMO_CATEGORIES + DEMO_PRODUCTS + DEMO_ARTICLES + DEMO_FAQ)
    assert all(item["name"].startswith("DÉMO —") for item in DEMO_PRODUCTS)
    assert all(item["title"].startswith("DÉMO —") for item in DEMO_ARTICLES)
    assert all(item["status"] == "coming_soon" and item["price"] is None for item in DEMO_PRODUCTS)
    assert all("download_storage_path" not in item and "download_token" not in item for item in DEMO_PRODUCTS)
