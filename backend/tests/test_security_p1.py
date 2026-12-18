# Tests P1-01 / P1-02 (rapport Emergent du 02/12/2026) — base MongoDB ISOLÉE (supprimée à la fin), Stripe et
# stockage simulés : aucune donnée Preview/Production, aucun appel Stripe ni e-mail réel.
import asyncio
import hashlib
import io
import os
import sys
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS

TEST_DB = f"auben_security_tests_{uuid.uuid4().hex[:8]}"
os.environ["DB_NAME"] = TEST_DB
os.environ["ADMIN_EMAIL"] = "sec@example.com"  # compte admin actif des tests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx  # noqa: E402
import pytest  # noqa: E402
import stripe  # noqa: E402

import contact_admin  # noqa: E402
import merch  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from database import client, db  # noqa: E402
from request_guard import RequestGuard  # noqa: E402

assert db.name == TEST_DB and TEST_DB.startswith("auben_security_tests_")  # base jetable propre aux tests


@pytest.fixture(scope="module")
def lp():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.run_until_complete(client.drop_database(TEST_DB))
    loop.close()


def run(loop, coro):
    return loop.run_until_complete(coro)


def ip_headers(ip):
    return {"x-forwarded-for": f"{ip}, 172.70.0.1, 10.0.0.1"}


async def call(method, path, headers=None, **kw):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t") as c:
        return await c.request(method, path, headers=headers or {}, **kw)


