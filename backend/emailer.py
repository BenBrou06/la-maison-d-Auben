import os
import re
import ipaddress
import logging
import asyncio
import httpx
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urlparse

from local_demo_config import local_demo_enabled

logger = logging.getLogger(__name__)

EMAIL_BASE_URL = "https://integrations.emergentagent.com"
EMAIL_KEY = os.environ.get("EMERGENT_EMAIL_KEY")
EMAIL_FROM_NAME = os.environ.get("EMAIL_FROM_NAME", "La Maison d'Auben")
EMAIL_REPLY_TO = os.environ.get("EMAIL_REPLY_TO")
# Resend (clé du propriétaire) : utilisé dès que RESEND_API_KEY est définie, sinon envoi Emergent inchangé.
RESEND_URL = "https://api.resend.com/emails"
RESEND_API_KEY = os.environ.get("RESEND_API_KEY")
EMAIL_FROM_ADDRESS = os.environ.get("EMAIL_FROM_ADDRESS")


def email_provider() -> str:
    return "resend" if RESEND_API_KEY else "emergent"

_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "goo.gl", "rebrand.ly")
_CRED_ASK = ("reply with your password", "reply with the code", "send your password", "cvv",
             "send us your password", "enter your password below", "confirm your card number",
             "your full card number", "seed phrase", "recovery phrase", "verify your card",
             "social security number", "confirm your bank details")
# Règles contextuelles (messagerie de contact) : on bloque une DEMANDE d'identifiants ou une VRAIE donnée sensible,
# pas la simple mention d'un terme (« CVV », « mot de passe ») dans une explication.
_GENERIC_TERMS = ("cvv", "seed phrase", "recovery phrase", "social security number")
_SECRET = (r"(?:mot de passe|mdp|code pin|code secret|code (?:de v[ée]rification|re[çc]u par sms|de s[ée]curit[ée])|cvv|cvc|"
           r"cryptogramme|num[ée]ro (?:complet )?de (?:votre )?carte(?: bancaire)?|donn[ée]es bancaires|coordonn[ée]es bancaires|"
           r"identifiants?|password|passcode|pin(?: code)?|card number|bank details|seed phrase|recovery phrase|"
           r"security code|one-time code|verification code|social security number)")
_ASK = re.compile(
    r"\b(?:envoyez|envoie|envoyer|communiquez|communique|communiquer|transmettez|transmets|transmettre|donnez|donne|donner|"
    r"indiquez|indique|indiquer|confirmez|confirme|confirmer|saisissez|saisis|saisir|fournissez|fournir|renseignez|renseigner|"
    r"r[ée]pondez avec|send|give|provide|confirm|enter|reply with|tell)"
    r"(?:[- ](?:nous|moi|us|me))?\s+(?:votre|vos|ton|tes|your|the)\s+(?:\w+\s+){0,2}?" + _SECRET, re.I)
_NEGATION = re.compile(r"(?:\bne\b|\bn'|\bjamais\b|\bnever\b|\bdon't\b|\bdo not\b|\bnot\b)", re.I)
_CVV_VALUE = re.compile(r"\b(?:cvv|cvc|cryptogramme)\s*[:=]?\s*\d{3,4}\b", re.I)
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def contextual_sensitive_issue(text: str):
    """Motif de refus contextuel, ou None."""
    for m in _ASK.finditer(text):
        if not _NEGATION.search(text[max(0, m.start() - 30):m.start()]):
            return f"demande d'identifiant ou de donnée sensible : « {m.group(0)} »"
    if _CVV_VALUE.search(text):
        return "code de sécurité de carte (CVV) communiqué"
    for m in _CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn(digits):
            return "numéro de carte bancaire communiqué"
    return None


_HOSTISH = re.compile(r"\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})", re.I)
# Adresses web écrites en texte brut (hors href/src) : mêmes règles que les liens (G3).
_TEXT_URL = re.compile(r"(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)[^\s<>\"']+", re.I)


def _host_ok(host: str) -> bool:
    if not host or "xn--" in host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return not any(host == s or host.endswith("." + s) for s in _SHORTENERS)


def _same_site(shown: str, real: str) -> bool:
    return shown == real or real.endswith("." + shown) or shown.endswith("." + real)


