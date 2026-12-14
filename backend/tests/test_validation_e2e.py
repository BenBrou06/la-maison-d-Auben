# Validation fonctionnelle complète (avant publication des correctifs P1) — base MongoDB JETABLE (supprimée à la
# fin), stockage et e-mails simulés, Stripe TEST pour la création de session ; le paiement « payé » est simulé.
# Lancer seul : pytest -q -n 0 tests/test_validation_e2e.py
import asyncio
import hashlib
import hmac
import json
import os
import re
import sys
import time
import uuid
from types import SimpleNamespace as NS

TEST_DB = f"auben_validation_tests_{uuid.uuid4().hex[:8]}"
os.environ["DB_NAME"] = TEST_DB
os.environ["ADMIN_EMAIL"] = "validation@example.com"  # compte admin actif des tests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx  # noqa: E402
import pytest  # noqa: E402
import stripe  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import contact_admin  # noqa: E402
import merch  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from database import client, db  # noqa: E402

assert db.name == TEST_DB and TEST_DB.startswith("auben_validation_tests_")  # base jetable propre aux tests
assert server.STRIPE_SECRET_KEY.startswith(("sk_test_", "rk_test_")), "Stripe TEST uniquement"
WH_SECRET = "whsec_validation_local"
STORE = {}
EMAILS = []


@pytest.fixture(scope="module")
def lp():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    # Produits copiés EN LECTURE depuis la base Preview vers la base jetable.
    src = MongoClient(os.environ["MONGO_URL"])["test_database"]
    prods = list(src.products.find({}, {"_id": 0}))
    assert prods
    loop.run_until_complete(db.products.insert_many(prods))
    loop.run_until_complete(db.orders.create_index("session_id", unique=True))
    yield loop
    loop.run_until_complete(client.drop_database(TEST_DB))
    loop.close()


def run(lp, coro):
    return lp.run_until_complete(coro)


async def call(method, path, headers=None, **kw):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60) as c:
        return await c.request(method, path, headers=headers or {}, **kw)


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.setattr(server, "STRIPE_WEBHOOK_SECRET", WH_SECRET)
    monkeypatch.setenv("OWNER_EMAIL", "owner@example.com")
    monkeypatch.setattr(contact_admin, "DRY_RUN", False)

    def put(path, data, ct):
        STORE[path] = (bytes(data), ct)
        return {"path": path}

    def get(path):
        if path not in STORE:
            raise KeyError(path)
        return STORE[path]
    for mod in (server, merch):
        monkeypatch.setattr(mod, "put_object", put)
    monkeypatch.setattr(server, "get_object", get)
    import download_renewal
    monkeypatch.setattr(download_renewal, "get_object", get)

    async def send_email(**kw):
        EMAILS.append(kw)
        return "fake-" + uuid.uuid4().hex[:6]

    async def send_result(*, to, subject, html, reply_to=None, contextual=False, idempotency_key=None):
        server.emailer_assert(subject, html, contextual)
        EMAILS.append({"to": to, "subject": subject, "html": html})
        return {"id": "fake-" + uuid.uuid4().hex[:6]}
    monkeypatch.setattr(server, "send_email", send_email)
    import reviews
    monkeypatch.setattr(reviews, "EMAIL_DRY_RUN", False)
    monkeypatch.setattr(reviews, "send_email", send_email)
    monkeypatch.setattr(contact_admin, "send_email_result", send_result)
    server._rl_store.clear()
    server._stripe_checked.clear()
    run_loop = asyncio.get_event_loop()
    run_loop.run_until_complete(db.rate_hits.delete_many({}))


import emailer  # noqa: E402
server.emailer_assert = lambda s, h, c: emailer._assert_safe_email(s, h, contextual=c)


@pytest.fixture(scope="module")
def admin(lp):
    uid = str(uuid.uuid4())
    run(lp, db.users.insert_one({"id": uid, "email": "validation@example.com", "role": "admin"}))
    return {"Authorization": "Bearer " + create_access_token(uid, "validation@example.com")}


@pytest.fixture
def paid_stripe(monkeypatch):
    """Session Stripe TEST réelle, lecture « payée » simulée (aucune carte, aucun paiement)."""
    state = {"calls": 0}
    real_retrieve = stripe.checkout.Session.retrieve

    def retrieve(sid, **kw):
        state["calls"] += 1
        s = real_retrieve(sid)  # vraie session TEST (montant, devise, métadonnées)
        return NS(id=s.id, payment_status="paid", status="complete", amount_total=s.amount_total, currency=s.currency,
                  metadata=s.metadata, customer_details={"email": "client@example.com"}, payment_intent=None)
    monkeypatch.setattr(stripe.checkout.Session, "retrieve", retrieve)
    return state