def make_test_zip(entries, comment=b"test archive"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.comment = comment
        for path, contents in entries:
            archive.writestr(path, contents)
    return buffer.getvalue()


def read_test_zip(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return archive.namelist(), {name: archive.read(name) for name in archive.namelist()}, archive.comment


def create_download(loop, slug, token, filename, customer_name=None, *, expires_at=None, count=0, limit=25):
    path = f"test-downloads/{slug}"
    product = {
        "slug": slug,
        "download_storage_path": path,
        "download_filename": filename,
    }
    order = {
        "id": str(uuid.uuid4()),
        "session_id": f"download-test-{uuid.uuid4().hex}",
        "download_token": token,
        "product_slug": slug,
        "download_expires_at": (expires_at or datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "download_count": count,
        "download_limit": limit,
    }
    if customer_name is not None:
        order["customer_name"] = customer_name
    run(loop, db.products.update_one({"slug": slug}, {"$set": product}, upsert=True))
    run(loop, db.orders.insert_one(order))
    return path


@pytest.fixture(scope="module")
def admin_headers(lp):
    uid = str(uuid.uuid4())
    run(lp, db.users.insert_one({"id": uid, "email": "sec@example.com", "role": "admin"}))
    run(lp, db.orders.create_index("session_id", unique=True))
    return {"Authorization": "Bearer " + create_access_token(uid, "sec@example.com")}


@pytest.fixture
def sent(monkeypatch):
    """Capture des e-mails de contact (vrai filtre de sécurité, envoi simulé)."""
    out = []
    monkeypatch.setattr(contact_admin, "DRY_RUN", False)

    async def fake_send(*, to, subject, html, reply_to=None, contextual=False, idempotency_key=None):
        try:
            server_emailer._assert_safe_email(subject, html, contextual=contextual)
        except ValueError as e:
            out.append({"to": to, "html": html, "refused": str(e)})
            return {"id": None, "kind": "refused_local", "error": str(e)}
        out.append({"to": to, "html": html})
        return {"id": "fake-" + uuid.uuid4().hex[:6]}
    monkeypatch.setattr(contact_admin, "send_email_result", fake_send)
    monkeypatch.setenv("OWNER_EMAIL", "owner@example.com")
    return out


import emailer as server_emailer  # noqa: E402


def contact(loop, ip, **fields):
    body = {"name": "Alice", "email": "alice@example.com", "subject": "Question", "message": "Bonjour, une question."}
    body.update(fields)
    r = run(loop, call("POST", "/api/contact", headers=ip_headers(ip), json=body))
    run(loop, asyncio.sleep(0.3))  # laisse la tâche d'envoi en arrière-plan se terminer
    return r


def stored(loop, email):
    return run(loop, db.contact_messages.find({"email": email}, {"_id": 0}).sort("created_at", 1).to_list(50))


# ---------------------------------------------------------------- P1-01 : contact
def test_confirmation_contains_no_visitor_text(lp, admin_headers, sent):
    r = contact(lp, "9.0.0.1", email="c1@example.com", name="<b>Gagnant</b> Visitez notre site",
                subject="<a href='https://x.example'>Promo</a>", message="Message libre très précis 12345")
    assert r.status_code == 200
    conf = next(e for e in sent if e["to"] == "c1@example.com")
    for s in ("Gagnant", "Visitez", "Promo", "x.example", "12345", "Alice"):
        assert s not in conf["html"]
    owner = next(e for e in sent if e["to"] == "owner@example.com")
    assert "&lt;b&gt;Gagnant&lt;/b&gt;" in owner["html"] and "12345" in owner["html"]  # HTML échappé, contenu complet
    m = stored(lp, "c1@example.com")[0]
    assert m["name"].startswith("<b>Gagnant") and m["confirmation"]["status"] == "sent"
    assert m["owner_notification"]["status"] == "sent"


def test_plain_text_urls_filtered_for_owner_but_message_kept(lp, admin_headers, sent):
    contact(lp, "9.0.0.2", email="c2@example.com", message="Voir http://evil.example/login et www.bit.ly/x")
    refused = [e for e in sent if e["to"] == "owner@example.com" and e.get("refused")]
    assert refused and "G3" in refused[0]["refused"]
    m = stored(lp, "c2@example.com")[0]
    assert m["owner_notification"]["status"] == "sent" and m["owner_notification"]["content_omitted"] is True
    assert "evil.example" in m["message"]  # consultable intégralement dans l'administration
    conf = next(e for e in sent if e["to"] == "c2@example.com")
    assert "evil" not in conf["html"] and not conf.get("refused")
    r = run(lp, call("GET", "/api/admin/messages", headers=admin_headers))
    assert any(x["email"] == "c2@example.com" and "evil.example" in x["message"] for x in r.json())


def test_sensitive_request_filtered(lp, admin_headers, sent):
    contact(lp, "9.0.0.3", email="c3@example.com", message="Envoyez-nous votre mot de passe et votre code reçu par SMS")
    m = stored(lp, "c3@example.com")[0]
    assert m["owner_notification"]["content_omitted"] is True and m["confirmation"]["status"] == "sent"


def test_one_confirmation_per_recipient_and_limit(lp, admin_headers, sent):
    codes = [contact(lp, f"9.1.0.{i}", email="victim@example.com", message=f"texte différent {i}").status_code
             for i in range(6)]
    assert codes[:5] == [200] * 5 and codes[5] == 429  # 5 / 24 h par destinataire, même avec IP et contenu différents
    msgs = stored(lp, "victim@example.com")
    assert len(msgs) == 5
    assert [m["confirmation"]["status"] for m in msgs] == ["sent", "skipped", "skipped", "skipped", "skipped"]
    assert sum(1 for e in sent if e["to"] == "victim@example.com") == 1
    assert all(m["owner_notification"]["status"] == "sent" for m in msgs)


def test_ip_limit_persistent(lp, admin_headers, sent):
    codes = [contact(lp, "9.2.0.1", email=f"ip{i}@example.com").status_code for i in range(6)]
    assert codes == [200] * 5 + [429]
    assert run(lp, db.rate_hits.count_documents({"bucket": "contact"})) >= 5  # conservé en base


def test_honeypot_kept_without_confirmation(lp, admin_headers, sent):
    assert contact(lp, "9.3.0.1", email="bot@example.com", zx_ctrl="https://spam.example").status_code == 200
    m = stored(lp, "bot@example.com")[0]
    assert m["suspect"] is True and m["confirmation"] == {**m["confirmation"], "status": "skipped", "reason": "suspect"}
    assert not any(e["to"] == "bot@example.com" for e in sent)


def test_provider_error_is_controlled(lp, admin_headers, monkeypatch):
    monkeypatch.setattr(contact_admin, "DRY_RUN", False)
    monkeypatch.setenv("OWNER_EMAIL", "owner@example.com")

    async def down(**kw):
        return {"id": None, "kind": "temporary", "error": "HTTP 503"}
    monkeypatch.setattr(contact_admin, "send_email_result", down)
    assert contact(lp, "9.4.0.1", email="down@example.com").status_code == 200
    m = stored(lp, "down@example.com")[0]
    assert m["confirmation"]["status"] == "pending" and m["confirmation"]["error"] == "HTTP 503"  # nouvel essai prévu


def test_email_filter_plain_text_rules():
    ok = server_emailer._assert_safe_email
    ok("s", "<p>https://la-maison-dauben.com/faq et la-maison-dauben.com</p>")
    for bad in ("http://evil.example", "www.bit.ly/x", "https://1.2.3.4/a", "https://u:p@ex.com", "ftp://x.org"):
        with pytest.raises(ValueError):
            ok("s", f"<p>{bad}</p>")


# ---------------------------------------------------------------- P1-02 A : sessions Stripe
@pytest.fixture
def fake_stripe(monkeypatch):
    calls, state = [], {"paid": False, "fail": False, "customer_name": None}

    def retrieve(sid, **kw):
        calls.append(sid)
        if state["fail"]:
            raise stripe.error.APIConnectionError("timeout")
        return NS(payment_status="paid" if state["paid"] else "unpaid", status="complete", amount_total=599,
                  currency="eur", metadata={"product_slug": "p-sec"},
                  customer_details={"email": "buyer@example.com", "name": state["customer_name"]})
    monkeypatch.setattr(stripe.checkout.Session, "retrieve", retrieve)
    emails = []

    async def fake_send_email(**kw):
        emails.append(kw["to"])
        return "fake-id"
    monkeypatch.setattr(server, "send_email", fake_send_email)
    monkeypatch.setenv("OWNER_EMAIL", "owner@example.com")
    server._stripe_checked.clear()
    server._rl_store.clear()
    return calls, state, emails


def new_tx(loop):
    sid = "cs_test_" + uuid.uuid4().hex
    run(loop, db.payment_transactions.insert_one({"session_id": sid, "product_slug": "p-sec", "amount": 5.99,
                                                  "currency": "eur", "status": "initiated", "payment_status": "pending"}))
    return sid


def test_unknown_session_never_calls_stripe(lp, admin_headers, fake_stripe):
    calls, _, _ = fake_stripe
    for sid in ("cs_test_" + "a" * 40, "nimportequoi", "cs_live_" + "b" * 60):
        assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).status_code == 404
        assert run(lp, call("GET", f"/api/payments/status/{sid}")).status_code == 404
    assert calls == []


def test_unpaid_then_paid_delivery_and_no_duplicates(lp, admin_headers, fake_stripe):
    calls, state, emails = fake_stripe
    run(lp, db.products.update_one({"slug": "p-sec"}, {"$set": {"slug": "p-sec", "name": "Produit test"}}, upsert=True))
    sid = new_tx(lp)
    assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).status_code == 404  # non payé : pas de livraison
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 0
    state["paid"] = True
    state["customer_name"] = "Benjamin Brou"

    async def burst():
        reqs = [call("GET", f"/api/orders/by-session/{sid}", headers=ip_headers(f"8.0.0.{i}")) for i in range(6)]
        return await asyncio.gather(*reqs, server.fulfill_order(sid))  # polling + webhook simultanés
    res = run(lp, burst())
    assert {r.status_code for r in res[:-1]} == {200}
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 1
    assert emails.count("buyer@example.com") == 1 and emails.count("owner@example.com") == 1
    order = run(lp, db.orders.find_one({"session_id": sid}))
    assert order["amount"] == 5.99 and order["status"] == "paid"  # montant lu chez Stripe, jamais du client
    before = len(calls)
    assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).status_code == 200
    assert len(calls) == before  # commande existante : plus aucun appel Stripe


