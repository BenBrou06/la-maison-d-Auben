# Garde ASGI exécutée AVANT la lecture du corps : FastAPI lit (et met en mémoire/disque) les formulaires multipart
# avant d'exécuter les dépendances d'authentification. Ici on refuse tôt, sans rien lire :
#  - les écritures /api/admin/* sans jeton administrateur valide (signature + type, la vérification complète en base
#    reste faite ensuite par get_current_admin) ;
#  - les corps plus gros que la limite de la route, ou de taille inconnue (Transfer-Encoding chunked).
import json
import re

import jwt

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
MB = 1024 * 1024
# (motif de chemin, taille maximale du corps) — marge de 1 Mo pour l'enveloppe multipart.
LIMITS = [
    (re.compile(r"^/api/admin/upload/image$"), 9 * MB),
    (re.compile(r"^/api/admin/products/[^/]+/file$"), 51 * MB),
    (re.compile(r"^/api/admin/upload/video/[^/]+/chunk$"), 4 * MB + 64 * 1024),
    (re.compile(r"^/api/admin/"), 2 * MB),
    (re.compile(r"^/api/"), 1 * MB),
]
PUBLIC_ADMIN_WRITES = {"/api/admin/login"}


def body_limit(path: str) -> int:
    return next(limit for rx, limit in LIMITS if rx.match(path))


def admin_token_ok(headers: dict, secret: str, algorithm: str) -> bool:
    auth = headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return False
    try:
        return jwt.decode(auth[7:], secret, algorithms=[algorithm]).get("type") == "access"
    except jwt.InvalidTokenError:
        return False


class RequestGuard:
    def __init__(self, app, get_secret, algorithm: str):
        self.app, self.get_secret, self.algorithm = app, get_secret, algorithm

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in WRITE_METHODS or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        path = scope["path"]
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        if path.startswith("/api/admin/") and path not in PUBLIC_ADMIN_WRITES \
                and not admin_token_ok(headers, self.get_secret(), self.algorithm):
            return await _reject(send, 401, "Non authentifié")
        if "chunked" in headers.get("transfer-encoding", "").lower() and "content-length" not in headers:
            return await _reject(send, 411, "Taille de la requête requise.")
        try:
            length = int(headers.get("content-length") or 0)
        except ValueError:
            return await _reject(send, 400, "Taille de la requête invalide.")
        if length > body_limit(path):
            return await _reject(send, 413, "Fichier ou requête trop volumineux.")
        return await self.app(scope, receive, send)


async def _reject(send, status: int, detail: str):
    body = json.dumps({"detail": detail}).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                            (b"connection", b"close")]})
    await send({"type": "http.response.body", "body": body})