class _EmailScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.urls, self.anchors = set(), [], []
        self._href, self._text = None, []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag.lower())
        self.urls += [v for k, v in attrs if k.lower() in ("href", "src") and v]
        if tag.lower() == "a":
            self._href = dict((k.lower(), v) for k, v in attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            self.anchors.append((self._href, "".join(self._text)))
            self._href, self._text = None, []


def _assert_safe_email(subject: str, html: str, contextual: bool = False) -> None:
    scan = _EmailScan()
    scan.feed(html)
    if scan.tags & {"form", "input", "textarea", "select"}:
        raise ValueError("No forms or input fields in email (G2)")
    body = f"{subject}\n{html}".lower()
    for p in _CRED_ASK:
        if contextual and p in _GENERIC_TERMS:
            continue
        if p in body:
            raise ValueError(f"Email asks the recipient for credentials: {p!r} (G2)")
    if contextual:
        issue = contextual_sensitive_issue(unescape(re.sub(r"<[^>]+>", " ", f"{subject}\n{html}")))
        if issue:
            raise ValueError(f"Contenu sensible : {issue} (G2)")
    for url in scan.urls:
        low = url.strip().lower()
        if low.startswith(("mailto:", "tel:", "cid:", "#")):
            continue
        if not low.startswith("https://"):
            raise ValueError(f"Email links/assets must be absolute https: {url!r} (G3)")
        host = urlparse(low).hostname or ""
        if not _host_ok(host) or urlparse(low).username is not None:
            raise ValueError(f"Shortened, numeric-host or credential-bearing URL: {url!r} (G3)")
    visible = unescape(re.sub(r"<[^>]+>", " ", f"{subject}\n{html}"))
    for m in _TEXT_URL.finditer(visible):
        raw = m.group(0).rstrip(".,;:!?)»")
        low = raw.lower()
        if low.startswith("www."):
            low = "https://" + low
        if not low.startswith("https://"):
            raise ValueError(f"Plain-text address must be https: {raw!r} (G3)")
        parsed = urlparse(low)
        if not _host_ok(parsed.hostname or "") or parsed.username is not None:
            raise ValueError(f"Shortened, numeric-host or credential-bearing plain-text URL: {raw!r} (G3)")
    for href, text in scan.anchors:
        real = urlparse(href.strip().lower()).hostname or ""
        if not real:
            continue
        for m in _HOSTISH.finditer(text):
            if not _same_site(m.group(1).lower(), real):
                raise ValueError(f"Anchor text {m.group(1)!r} != real link host {real!r} (G3)")


def _provider_error(code: int, text: str) -> dict:
    kind = "temporary" if code in (408, 425, 429) or code >= 500 else "refused"
    return {"id": None, "kind": kind, "error": f"HTTP {code} : {text[:200]}"}


async def _send_resend(*, to: str, subject: str, html: str, reply_to: str = None, idempotency_key: str = None) -> dict:
    if not EMAIL_FROM_ADDRESS:
        return {"id": None, "kind": "refused", "error": "EMAIL_FROM_ADDRESS non configurée."}
    payload = {"from": f"{EMAIL_FROM_NAME} <{EMAIL_FROM_ADDRESS}>", "to": [to], "subject": subject, "html": html}
    if reply_to or EMAIL_REPLY_TO:
        payload["reply_to"] = reply_to or EMAIL_REPLY_TO
    headers = {"Authorization": f"Bearer {RESEND_API_KEY}"}
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key[:256]  # Resend ignore un 2e envoi identique sous 24 h
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            for attempt in (1, 2):
                resp = await client.post(RESEND_URL, headers=headers, json=payload)
                if resp.status_code != 429 or attempt == 2:
                    break
                # Limite de débit Resend : une seule nouvelle tentative, après le délai indiqué (max 2 s).
                try:
                    wait = min(float(resp.headers.get("retry-after", "1")), 2.0)
                except ValueError:
                    wait = 1.0
                await asyncio.sleep(max(wait, 0.5))
        if resp.status_code >= 400:
            logger.error(f"Email send error (Resend): HTTP {resp.status_code} {resp.text[:300]}")
            return _provider_error(resp.status_code, resp.text)
        eid = resp.json().get("id")
        return {"id": eid} if eid else {"id": None, "kind": "temporary", "error": "Réponse du fournisseur sans identifiant."}
    except Exception as e:
        logger.error(f"Email send error (Resend): {type(e).__name__}")
        return {"id": None, "kind": "temporary", "error": type(e).__name__}


async def send_email_result(*, to: str, subject: str, html: str, reply_to: str = None, contextual: bool = False,
                            idempotency_key: str = None) -> dict:
    """{"id"} si accepté, sinon {"kind": refused_local|refused|temporary, "error"}."""
    if local_demo_enabled():
        return {"id": None, "kind": "refused_local", "error": "E-mails désactivés en mode démo local."}
    try:
        _assert_safe_email(subject, html, contextual=contextual)
    except ValueError as e:
        return {"id": None, "kind": "refused_local", "error": str(e)}
    if RESEND_API_KEY:
        return await _send_resend(to=to, subject=subject, html=html, reply_to=reply_to, idempotency_key=idempotency_key)
    payload = {"to": [to], "subject": subject, "html": html, "from_name": EMAIL_FROM_NAME}
    if reply_to or EMAIL_REPLY_TO:
        payload["contact_email"] = reply_to or EMAIL_REPLY_TO
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{EMAIL_BASE_URL}/api/v1/email/send",
                headers={"X-Email-Key": EMAIL_KEY},
                json=payload,
            )
        resp.raise_for_status()
        eid = resp.json().get("id")
        return {"id": eid} if eid else {"id": None, "kind": "temporary", "error": "Réponse du fournisseur sans identifiant."}
    except httpx.HTTPStatusError as e:
        logger.error(f"Email send error: HTTP {e.response.status_code} {e.response.text[:300]}")
        return _provider_error(e.response.status_code, e.response.text)
    except Exception as e:
        logger.error(f"Email send error: {str(e)}")
        return {"id": None, "kind": "temporary", "error": type(e).__name__}