def test_customer_name_is_normalized_and_returned(lp, admin_headers, fake_stripe):
    _, state, emails = fake_stripe
    state["paid"] = True
    state["customer_name"] = "  Benjamin   Brou  "
    run(lp, db.products.update_one({"slug": "p-sec"}, {"$set": {"slug": "p-sec", "name": "Produit test"}}, upsert=True))
    sid = new_tx(lp)

    response = run(lp, call("GET", f"/api/orders/by-session/{sid}"))

    assert response.status_code == 200
    assert response.json()["customer_name"] == "Benjamin Brou"
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 1
    assert emails.count("buyer@example.com") == 1 and emails.count("owner@example.com") == 1
    assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).json()["customer_name"] == "Benjamin Brou"
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 1
    assert emails.count("buyer@example.com") == 1 and emails.count("owner@example.com") == 1


def test_legacy_order_is_enriched_without_duplicate_emails(lp, admin_headers, fake_stripe):
    calls, state, emails = fake_stripe
    state["paid"] = True
    state["customer_name"] = "  Alice    Doe "
    sid = new_tx(lp)
    run(lp, db.orders.insert_one({
        "id": str(uuid.uuid4()), "session_id": sid, "product_name": "Produit test",
        "amount": 5.99, "currency": "eur", "download_token": "legacy-token",
        "email_status": "sent", "email_sent": True,
        "owner_email_status": "sent", "owner_notified": True,
    }))

    response = run(lp, call("GET", f"/api/orders/by-session/{sid}"))

    assert response.status_code == 200
    assert response.json()["customer_name"] == "Alice Doe"
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 1
    assert emails == []
    assert calls == [sid]


