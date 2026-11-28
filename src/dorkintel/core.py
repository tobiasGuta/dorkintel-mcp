"""Local policy and query compilation. No target network access."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import ipaddress
import json
import re
from urllib.parse import urlsplit, urlunsplit

PRESETS = {
    "documentation": '"documentation"',
    "developer_guides": '"developer guide"',
    "api_documentation": '"API documentation"',
    "release_notes": '"release notes"',
    "security_policy": '"security policy"',
    "public_advisories": '"security advisory"',
    "support": '"help center"',
}
PROVIDERS = ("brave", "google", "searxng_google", "searxng_bing",
             "searxng_duckduckgo", "searxng_brave")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")


def host_name(value: str) -> str:
    if not isinstance(value, str) or not value.isascii():
        raise ValueError("Use an ASCII DNS hostname (punycode if needed)")
    host = value.lower()
    if len(host) > 253 or "." not in host or not all(
        LABEL.fullmatch(x) for x in host.split(".")
    ) or not re.search(r"[a-z]", host.split(".")[-1]):
        raise ValueError("Invalid exact DNS hostname")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return host
    raise ValueError("IP addresses are not supported")


@dataclass(frozen=True)
class Scope:
    allowed: frozenset[str]
    excluded: frozenset[str]
    reference: str
    expires: datetime
    digest: str

    @classmethod
    def load(cls, path: Path) -> "Scope":
        with path.open('rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("Scope configuration too large")
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError('Invalid scope JSON') from exc
        if not isinstance(data, dict):
            raise ValueError("Expected scope object")
        allow, deny = data.get("allowed_hosts"), data.get("excluded_hosts", [])
        if not isinstance(allow, list) or not allow or not isinstance(deny, list):
            raise ValueError("Scope requires explicit host lists")
        ref = data.get("authorization_reference")
        if not isinstance(ref, str) or not ref.strip() or len(ref) > 500:
            raise ValueError("Authorization reference required")
        expiry_text = data.get("expires_at")
        if not isinstance(expiry_text, str):
            raise ValueError("Expiry must be an ISO timestamp")
        expiry = datetime.fromisoformat(expiry_text.replace("Z", "+00:00"))
        if expiry.tzinfo is None:
            raise ValueError("Expiry must include timezone")
        scope = cls(frozenset(map(host_name, allow)),
                    frozenset(map(host_name, deny)), ref, expiry,
                    hashlib.sha256(raw).hexdigest())
        scope.check_expiry()
        return scope

    def check_expiry(self):
        if self.expires <= datetime.now(timezone.utc):
            raise ValueError("Scope authorization expired")

    def permits(self, host: str) -> bool:
        self.check_expiry()
        host = host_name(host)
        return host in self.allowed and host not in self.excluded

    def require(self, host: str) -> str:
        host = host_name(host)
        if not self.permits(host):
            raise ValueError("Host not in explicit authorized scope")
        return host


def compile_query(scope: Scope, host: str, preset: str, provider: str,
                  filetype: str = "") -> dict:
    host = scope.require(host)
    if preset not in PRESETS or provider not in PROVIDERS:
        raise ValueError("Unsupported preset or provider")
    if filetype not in ("", "pdf"):
        raise ValueError("Only PDF document filtering is supported")
    if filetype and provider not in ("brave", "google", "searxng_google"):
        raise ValueError("PDF operator not qualified for this provider")
    q = f"site:{host} {PRESETS[preset]}"
    if filetype:
        q += " filetype:pdf"
    return {"host": host, "provider": provider, "preset": preset,
            "query": q, "scope_digest": scope.digest,
            "operator_fidelity": "unverified", "filetype": filetype}


def project_url(raw: str, scope: Scope, host: str) -> str | None:
    """Return a safe, exact-host URL projection, not a verified target."""
    if not isinstance(raw, str) or len(raw) > 4096 or not raw.isascii():
        return None
    if any(ord(c) <= 32 or ord(c) == 127 for c in raw) or "\\" in raw:
        return None
    try:
        p = urlsplit(raw)
        if p.scheme not in ("https", "http") or not p.hostname:
            return None
        if p.username is not None or p.password is not None:
            return None
        h = host_name(p.hostname)
        if h != host or not scope.permits(h):
            return None
        if p.port not in (None, 443 if p.scheme == "https" else 80):
            return None
        if p.netloc.lower() not in (h, f"{h}:{443 if p.scheme == 'https' else 80}"):
            return None
        return urlunsplit((p.scheme, h, p.path or "/", "", ""))
    except ValueError:
        return None
