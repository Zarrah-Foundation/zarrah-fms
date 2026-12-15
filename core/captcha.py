"""Google reCAPTCHA v2 verification for public forms.

The contact form only enforces CAPTCHA when ``CONTACT_CAPTCHA_ENABLED`` is
true. Enabling it without both keys fails closed: submissions are refused
instead of silently falling back to an unprotected form. Keys come from the
server environment only and are never stored in the database or the repo.
"""

from __future__ import annotations

import ipaddress
import logging
from urllib.parse import urlparse

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

DEFAULT_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"


def contact_captcha_enabled() -> bool:
    return bool(getattr(settings, "CONTACT_CAPTCHA_ENABLED", False))


def contact_captcha_site_key() -> str:
    return (getattr(settings, "RECAPTCHA_SITE_KEY", "") or "").strip()


def _secret_key() -> str:
    return (getattr(settings, "RECAPTCHA_SECRET_KEY", "") or "").strip()


def contact_captcha_configured() -> bool:
    """True only when the widget can render *and* the server can verify."""
    return bool(contact_captcha_site_key() and _secret_key())


def _normalise_host(host: str) -> str:
    host = (host or "").strip().lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def _expected_hosts() -> set[str]:
    hosts: set[str] = set()
    site_host = urlparse(getattr(settings, "SITE_URL", "") or "").hostname
    if site_host:
        hosts.add(_normalise_host(site_host))
    for host in getattr(settings, "ALLOWED_HOSTS", []) or []:
        if host and host != "*" and not host.startswith("."):
            hosts.add(_normalise_host(host))
    return hosts


def client_ip(request) -> str | None:
    """Best-effort visitor IP for Google's optional ``remoteip`` field."""
    candidates = [
        request.META.get("HTTP_CF_CONNECTING_IP", ""),
        request.META.get("REMOTE_ADDR", ""),
    ]
    for candidate in candidates:
        candidate = (candidate or "").strip()
        if not candidate:
            continue
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            continue
    return None


def verify_contact_captcha(token: str | None, remote_ip: str | None = None) -> bool:
    """Verify a reCAPTCHA response token with Google, server-side.

    Returns False for a missing token, missing keys, a network/HTTP error,
    a non-success response, or a response issued for a different hostname.
    The token and secret are never logged.
    """
    token = (token or "").strip()
    secret = _secret_key()
    if not token or not secret or not contact_captcha_site_key():
        return False

    payload = {"secret": secret, "response": token}
    if remote_ip:
        payload["remoteip"] = remote_ip

    verify_url = getattr(settings, "RECAPTCHA_VERIFY_URL", "") or DEFAULT_VERIFY_URL
    timeout = getattr(settings, "RECAPTCHA_VERIFY_TIMEOUT", 5)
    try:
        response = requests.post(verify_url, data=payload, timeout=timeout)
        response.raise_for_status()
        result = response.json()
    except (requests.RequestException, ValueError):
        logger.warning("reCAPTCHA verification request failed", exc_info=True)
        return False

    if not isinstance(result, dict) or result.get("success") is not True:
        logger.info(
            "reCAPTCHA verification rejected: %s",
            result.get("error-codes") if isinstance(result, dict) else "bad response",
        )
        return False

    hostname = _normalise_host(str(result.get("hostname") or ""))
    expected = _expected_hosts()
    if hostname and expected and hostname not in expected:
        logger.warning("reCAPTCHA hostname mismatch: %s", hostname)
        return False

    return True