def test_existing_customer_name_is_not_replaced(lp, admin_headers, fake_stripe):
    calls, state, emails = fake_stripe
    state["paid"] = True
    state["customer_name"] = ""
    sid = new_tx(lp)
    run(lp, db.orders.insert_one({
        "id": str(uuid.uuid4()), "session_id": sid, "customer_name": "Jean-Pierre Martin",
        "product_name": "Produit test", "amount": 5.99, "currency": "eur",
        "download_token": "existing-token", "email_status": "sent", "email_sent": True,
        "owner_email_status": "sent", "owner_notified": True,
    }))

    response = run(lp, call("GET", f"/api/orders/by-session/{sid}"))

    assert response.status_code == 200
    assert response.json()["customer_name"] == "Jean-Pierre Martin"
    assert calls == [] and emails == []


def test_zip_download_is_personalized_per_order_without_changing_original(lp, monkeypatch):
    original = make_test_zip([
        ("Budget-mensuel.xlsx", b"workbook-content"),
        ("Guide-utilisateur.pdf", b"guide-content"),
        ("annexes/notes.txt", b"notes-content"),
    ])
    original_hash = hashlib.sha256(original).hexdigest()
    storage = {}
    monkeypatch.setattr(server, "get_object", lambda path: (storage[path], "application/zip"))
    benjamin_path = create_download(lp, "personalized-zip", "benjamin-token", "Budget-mensuel.zip", "Benjamin Brou")
    alice_path = create_download(lp, "personalized-zip", "alice-token", "Budget-mensuel.zip", "  Alice   Doe  ")
    create_download(lp, "personalized-zip", "legacy-personalized-token", "Budget-mensuel.zip")
    assert benjamin_path == alice_path
    storage[benjamin_path] = original

    async def download_for_each_customer():
        return await asyncio.gather(
            call("GET", "/api/download/benjamin-token"),
            call("GET", "/api/download/alice-token"),
        )

    benjamin, alice = run(lp, download_for_each_customer())
    legacy = run(lp, call("GET", "/api/download/legacy-personalized-token"))

    assert benjamin.status_code == alice.status_code == legacy.status_code == 200
    assert benjamin.headers["content-disposition"] == alice.headers["content-disposition"] == \
        'attachment; filename="Budget-mensuel.zip"'
    benjamin_names, benjamin_files, _ = read_test_zip(benjamin.content)
    alice_names, alice_files, _ = read_test_zip(alice.content)
    assert "Budget-mensuel_Benjamin.xlsx" in benjamin_names
    assert "Budget-mensuel_Alice.xlsx" in alice_names
    assert "Budget-mensuel_Alice.xlsx" not in benjamin_names
    assert "Budget-mensuel_Benjamin.xlsx" not in alice_names
    assert legacy.content == original
    for contents in (benjamin_files, alice_files):
        assert contents["Guide-utilisateur.pdf"] == b"guide-content"
        assert contents["annexes/notes.txt"] == b"notes-content"
        assert next(value for name, value in contents.items() if name.endswith(".xlsx")) == b"workbook-content"
    assert hashlib.sha256(storage[benjamin_path]).hexdigest() == original_hash
    assert storage[benjamin_path] == original
    assert run(lp, db.orders.find_one({"download_token": "benjamin-token"}))["download_count"] == 1
    assert run(lp, db.orders.find_one({"download_token": "alice-token"}))["download_count"] == 1
    assert run(lp, db.orders.find_one({"download_token": "legacy-personalized-token"}))["download_count"] == 1
    stored_product = run(lp, db.products.find_one({"slug": "personalized-zip"}))
    assert stored_product["download_storage_path"] == benjamin_path
    assert stored_product["download_filename"] == "Budget-mensuel.zip"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Jean-Pierre Martin", "dossier/Budget-mensuel_Jean-Pierre.xlsx"),
        ("  Alice   Doe  ", "dossier/Budget-mensuel_Alice.xlsx"),
        ("Élodie Martin", "dossier/Budget-mensuel_Élodie.xlsx"),
        ("Jean/.. Martin", "dossier/Budget-mensuel_Jean.xlsx"),
    ],
)
def test_zip_personalization_preserves_subfolder_and_zip_metadata(name, expected):
    original = make_test_zip([
        ("readme.txt", b"readme"),
        ("dossier/Budget-mensuel.xlsx", b"xlsx"),
        ("guide.pdf", b"pdf"),
    ], comment=b"archive comment")

    personalized = server._personalize_zip_xlsx(original, name)

    names, files, comment = read_test_zip(personalized)
    assert names == ["readme.txt", expected, "guide.pdf"]
    assert files["readme.txt"] == b"readme" and files["guide.pdf"] == b"pdf"
    assert files[expected] == b"xlsx"
    assert comment == b"archive comment"


