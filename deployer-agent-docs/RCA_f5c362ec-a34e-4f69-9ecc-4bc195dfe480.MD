# Post-Deploy Verification — Resend email cutover

**Deployment:** auben-preview-shop
**Active run:** f5c362ec-a34e-4f69-9ecc-4bc195dfe480 (redeploy, success, 2026-12-14 11:50:38Z)
**Mode:** Read-only verification. No secrets edited, no redeploy, no emails/payments/DB writes.
**No secret values were printed or exposed at any point.**

## 1) Active run includes the new code — YES
Sandbox built from the active run's pulled source:
`backend/emailer.py:18` → `RESEND_URL = "https://api.resend.com/emails"` (string `api.resend.com/emails` present; `RESEND_API_KEY` referenced 5× in the file).

## 2) Backend startup OK + GET /api/products — YES / 200
- Logs: `INFO: Application startup complete.` and `server - INFO - Startup complete` at 11:50:23 / 11:50:27.
- `GET https://auben-preview-shop.emergent.host/api/products` → **200**, 456 ms, real product JSON body.
- Note: 7 nginx `connect() failed (111: Connection refused) ... /health` lines appear between 11:50:11–11:50:27 — these are the normal startup race (nginx probing before uvicorn bound to :8001). They stop once startup completes. Not an application error.

## 3) Non-empty in the running prod backend env (names only) — ALL PRESENT & NON-EMPTY
From list_secrets on the active run (is_empty=false):
- RESEND_API_KEY ✓
- EMAIL_FROM_ADDRESS ✓
- EMAIL_REPLY_TO ✓
- EMAIL_FROM_NAME ✓

## 4) EMAIL_FROM_ADDRESS and EMAIL_REPLY_TO equal contact@la-maison-dauben.com — YES
Both returned `matches_expected: true` against `contact@la-maison-dauben.com`.

## 5) prod RESEND_API_KEY differs from Preview (sha256 prefix 9916b4e0) — CANNOT VERIFY
Secret values are never returned by tooling, so prod RESEND_API_KEY cannot be hashed directly. The comparison route (feed the Preview plaintext to list_secrets `equals`) is also unavailable: the active run's pulled source `backend/.env` contains **no RESEND_API_KEY** key at all (it was set directly in the prod Secrets tab, not seeded from preview), so there is no Preview plaintext on hand to hash-check against the 9916b4e0 prefix. Verified only that prod RESEND_API_KEY exists and is non-empty. YES/NO on "differs from preview" is **unverifiable with available read-only tooling**.

## 6) Resend/email errors in current logs — NONE
Last 120 min, filtered for resend/email/smtp/error/traceback/exception. No Resend or email-related errors. The only error lines are the startup-window nginx /health connection-refused entries described in (2), which self-resolved.
