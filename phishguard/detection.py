"""Local, rule-based URL risk assessment. Submitted URLs are never fetched."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit

_SHORTENER_DOMAINS = {
    "bit.ly",
    "goo.gl",
    "is.gd",
    "ow.ly",
    "t.co",
    "tinyurl.com",
}
_SUSPICIOUS_TERMS = {
    "account",
    "bank",
    "confirm",
    "login",
    "password",
    "secure",
    "signin",
    "update",
    "verify",
    "wallet",
}


def _normalize_url(value: str) -> tuple[str, str, str]:
    if not isinstance(value, str):
        raise ValueError("Enter a URL as text.")

    value = value.strip()
    if not value:
        raise ValueError("Enter a URL to scan.")
    if any(character.isspace() for character in value):
        raise ValueError("URLs cannot contain unescaped whitespace.")

    candidate = value if "://" in value else f"https://{value}"
    try:
        parsed = urlsplit(candidate)
        hostname = parsed.hostname
        parsed.port
    except ValueError as error:
        raise ValueError("Enter a valid URL with a valid port.") from error

    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"} or not hostname or not parsed.netloc:
        raise ValueError("Use a complete HTTP or HTTPS URL with a hostname.")

    hostname = hostname.rstrip(".").lower()
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        try:
            ascii_hostname = hostname.encode("idna").decode("ascii")
        except UnicodeError as error:
            raise ValueError("The URL contains an invalid hostname.") from error
        labels = ascii_hostname.split(".")
        if any(
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            or not re.fullmatch(r"[a-zA-Z0-9-]+", label)
            for label in labels
        ):
            raise ValueError("The URL contains an invalid hostname.")

    normalized = urlunsplit(
        (scheme, parsed.netloc, parsed.path or "/", parsed.query, parsed.fragment)
    )
    return normalized, hostname, scheme


def analyze_url(value: str) -> dict[str, object]:
    """Return a risk score, label, and explanations for a URL."""
    normalized_url, hostname, scheme = _normalize_url(value)
    score = 0
    reasons: list[str] = []

    def add_signal(points: int, reason: str) -> None:
        nonlocal score
        score += points
        reasons.append(reason)

    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        add_signal(35, "The hostname is a raw IP address rather than a domain name.")

    parsed = urlsplit(normalized_url)
    if parsed.username is not None or parsed.password is not None:
        add_signal(35, "The URL contains embedded username or password information.")

    if any(label.startswith("xn--") for label in hostname.split(".")):
        add_signal(20, "The hostname contains an internationalized punycode label.")

    if hostname in _SHORTENER_DOMAINS:
        add_signal(20, "The URL uses a known link-shortening domain.")

    if hostname.count(".") >= 4:
        add_signal(15, "The hostname has an unusually large number of subdomains.")

    if hostname.count("-") >= 2:
        add_signal(10, "The hostname contains multiple hyphens.")

    url_length = len(normalized_url)
    if url_length > 200:
        add_signal(15, "The URL is unusually long.")
    elif url_length > 100:
        add_signal(10, "The URL is longer than typical.")

    if scheme == "http":
        add_signal(10, "The URL does not use HTTPS encryption.")

    searchable_url = f"{hostname}{parsed.path}".lower()
    matched_terms = sorted(
        term
        for term in _SUSPICIOUS_TERMS
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", searchable_url)
    )
    if matched_terms:
        add_signal(
            15,
            "The hostname or path includes sensitive-account wording: "
            + ", ".join(matched_terms)
            + ".",
        )

    if score >= 50:
        risk_level = "high-risk"
    elif score >= 20:
        risk_level = "suspicious"
    else:
        risk_level = "safe"

    if not reasons:
        reasons.append("No common phishing indicators were found by these checks.")

    return {
        "url": normalized_url,
        "hostname": hostname,
        "score": min(score, 100),
        "risk_level": risk_level,
        "reasons": reasons,
    }