async def send_email(*, to: str, subject: str, html: str, reply_to: str = None):
    _assert_safe_email(subject, html)
    return (await send_email_result(to=to, subject=subject, html=html, reply_to=reply_to)).get("id")


def _review_block(review: dict) -> str:
    if not review:
        return ""
    return (
        '<table role="presentation" width="100%" style="background:#F2EDE4;border-radius:12px;margin:24px 0 8px">'
        '<tr><td style="padding:22px 24px">'
        f'<p style="color:#1E3A2B;font-size:17px;font-weight:bold;margin:0 0 8px">{escape(review["email_title"])}</p>'
        f'<p style="color:#2C332E;font-size:14px;line-height:1.6;margin:0 0 16px">{escape(review["email_text"])}</p>'
        f'<a href="{escape(review["url"])}" style="background:#D4A359;color:#1E3A2B;text-decoration:none;padding:11px 22px;'
        f'border-radius:12px;font-size:14px;font-weight:bold;display:inline-block">{escape(review["email_button"])}</a>'
        '</td></tr></table>'
    )


def review_rejected_html(*, name: str, reason: str, detail: str = "") -> str:
    extra = f'<p style="color:#2C332E;font-size:15px;line-height:1.6">Précision : {escape(detail)}</p>' if detail else ""
    return (
        '<table role="presentation" width="100%" style="background:#FAF8F5;padding:32px 0;font-family:Arial,Helvetica,sans-serif">'
        '<tr><td align="center"><table role="presentation" width="560" style="background:#FFFFFF;border:1px solid #E2DDD5;border-radius:16px;overflow:hidden">'
        '<tr><td style="background:#1E3A2B;padding:24px 32px"><span style="color:#FAF8F5;font-size:20px;font-weight:bold">La Maison d\'Auben</span></td></tr>'
        '<tr><td style="padding:32px">'
        f'<p style="color:#2C332E;font-size:15px;line-height:1.6">Bonjour {escape(name)},</p>'
        '<p style="color:#2C332E;font-size:15px;line-height:1.6">Merci d\'avoir pris le temps de partager votre témoignage. '
        f'Après examen, nous ne pouvons pas le publier pour le motif suivant : <strong>{escape(reason)}</strong>.</p>{extra}'
        '<p style="color:#626D66;font-size:13px;line-height:1.6">Nos règles de modération ne refusent jamais un avis parce qu\'il est critique. '
        'Vous pouvez nous écrire depuis la page Contact du site pour toute question, ou pour demander la suppression de votre témoignage et de vos données.</p>'
        '<p style="font-size:12px;color:#888;margin-top:24px">Envoyé par La Maison d\'Auben.</p>'
        '</td></tr></table></td></tr></table>'
    )