@pytest.mark.parametrize("customer_name", [None, "", "   ", "/<>:*?"])
def test_zip_personalization_falls_back_when_customer_name_is_unusable(customer_name):
    original = make_test_zip([("Budget-mensuel.xlsx", b"xlsx")])
    assert server._personalize_zip_xlsx(original, customer_name) == original


@pytest.mark.parametrize(
    "original",
    [
        make_test_zip([("guide.pdf", b"guide")]),
        make_test_zip([("one.xlsx", b"one"), ("two.xlsx", b"two")]),
        b"not a zip archive",
    ],
)
def test_zip_personalization_falls_back_when_archive_cannot_be_safely_changed(original):
    assert server._personalize_zip_xlsx(original, "Benjamin Brou") == original


def test_zip_personalization_selects_budget_workbook_when_multiple_exist():
    original = make_test_zip([
        ("other.xlsx", b"other"),
        ("Budget-mensuel.xlsx", b"target"),
        ("guide.pdf", b"guide"),
    ])

    names, files, _ = read_test_zip(server._personalize_zip_xlsx(original, "Benjamin Brou"))

    assert names == ["other.xlsx", "Budget-mensuel_Benjamin.xlsx", "guide.pdf"]
    assert files["other.xlsx"] == b"other"
    assert files["Budget-mensuel_Benjamin.xlsx"] == b"target"
    assert files["guide.pdf"] == b"guide"


