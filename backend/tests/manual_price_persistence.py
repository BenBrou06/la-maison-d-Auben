import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _creds import admin_creds  # noqa: E402
# Scénario Preview (Stripe TEST uniquement) : persistance du prix + programme extérieur simulé. Usage : python3 manual_price_persistence.py
import os, sys, time, subprocess, asyncio, requests, stripe
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stripe_keys import select_stripe_keys
from database import db

keys = select_stripe_keys(os.environ)
assert keys["environment"] == "preview" and keys["secret"].startswith(("sk_test_", "rk_test_")), "Preview + TEST uniquement"
stripe.api_key = keys["secret"]
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
H = {"Authorization": "Bearer " + requests.post(f"{API}/admin/login", json=admin_creds()).json()["access_token"]}
KEYS = ["suivi_sportif", "budget_mensuel"]


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def mongo_price(slug):
    return run(db.products.find_one({"slug": slug}, {"_id": 0, "price": 1}))["price"]


def snapshot():
    out = {}
    for k in KEYS:
        holder = stripe.Price.list(lookup_keys=[k], active=True, limit=1).data[0]
        allp = stripe.Price.list(product=holder.product, limit=100).data
        out[k] = {"holder": (holder.id, holder.unit_amount), "count": len(allp), "active": sorted((p.id, p.unit_amount) for p in allp if p.active)}
    return out


def restart():
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], capture_output=True)
    for _ in range(40):
        time.sleep(1)
        try:
            if requests.get(f"{API}/products", timeout=3).ok:
                return
        except Exception:
            pass


def checkout(key):
    r = requests.post(f"{API}/payments/checkout", json={"lookup_key": key, "origin_url": "x", "withdrawal_waiver": True,
                                                        "withdrawal_consent_version": "retractation-v1-2026-06"})
    assert r.ok, r.text
    sid = r.json()["session_id"]
    s = stripe.checkout.Session.retrieve(sid, expand=["line_items"])
    stripe.checkout.Session.expire(s.id)
    return s.amount_total, s.line_items.data[0].price.id, s.id[:8]


def health(slug):
    return next(h for h in requests.get(f"{API}/admin/products/health", headers=H).json() if h["slug"] == slug)


orig = mongo_price("suivi-sportif")
print("1. avant :", "Mongo suivi", orig, "| budget", mongo_price("budget-mensuel"), "|", snapshot())
r = requests.put(f"{API}/admin/products/suivi-sportif", json={"price": 5.49}, headers=H)
print("2. prix admin 5.49 :", r.status_code, r.json().get("stripe_synced"), "| Mongo", mongo_price("suivi-sportif"))
base = snapshot()
print("   catalogue TEST après modification :", base)
for i in (1, 2):
    restart()
    print(f"3.{i} redémarrage :", "Mongo", mongo_price("suivi-sportif"), "| catalogue identique :", snapshot() == base)
print("4. paiement :", checkout("suivi_sportif"))
stray = stripe.Price.create(product=base["suivi_sportif"]["holder"][0] and stripe.Price.retrieve(base["suivi_sportif"]["holder"][0]).product,
                            unit_amount=499, currency="eur", tax_behavior="inclusive", lookup_key="suivi_sportif", transfer_lookup_key=True)
print("5. programme extérieur simulé (TEST) : prix 4.99 porte la référence ->", stripe.Price.list(lookup_keys=["suivi_sportif"], active=True).data[0].unit_amount)
mid = snapshot()
h = health("suivi-sportif")
print("   santé admin : prêt =", h["ready"], "| avertissement =", h["warnings"][-1][:90], "| synchro possible =", h["can_sync"])
amt = checkout("suivi_sportif")
print("6. paiement malgré la référence déplacée :", amt, "| aucune écriture Stripe :", snapshot() == mid, "| Mongo", mongo_price("suivi-sportif"))
requests.put(f"{API}/admin/products/suivi-sportif/promotion", json={"enabled": True, "type": "percent", "value": 20}, headers=H)
p = requests.get(f"{API}/products/suivi-sportif").json()["pricing"]
print("7. promotion -20 % : affiché", p["final"], "| facturé", checkout("suivi_sportif")[0] / 100)
requests.put(f"{API}/admin/products/suivi-sportif/promotion", json={"enabled": False, "type": "percent", "value": 20}, headers=H)
print("8. Budget mensuel :", checkout("budget_mensuel"), "| Mongo", mongo_price("budget-mensuel"))
s = requests.post(f"{API}/admin/products/suivi-sportif/stripe-sync", headers=H)
print("9. bouton Synchroniser :", s.status_code, "| référence ->", stripe.Price.list(lookup_keys=["suivi_sportif"], active=True).data[0].unit_amount,
      "| prix 4.99 extérieur actif :", stripe.Price.retrieve(stray.id).active)
r = requests.put(f"{API}/admin/products/suivi-sportif", json={"price": orig}, headers=H)
print("10. retour au prix Preview", orig, ":", r.status_code, "| Mongo", mongo_price("suivi-sportif"), "| final :", snapshot())