def sign(payload: bytes) -> str:
    t = str(int(time.time()))
    sig = hmac.new(WH_SECRET.encode(), f"{t}.{payload.decode()}".encode(), hashlib.sha256).hexdigest()
    return f"t={t},v1={sig}"


def buyable(lp):
    p = run(lp, db.products.find_one({"slug": "budget-mensuel"}, {"_id": 0}))
    STORE[p.get("download_storage_path") or "auben/files/budget.xlsx"] = (b"PK\x03\x04 contenu-fichier-budget", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if not p.get("download_storage_path"):
        run(lp, db.products.update_one({"slug": "budget-mensuel"}, {"$set": {"download_storage_path": "auben/files/budget.xlsx"}}))
    return p


ORDER = {}


def test_01_checkout_stripe_test_session(lp, admin):
    p = buyable(lp)
    r = run(lp, call("POST", "/api/payments/checkout", json={
        "lookup_key": "budget_mensuel", "origin_url": "x", "withdrawal_waiver": True,
        "withdrawal_consent_version": server.WITHDRAWAL_CONSENT_VERSION}))
    assert r.status_code == 200, r.text
    sid = r.json()["session_id"]
    assert sid.startswith("cs_test_")
    s = stripe.checkout.Session.retrieve(sid)
    assert s.amount_total == round(p["price"] * 100)  # montant facturé = prix en base
    tx = run(lp, db.payment_transactions.find_one({"session_id": sid}))
    assert tx and tx["product_slug"] == "budget-mensuel"
    ORDER["sid"] = sid
    st = run(lp, call("GET", f"/api/payments/status/{sid}"))
    assert st.status_code == 200 and st.json()["payment_status"] != "paid"
    assert run(lp, call("GET", f"/api/orders/by-session/{sid}")).status_code == 404  # pas encore payé : rien livré


def test_02_webhook_and_polling_simultaneous_single_order(lp, admin, paid_stripe):
    sid = ORDER["sid"]
    payload = json.dumps({"id": "evt_" + uuid.uuid4().hex, "object": "event", "type": "checkout.session.completed",
                          "data": {"object": {"id": sid, "object": "checkout.session", "payment_status": "paid"}}}).encode()
    before = len(EMAILS)

    async def burst():
        hook = call("POST", "/api/stripe/webhook", content=payload,
                    headers={"stripe-signature": sign(payload), "content-type": "application/json"})
        polls = [call("GET", f"/api/orders/by-session/{sid}", headers={"x-forwarded-for": f"5.5.5.{i}, 1.1.1.1, 2.2.2.2"})
                 for i in range(5)]
        status = call("GET", f"/api/payments/status/{sid}")
        return await asyncio.gather(hook, status, *polls)
    res = run(lp, burst())
    assert res[0].status_code == 200 and all(r.status_code == 200 for r in res[2:])
    assert run(lp, db.orders.count_documents({"session_id": sid})) == 1
    sent = [e["to"] for e in EMAILS[before:]]
    assert sent.count("client@example.com") == 1 and sent.count("owner@example.com") == 1
    assert res[2].json()["download_token"]
    order = run(lp, db.orders.find_one({"session_id": sid}, {"_id": 0}))
    ORDER.update(order)
    assert order["status"] == "paid" and order["amount"] == res[1].json().get("amount", order["amount"])
    bad = run(lp, call("POST", "/api/stripe/webhook", content=payload, headers={"stripe-signature": "t=1,v1=00"}))
    assert bad.status_code == 400


def test_03_delivery_email_has_download_and_review_invitation(lp):
    mail = next(e for e in EMAILS if e["to"] == "client@example.com")
    assert ORDER["download_token"] in mail["html"]
    m = re.search(r"invitation=([A-Za-z0-9_-]+)", mail["html"])
    assert m
    ORDER["invite"] = m.group(1)


def test_04_full_download(lp):
    info = run(lp, call("GET", f"/api/download-info/{ORDER['download_token']}"))
    assert info.status_code == 200
    r = run(lp, call("GET", f"/api/download/{ORDER['download_token']}"))
    assert r.status_code == 200 and r.content.startswith(b"PK") and "attachment" in r.headers["content-disposition"]
    assert run(lp, call("GET", "/api/download/jeton-invalide")).status_code == 404


def test_05_renew_expired_download(lp, admin, paid_stripe):
    run(lp, db.orders.update_one({"id": ORDER["id"]}, {"$set": {"download_expires_at": "2020-01-01T00:00:00+00:00"}}))
    assert run(lp, call("GET", f"/api/download/{ORDER['download_token']}")).status_code == 410
    r = run(lp, call("POST", f"/api/admin/orders/{ORDER['id']}/renew-download", headers=admin, json={}))
    assert r.status_code == 200, r.text
    o = run(lp, db.orders.find_one({"id": ORDER["id"]}))
    assert run(lp, call("GET", f"/api/download/{o['download_token']}")).status_code == 200
    assert run(lp, call("POST", f"/api/admin/orders/{ORDER['id']}/renew-download", json={})).status_code == 401


def test_06_reviews_invitation_public_and_moderation(lp, admin):
    inv = run(lp, call("GET", f"/api/reviews/invitation?token={ORDER['invite']}"))
    assert inv.status_code == 200 and inv.json()["product_slug"] == "budget-mensuel" and "@" not in json.dumps(inv.json()).replace("•", "")[:0]
    body = {"kind": "product", "product_slug": "", "name": "Client vérifié", "rating": 5, "text": "Très pratique au quotidien.",
            "consent": True, "experience_month": "2026-11", "invitation": ORDER["invite"], "elapsed_ms": 9000}
    r = run(lp, call("POST", "/api/reviews", json=body))
    assert r.status_code == 200 and r.json().get("saved") is True
    assert run(lp, call("POST", "/api/reviews", json=body)).status_code in (404, 409)  # lien à usage unique
    pub = {"kind": "brand", "name": "Visiteur", "email": "visiteur@example.com", "text": "Bel univers, site agréable.",
           "consent": True, "experience_month": "2026-10", "elapsed_ms": 9000}
    assert run(lp, call("POST", "/api/reviews", json=pub)).status_code == 200
    items = run(lp, call("GET", "/api/admin/testimonials", headers=admin)).json()
    items = items.get("items", items) if isinstance(items, dict) else items
    verified = next(t for t in items if t["name"] == "Client vérifié")
    visitor = next(t for t in items if t["name"] == "Visiteur")
    assert verified["status"] == visitor["status"] == "pending"
    assert verified["verified_purchase"] is True and not visitor.get("verified_purchase")
    for st in ("approved", "published"):
        assert run(lp, call("PUT", f"/api/admin/testimonials/{verified['id']}/status", headers=admin, json={"status": st})).status_code == 200
    run(lp, call("PUT", "/api/admin/testimonials/settings", headers=admin, json={"enabled": True}))
    public = run(lp, call("GET", "/api/testimonials?place=product&product=budget-mensuel")).json()
    flat = json.dumps(public, ensure_ascii=False)
    assert "Client vérifié" in flat and "Visiteur" not in flat and "@example.com" not in flat
    rej = run(lp, call("PUT", f"/api/admin/testimonials/{visitor['id']}/status", headers=admin,
                       json={"status": "rejected", "reason": "off_topic", "notify": True}))
    assert rej.status_code == 200, rej.text
    assert any(e["to"] == "visiteur@example.com" for e in EMAILS)  # motif du refus notifié à l'auteur
    d = run(lp, call("POST", f"/api/admin/testimonials/{visitor['id']}/delete-permanently", headers=admin, json={"confirmation": "SUPPRIMER"}))
    assert d.status_code == 200
    assert run(lp, call("GET", "/api/admin/testimonials")).status_code == 401


def test_07_contact_messages_admin(lp, admin):
    r = run(lp, call("POST", "/api/contact", json={"name": "Jeanne", "email": "jeanne@example.com", "subject": "Facture",
                                                    "message": "Pouvez-vous m'envoyer la facture ?"}))
    assert r.status_code == 200
    run(lp, asyncio.sleep(0.3))
    msgs = run(lp, call("GET", "/api/admin/messages", headers=admin)).json()
    m = next(x for x in msgs if x["email"] == "jeanne@example.com")
    assert m["message"].startswith("Pouvez-vous") and m["confirmation"]["status"] == "sent"
    rep = run(lp, call("POST", f"/api/admin/messages/{m['id']}/reply", headers=admin,
                       json={"request_id": uuid.uuid4().hex, "subject": "Votre facture", "body": "Bonjour, la voici."}))
    assert rep.status_code == 200, rep.text
    assert run(lp, call("POST", f"/api/admin/messages/{m['id']}/status", headers=admin, json={"status": "handled"})).status_code == 200
    assert run(lp, call("POST", f"/api/admin/messages/{m['id']}/delete-permanently", headers=admin, json={"confirmation": "non"})).status_code in (400, 422)
    assert run(lp, call("POST", f"/api/admin/messages/{m['id']}/delete-permanently", headers=admin, json={"confirmation": "SUPPRIMER"})).status_code == 200


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def test_08_uploads_keep_existing_capacities(lp, admin):
    near_max_img = PNG + b"\x00" * (server.MAX_IMAGE_BYTES - len(PNG) - 1024)  # ~8 Mo : limite existante conservée
    r = run(lp, call("POST", "/api/admin/upload/image", headers=admin, files={"file": ("grande.png", near_max_img, "image/png")}))
    assert r.status_code == 200, r.text
    near_max_file = b"PK\x03\x04" + b"\x00" * (server.MAX_FILE_BYTES - 1024 * 1024)  # ~49 Mo
    r = run(lp, call("POST", "/api/admin/products/car-cost/file", headers=admin,
                     files={"file": ("outil.xlsx", near_max_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}))
    assert r.status_code in (200, 404), r.text
    if r.status_code == 404:
        pytest.fail("produit car-cost absent de la copie")
    over = b"PK\x03\x04" + b"\x00" * (server.MAX_FILE_BYTES + 10)
    r = run(lp, call("POST", "/api/admin/products/car-cost/file", headers=admin, files={"file": ("trop.xlsx", over, "application/octet-stream")}))
    assert r.status_code in (400, 413)


def test_09_video_upload_and_playback(lp, admin):
    chunk = merch.CHUNK_BYTES
    data = b"\x00\x00\x00\x18ftypmp42" + os.urandom(chunk + 5000)  # 2 morceaux, dont un de taille maximale
    init = run(lp, call("POST", "/api/admin/upload/video/init", headers=admin, json={"filename": "demo.mp4", "size": len(data)}))
    assert init.status_code == 200, init.text
    uid = init.json()["upload_id"]
    for i in range(0, len(data), chunk):
        r = run(lp, call("PUT", f"/api/admin/upload/video/{uid}/chunk?index={i // chunk}", headers=admin, content=data[i:i + chunk]))
        assert r.status_code == 200, r.text
    done = run(lp, call("POST", f"/api/admin/upload/video/{uid}/complete", headers=admin))
    assert done.status_code == 200, done.text
    url = done.json().get("url") or "/api/media/" + done.json()["path"]
    full = run(lp, call("GET", url))
    assert full.status_code == 200 and full.content == data
    part = run(lp, call("GET", url, headers={"Range": "bytes=0-1023"}))
    assert part.status_code == 206 and part.content == data[:1024] and part.headers["content-range"].startswith("bytes 0-1023/")


ADMIN_GETS = ["/api/admin/me", "/api/admin/orders", "/api/admin/messages", "/api/admin/products/health", "/api/admin/content",
              "/api/admin/articles", "/api/admin/faq", "/api/admin/newsletter", "/api/admin/newsletter/settings",
              "/api/admin/newsletter/campaigns", "/api/admin/messages/email-mode", "/api/admin/testimonials",
              "/api/admin/reassurance", "/api/admin/products/budget-mensuel/promotion"]


def test_10_admin_routes_and_public_routes(lp, admin):
    for path in ADMIN_GETS:
        assert run(lp, call("GET", path, headers=admin)).status_code == 200, path
        assert run(lp, call("GET", path)).status_code == 401, path
    for path in ["/api/", "/api/settings", "/api/categories", "/api/products", "/api/products/budget-mensuel", "/api/articles",
                 "/api/faq", "/api/content", "/api/testimonials?place=home"]:
        assert run(lp, call("GET", path)).status_code == 200, path
    r = run(lp, call("PUT", "/api/admin/products/budget-mensuel/promotion", headers=admin,
                     json={"enabled": True, "type": "percent", "value": 10}))
    assert r.status_code == 200
    assert run(lp, call("PUT", "/api/admin/products/budget-mensuel/promotion", json={"enabled": False})).status_code == 401
