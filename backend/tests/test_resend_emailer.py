# Envoi via Resend : tout passe par un faux transport HTTP, aucun e-mail réel n'est envoyé.
import asyncio
import json
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import emailer  # noqa: E402


def _patch(monkeypatch, handler):
    calls = []

    def recorder(request):
        calls.append(request)
        return handler(request, len(calls))
    real = httpx.AsyncClient
    monkeypatch.setattr(emailer.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(recorder), **kw))
    monkeypatch.setattr(emailer, "RESEND_API_KEY", "re_faux_pour_test")
    monkeypatch.setattr(emailer, "EMAIL_FROM_ADDRESS", "contact@la-maison-dauben.com")
    monkeypatch.setattr(emailer, "EMAIL_FROM_NAME", "La Maison d'Auben")
    monkeypatch.setattr(emailer, "EMAIL_REPLY_TO", "contact@la-maison-dauben.com")
    real_sleep = asyncio.sleep

    async def no_wait(_):
        await real_sleep(0)
    monkeypatch.setattr(emailer.asyncio, "sleep", no_wait)
    return calls


def send(**kw):
    base = {"to": "client@example.com", "subject": "Sujet", "html": "<p>Bonjour</p>"}
    return asyncio.run(emailer.send_email_result(**{**base, **kw}))


def test_payload_identity_and_reply_to(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(200, json={"id": "em_1"}))
    assert send() == {"id": "em_1"}
    req = calls[0]
    body = json.loads(req.content)
    assert str(req.url) == "https://api.resend.com/emails"
    assert req.headers["authorization"] == "Bearer re_faux_pour_test"
    assert body["from"] == "La Maison d'Auben <contact@la-maison-dauben.com>"
    assert body["to"] == ["client@example.com"] and body["html"] == "<p>Bonjour</p>"
    assert body["reply_to"] == "contact@la-maison-dauben.com"
    assert "idempotency-key" not in req.headers


def test_explicit_reply_to_and_idempotency(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(200, json={"id": "em_2"}))
    send(reply_to="visiteur@example.com", idempotency_key="contact-42-ack")
    assert json.loads(calls[0].content)["reply_to"] == "visiteur@example.com"
    assert calls[0].headers["idempotency-key"] == "contact-42-ack"


def test_rate_limit_retried_once(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(429, headers={"retry-after": "1"}, json={"message": "Too many"})
                   if n == 1 else httpx.Response(200, json={"id": "em_3"}))
    assert send() == {"id": "em_3"} and len(calls) == 2


def test_rate_limit_persisting_is_temporary(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(429, json={"message": "Too many"}))
    r = send()
    assert r["kind"] == "temporary" and len(calls) == 2


@pytest.mark.parametrize("code,kind", [(401, "refused"), (403, "refused"), (422, "refused"), (500, "temporary"), (503, "temporary")])
def test_http_errors_classified(monkeypatch, code, kind):
    _patch(monkeypatch, lambda r, n: httpx.Response(code, json={"message": "erreur"}))
    r = send()
    assert r["id"] is None and r["kind"] == kind


def test_network_error_is_temporary_and_key_never_logged(monkeypatch, caplog):
    def boom(r, n):
        raise httpx.ConnectTimeout("délai dépassé")
    _patch(monkeypatch, boom)
    r = send()
    assert r == {"id": None, "kind": "temporary", "error": "ConnectTimeout"}
    assert "re_faux_pour_test" not in caplog.text


def test_safety_filter_still_blocks_before_sending(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(200, json={"id": "x"}))
    r = send(html='<p>Lien <a href="http://exemple.fr">ici</a></p>')
    assert r["kind"] == "refused_local" and not calls


def test_missing_sender_address_refused(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(200, json={"id": "x"}))
    monkeypatch.setattr(emailer, "EMAIL_FROM_ADDRESS", None)
    assert send()["kind"] == "refused" and not calls


def test_send_email_wrapper_returns_id(monkeypatch):
    _patch(monkeypatch, lambda r, n: httpx.Response(200, json={"id": "em_9"}))
    assert asyncio.run(emailer.send_email(to="client@example.com", subject="S", html="<p>x</p>")) == "em_9"


def test_without_resend_key_emergent_path_unchanged(monkeypatch):
    calls = _patch(monkeypatch, lambda r, n: httpx.Response(202, json={"id": "emg_1"}))
    monkeypatch.setattr(emailer, "RESEND_API_KEY", None)
    monkeypatch.setattr(emailer, "EMAIL_KEY", "cle_emergent_factice")
    assert send() == {"id": "emg_1"}
    assert str(calls[0].url).startswith(emailer.EMAIL_BASE_URL)
    assert emailer.email_provider() == "emergent"