def order_confirmation_html(*, product_name: str, amount: float, currency: str, download_url: str, order_id: str,
                            withdrawal_consent: dict = None, review: dict = None) -> str:
    money = f"{amount:.2f} {currency.upper()}".replace(".", ",")
    waiver = ""
    if withdrawal_consent:
        waiver = (
            '<p style="color:#626D66;font-size:12px;line-height:1.6;border-top:1px solid #E2DDD5;padding-top:14px">'
            f'Confirmation : lors de votre commande ({escape(withdrawal_consent.get("accepted_at", ""))}), vous avez coché la mention suivante : '
            f'« {escape(withdrawal_consent.get("text", ""))} » (version {escape(withdrawal_consent.get("text_version", ""))}). '
            'Vos garanties légales de conformité restent applicables.</p>'
        )
    return (
        '<table role="presentation" width="100%" style="background:#FAF8F5;padding:32px 0;font-family:Arial,Helvetica,sans-serif">'
        '<tr><td align="center">'
        '<table role="presentation" width="560" style="background:#FFFFFF;border:1px solid #E2DDD5;border-radius:16px;overflow:hidden">'
        '<tr><td style="background:#1E3A2B;padding:28px 32px">'
        '<span style="color:#FAF8F5;font-size:22px;font-weight:bold">La Maison d\'Auben</span><br>'
        '<span style="color:#87A987;font-size:13px">L\'aubaine pour mieux s\'organiser.</span>'
        '</td></tr>'
        '<tr><td style="padding:32px">'
        '<h1 style="color:#1E3A2B;font-size:22px;margin:0 0 12px">Merci pour votre achat 🌿</h1>'
        f'<p style="color:#2C332E;font-size:15px;line-height:1.6">Votre commande <strong>{escape(order_id)}</strong> est confirmée. '
        f'Vous pouvez dès maintenant télécharger votre produit.</p>'
        '<table role="presentation" width="100%" style="background:#EAF0EC;border-radius:12px;margin:20px 0">'
        f'<tr><td style="padding:18px 20px;color:#1E3A2B;font-size:15px"><strong>{escape(product_name)}</strong><br>'
        f'<span style="color:#3B6B4C;font-size:14px">Montant payé : {money}</span></td></tr></table>'
        f'<p style="text-align:center;margin:28px 0"><a href="{escape(download_url)}" '
        'style="background:#1E3A2B;color:#FAF8F5;text-decoration:none;padding:14px 28px;border-radius:12px;font-size:15px;font-weight:bold;display:inline-block">'
        'Télécharger mon produit</a></p>'
        '<p style="color:#626D66;font-size:13px;line-height:1.6">Ce lien de téléchargement est personnel et sécurisé. '
        'Conservez cet e-mail : il vous permet de récupérer votre fichier à tout moment.</p>'
        f'{waiver}'
        f'{_review_block(review)}'
        '<p style="font-size:12px;color:#888;margin-top:24px">Envoyé par La Maison d\'Auben. '
        'Nous ne vous demanderons jamais votre mot de passe ou vos informations bancaires par e-mail.</p>'
        '</td></tr></table></td></tr></table>'
    )


def owner_sale_notification_html(*, product_name: str, amount: float, currency: str, customer_email: str, order_id: str) -> str:
    money = f"{amount:.2f} {currency.upper()}".replace(".", ",")
    return (
        '<table role="presentation" width="100%" style="background:#FAF8F5;padding:32px 0;font-family:Arial,Helvetica,sans-serif">'
        '<tr><td align="center">'
        '<table role="presentation" width="520" style="background:#FFFFFF;border:1px solid #E2DDD5;border-radius:16px;overflow:hidden">'
        '<tr><td style="background:#1E3A2B;padding:24px 32px">'
        '<span style="color:#FAF8F5;font-size:20px;font-weight:bold">La Maison d\'Auben</span><br>'
        '<span style="color:#87A987;font-size:13px">Notification de vente</span>'
        '</td></tr>'
        '<tr><td style="padding:28px 32px">'
        '<h1 style="color:#1E3A2B;font-size:20px;margin:0 0 12px">Nouvelle vente 🎉</h1>'
        '<table role="presentation" width="100%" style="border-collapse:collapse;font-size:15px;color:#2C332E">'
        f'<tr><td style="padding:8px 0;color:#626D66">Produit</td><td style="padding:8px 0;text-align:right"><strong>{escape(product_name)}</strong></td></tr>'
        f'<tr><td style="padding:8px 0;color:#626D66">Montant</td><td style="padding:8px 0;text-align:right"><strong>{money}</strong></td></tr>'
        f'<tr><td style="padding:8px 0;color:#626D66">Client</td><td style="padding:8px 0;text-align:right">{escape(customer_email)}</td></tr>'
        f'<tr><td style="padding:8px 0;color:#626D66">Commande</td><td style="padding:8px 0;text-align:right">{escape(order_id)}</td></tr>'
        '</table>'
        '<p style="color:#626D66;font-size:13px;line-height:1.6;margin-top:20px">Retrouvez le détail dans votre tableau de bord administrateur.</p>'
        '</td></tr></table></td></tr></table>'
    )
