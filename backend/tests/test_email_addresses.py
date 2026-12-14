# Adresses affichées et adresses de réponse : aucun e-mail réel n'est envoyé.
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import contact_admin  # noqa: E402
import newsletter_admin  # noqa: E402

PRO = "contact@la-maison-dauben.com"


def test_newsletter_footer_shows_pro_address_and_legal_info():
    html = newsletter_admin.newsletter_html("Sujet", "Bonjour", "https://la-maison-dauben.com/newsletter/desinscription?t=x",
                                            consent_date="2026-11-04T10:00:00+00:00")
    assert PRO in html and "gmail" not in html.lower()
    for needed in ("SIRET 130 351 562 00017", "885 Chemin de la Sine, 06140 Vence", "Se désinscrire", "le 04/11/2026"):
        assert needed in html


def _capture(monkeypatch, owner):
    sent = []

    async def fake_deliver(**kw):
        sent.append(kw)
        return {"id": "simulated"}
    monkeypatch.setattr(contact_admin, "deliver", fake_deliver)
    monkeypatch.setenv("OWNER_EMAIL", owner)
    monkeypatch.setenv("EMAIL_REPLY_TO", PRO)
    return sent


def test_owner_notification_goes_to_owner_email(monkeypatch):
    sent = _capture(monkeypatch, PRO)
    m = {"id": "t1", "name": "Visiteur", "email": "visiteur@example.com", "subject": "Question", "message": "Bonjour",
         "created_at": "2026-12-14T10:00:00+00:00"}
    asyncio.run(contact_admin._deliver_job("owner_notification", m))
    assert sent[0]["to"] == PRO
    assert sent[0].get("reply_to") in (None, PRO)  # None = adresse de réponse par défaut (EMAIL_REPLY_TO)


def test_acknowledgement_reply_to_is_pro_address(monkeypatch):
    sent = _capture(monkeypatch, PRO)
    m = {"id": "t2", "name": "Visiteur", "email": "visiteur@example.com", "subject": "Question", "message": "Bonjour",
         "created_at": "2026-12-14T10:00:00+00:00"}
    asyncio.run(contact_admin._deliver_job("confirmation", m))
    assert sent[0]["to"] == "visiteur@example.com" and sent[0]["reply_to"] == PRO