@pytest.mark.parametrize(
    ("filename", "content", "content_type"),
    [
        ("Budget-mensuel.xlsx", b"plain xlsx bytes", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("guide.pdf", b"plain PDF bytes", "application/pdf"),
    ],
)
def test_non_zip_downloads_are_unchanged(lp, monkeypatch, filename, content, content_type):
    token = f"plain-token-{uuid.uuid4().hex}"
    create_download(lp, f"plain-{uuid.uuid4().hex}", token, filename, "Alice Doe")
    monkeypatch.setattr(server, "get_object", lambda _: (content, content_type))

    response = run(lp, call("GET", f"/api/download/{token}"))

    assert response.status_code == 200 and response.content == content
    assert response.headers["content-disposition"] == f'attachment; filename="{filename}"'


def test_download_expiration_and_limit_guards_remain_unchanged(lp, monkeypatch):
    content = make_test_zip([("Budget-mensuel.xlsx", b"xlsx")])
    monkeypatch.setattr(server, "get_object", lambda _: (content, "application/zip"))
    create_download(
        lp, "expired-download", "expired-download-token", "expired.zip", "Benjamin",
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    create_download(
        lp, "limited-download", "limited-download-token", "limited.zip", "Benjamin",
        count=25, limit=25,
    )

    expired = run(lp, call("GET", "/api/download/expired-download-token"))
    limited = run(lp, call("GET", "/api/download/limited-download-token"))

    assert expired.status_code == 410
    assert limited.status_code == 429
    assert run(lp, db.orders.find_one({"download_token": "expired-download-token"}))["download_count"] == 0
    assert run(lp, db.orders.find_one({"download_token": "limited-download-token"}))["download_count"] == 25


def test_invalid_zip_falls_back_and_storage_read_error_refunds_credit(lp, monkeypatch):
    invalid_zip = b"readable object, but not a ZIP"
    invalid_token = "invalid-zip-fallback-token"
    create_download(lp, "invalid-zip-download", invalid_token, "invalid.zip", "Benjamin Brou")
    monkeypatch.setattr(server, "get_object", lambda _: (invalid_zip, "application/zip"))

    fallback = run(lp, call("GET", f"/api/download/{invalid_token}"))

    assert fallback.status_code == 200 and fallback.content == invalid_zip
    assert run(lp, db.orders.find_one({"download_token": invalid_token}))["download_count"] == 1

    failed_token = "storage-read-error-token"
    create_download(lp, "storage-read-error", failed_token, "storage-error.zip", "Benjamin Brou")

    def fail_storage_read(_):
        raise OSError("test storage read failure")

    monkeypatch.setattr(server, "get_object", fail_storage_read)
    failure = run(lp, call("GET", f"/api/download/{failed_token}"))

    assert failure.status_code == 503
    assert run(lp, db.orders.find_one({"download_token": failed_token}))["download_count"] == 0


def test_stripe_error_is_controlled(lp, admin_headers, fake_stripe):
    _, state, _ = fake_stripe
    state["fail"] = True
    sid = new_tx(lp)
    assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).status_code == 404
    r = run(lp, call("GET", f"/api/payments/status/{sid}"))
    assert r.status_code == 200 and r.json()["payment_status"] == "pending"


def test_status_polling_throttles_stripe_and_rate_limit(lp, admin_headers, fake_stripe):
    calls, _, _ = fake_stripe
    sid = new_tx(lp)
    codes = [run(lp, call("GET", f"/api/payments/status/{sid}", headers=ip_headers("7.0.0.1"))).status_code
             for _ in range(61)]
    assert codes[:60] == [200] * 60 and codes[60] == 429
    assert len(calls) <= 2  # au plus une lecture Stripe par session toutes les 1,5 s
    by = [run(lp, call("GET", f"/api/orders/by-session/{sid}", headers=ip_headers("7.0.0.2"))).status_code
          for _ in range(31)]
    assert by[30] == 429 and set(by[:30]) == {404}


# ---------------------------------------------------------------- P1-02 C : uploads
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def test_guard_rejects_before_reading_body():
    seen = {"receive": 0, "app": 0}

    async def app(scope, receive, send):
        seen["app"] += 1

    async def receive():
        seen["receive"] += 1
        return {"type": "http.request", "body": b"", "more_body": False}
    out = []

    async def send(msg):
        out.append(msg)
    guard = RequestGuard(app, lambda: os.environ["JWT_SECRET"], "HS256")
    scope = {"type": "http", "method": "POST", "path": "/api/admin/upload/image",
             "headers": [(b"content-length", b"40000000"), (b"content-type", b"multipart/form-data; boundary=x")]}
    asyncio.new_event_loop().run_until_complete(guard(scope, receive, send))
    assert out[0]["status"] == 401 and seen == {"receive": 0, "app": 0}


def test_upload_routes_auth_size_and_content(lp, admin_headers, monkeypatch):
    stored_objs = []
    monkeypatch.setattr(server, "put_object", lambda p, d, c: stored_objs.append(p) or {})
    files = {"file": ("a.png", PNG, "image/png")}
    assert run(lp, call("POST", "/api/admin/upload/image", files=files)).status_code == 401
    assert run(lp, call("POST", "/api/admin/products/x/file", files=files)).status_code == 401
    assert run(lp, call("POST", "/api/admin/upload/image", headers={"Authorization": "Bearer faux"}, files=files)).status_code == 401
    r = run(lp, call("POST", "/api/admin/upload/image", headers=admin_headers, files=files))
    assert r.status_code == 200 and len(stored_objs) == 1
    big = run(lp, call("POST", "/api/admin/upload/image", headers=admin_headers,
                               files={"file": ("b.png", PNG + b"\x00" * (10 * 1024 * 1024), "image/png")}))
    assert big.status_code == 413
    assert run(lp, call("POST", "/api/admin/upload/image", headers=admin_headers,
                                files={"file": ("c.exe", PNG, "image/png")})).status_code == 400
    assert run(lp, call("POST", "/api/admin/upload/image", headers=admin_headers,
                                files={"file": ("d.png", b"<html>not an image</html>", "image/png")})).status_code == 400
    assert len(stored_objs) == 1


def test_chunked_body_without_length_refused():
    out = []

    async def app(scope, receive, send):
        out.append("app")

    async def send(msg):
        out.append(msg)
    guard = RequestGuard(app, lambda: "x", "HS256")
    scope = {"type": "http", "method": "POST", "path": "/api/contact", "headers": [(b"transfer-encoding", b"chunked")]}
    asyncio.new_event_loop().run_until_complete(guard(scope, None, send))
    assert out[0]["status"] == 411


def test_video_upload_flow_and_cleanup(lp, admin_headers, monkeypatch):
    kept = []

    def fake_put(p, d, c):
        kept.append((p, len(d)))
        return {}
    monkeypatch.setattr(merch, "put_object", fake_put)
    run(lp, db.video_uploads.delete_many({}))
    data = b"\x00\x00\x00\x18ftypmp42" + b"\x01" * 1000

    def init(size=len(data)):
        return run(lp, call("POST", "/api/admin/upload/video/init", headers=admin_headers,
                                    json={"filename": "demo.mp4", "size": size}))
    assert run(lp, call("POST", "/api/admin/upload/video/init", json={"filename": "d.mp4", "size": 10})).status_code == 401
    assert init(81 * 1024 * 1024).status_code == 400
    uid = init().json()["upload_id"]
    run(lp, call("PUT", f"/api/admin/upload/video/{uid}/chunk?index=0", headers=admin_headers, content=data[:500]))
    r = run(lp, call("POST", f"/api/admin/upload/video/{uid}/complete", headers=admin_headers))
    assert r.status_code == 400 and not os.path.exists(os.path.join(merch.UPLOAD_DIR, uid))  # incomplet : nettoyé
    uid = init().json()["upload_id"]
    r = run(lp, call("PUT", f"/api/admin/upload/video/{uid}/chunk?index=0", headers=admin_headers, content=data))
    assert r.status_code == 200 and r.json()["received"] == len(data)
    r = run(lp, call("POST", f"/api/admin/upload/video/{uid}/complete", headers=admin_headers))
    assert r.status_code == 200 and kept[-1][1] == len(data) and not os.path.exists(os.path.join(merch.UPLOAD_DIR, uid))
    ids = [init().json()["upload_id"] for _ in range(3)]
    assert init().status_code == 429  # au plus 3 envois en cours (espace disque temporaire borné)
    run(lp, db.video_uploads.update_one({"id": ids[0]}, {"$set": {"busy": True}}))
    r = run(lp, call("PUT", f"/api/admin/upload/video/{ids[0]}/chunk?index=0", headers=admin_headers, content=data))
    assert r.status_code == 409  # morceau déjà en cours d'écriture : pas de double écriture


# ---------------------------------------------------------------- Rotation du mot de passe admin
def test_password_rotation_invalidates_sessions(lp, monkeypatch):
    import jwt as _jwt
    from auth import hash_password
    monkeypatch.setenv("ADMIN_EMAIL", "rotation@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "Nouveau-mot-de-passe-de-test-" + uuid.uuid4().hex)
    uid = str(uuid.uuid4())
    run(lp, db.users.insert_one({"id": uid, "email": "rotation@example.com", "role": "admin",
                                 "password_hash": hash_password("ancien-mot-de-passe")}))
    old = _jwt.encode({"sub": uid, "email": "rotation@example.com", "type": "access",
                       "exp": int(__import__("time").time()) + 3600}, os.environ["JWT_SECRET"], algorithm="HS256")  # sans iat
    assert run(lp, call("GET", "/api/admin/me", headers={"Authorization": "Bearer " + old})).status_code == 200
    run(lp, server.seed())
    u = run(lp, db.users.find_one({"id": uid}))
    assert u["sessions_valid_after"] and u["password_changed_at"]
    assert run(lp, call("GET", "/api/admin/me", headers={"Authorization": "Bearer " + old})).status_code == 401
    server._rl_store.clear()
    bad = run(lp, call("POST", "/api/admin/login", json={"email": "rotation@example.com", "password": "ancien-mot-de-passe"}))
    assert bad.status_code == 401
    ok = run(lp, call("POST", "/api/admin/login", json={"email": "rotation@example.com", "password": os.environ["ADMIN_PASSWORD"]}))
    assert ok.status_code == 200
    tok = ok.json()["access_token"]
    assert run(lp, call("GET", "/api/admin/me", headers={"Authorization": "Bearer " + tok})).status_code == 200
    run(lp, server.seed())  # redémarrage sans changement : la session reste valide
    assert run(lp, call("GET", "/api/admin/me", headers={"Authorization": "Bearer " + tok})).status_code == 200


def test_other_admin_accounts_are_blocked(lp, admin_headers):
    from auth import hash_password
    uid = str(uuid.uuid4())
    run(lp, db.users.insert_one({"id": uid, "email": "ancien-admin@example.com", "role": "admin",
                                 "password_hash": hash_password("mot-de-passe-connu")}))
    server._rl_store.clear()
    r = run(lp, call("POST", "/api/admin/login", json={"email": "ancien-admin@example.com", "password": "mot-de-passe-connu"}))
    assert r.status_code == 401 and r.json()["detail"] == "Identifiants incorrects"  # même réponse qu'un mauvais mot de passe
    token = create_access_token(uid, "ancien-admin@example.com")  # session déjà ouverte
    assert run(lp, call("GET", "/api/admin/me", headers={"Authorization": "Bearer " + token})).status_code == 401
    assert run(lp, call("GET", "/api/admin/me", headers=admin_headers)).status_code == 200  # compte ADMIN_EMAIL actif
    assert run(lp, db.users.count_documents({"id": uid})) == 1  # rien n'est supprimé
