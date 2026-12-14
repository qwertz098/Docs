"""Outgoing requests to addresses people type in (webhook, ntfy, IMAP, WebDAV, import APIs): internal addresses
(loopback, private networks, link-local, the container network) are refused unless an administrator allowed the host
(S14, SSRF). The allowlist: DOCS_ALLOW_INTERNAL_HOSTS (comma separated host names, addresses or networks) plus
Settings › Sources › Addresses in the home network (`network.save`)."""
import ipaddress
import os
import socket
from urllib.parse import urlparse

import httpcore
import httpx
from sqlalchemy.orm import Session

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

KEY = "network"


def parse_ip(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """An IP address in any spelling a resolver accepts: 10.0.0.1, ::1, but also 134744072, 0x7f000001, 127.1."""
    host = (host or "").strip().strip("[]")
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    if host and all(c in "0123456789abcdefxABCDEFX." for c in host) and any(c.isdigit() for c in host):
        try:
            return ipaddress.ip_address(socket.inet_aton(host))
        except OSError:
            return None
    return None


def internal_ip(ip) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not ip.is_global or ip.is_multicast


def _allowlist(session: Session | None) -> list[str]:
    items = [x.strip().lower() for x in os.environ.get("DOCS_ALLOW_INTERNAL_HOSTS", "").split(",") if x.strip()]
    if session is not None:
        row = session.get(m.Setting, KEY)
        items += [str(x).strip().lower() for x in ((row.value or {}).get("allow_internal") or [] if row else []) if str(x).strip()]
    return items


def _allowed(host: str, ips: list, allow: list[str]) -> bool:
    host = host.lower().rstrip(".")
    for a in allow:
        if a == host:
            return True
        try:
            net = ipaddress.ip_network(a, strict=False)
        except ValueError:
            continue
        if ips and all(ip in net for ip in ips):
            return True
    return False


def _resolve(host: str) -> list:
    ip = parse_ip(host)
    if ip is not None:
        return [ip]
    try:
        ips = list(dict.fromkeys(ipaddress.ip_address(str(a[4][0]).split("%")[0]) for a in socket.getaddrinfo(host, None)))
    except (OSError, ValueError, UnicodeError):
        ips = []
    if host.lower() == "localhost" or host.lower().endswith(".localhost"):
        ips = ips or [ipaddress.ip_address("127.0.0.1")]
    return ips


def _check_ips(host: str, ips: list, allow: list[str]) -> None:
    if any(internal_ip(x) for x in ips) and not _allowed(host, ips, allow):
        raise CommandError(f"{host} is an internal address; an administrator has to allow it first (Settings › Sources › Addresses in the home network, or "
                           "DOCS_ALLOW_INTERNAL_HOSTS).", 400, code="internal_address", host=host)


def check_host(host: str, session: Session | None = None, resolve: bool = True) -> None:
    """Raise CommandError(code internal_address) when `host` is (or resolves to) an internal address that is not allowed.
    A name that cannot be resolved now passes (the connection will fail on its own; `client` connects only to an
    address it checked)."""
    host = (host or "").strip().strip("[]")
    if not host:
        raise CommandError("An address is missing.", 400)
    ips = _resolve(host) if resolve or parse_ip(host) is not None else []
    _check_ips(host, ips, _allowlist(session))


# --- connecting to the address that was checked (S14: no second name lookup between check and request) --------------

class _PinnedBackend(httpcore.SyncBackend):
    """Resolves the host once, checks every address and connects to a checked one. TLS still verifies the host name
    (httpcore passes the request's host as server_hostname), so only the address lookup is pinned."""

    def __init__(self, allow: list[str]):
        self.allow = allow

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        name = str(host).strip("[]")
        ips = _resolve(name)
        if not ips:
            raise httpcore.ConnectError(f"{name} cannot be resolved")
        _check_ips(name, ips, self.allow)
        return super().connect_tcp(str(ips[0]), port, timeout, local_address, socket_options)


def checked_ip(host: str, session: Session | None = None) -> str:
    """Resolve `host` once, check every address and return one to connect to (IMAP). A name that cannot be resolved is
    refused here: a later lookup could answer differently (S14)."""
    name = (host or "").strip().strip("[]")
    if not name:
        raise CommandError("An address is missing.", 400)
    ips = _resolve(name)
    if not ips:
        raise CommandError(f"{name} cannot be resolved.", 502, code="unresolvable", host=name)
    _check_ips(name, ips, _allowlist(session))
    return str(ips[0])


def pinned_transport(session: Session | None = None, **kw) -> httpx.HTTPTransport:
    """An httpx transport whose connections go only to addresses that passed the internal-address check."""
    t = httpx.HTTPTransport(**kw)
    pool = getattr(t, "_pool", None)
    if isinstance(pool, httpcore.ConnectionPool):
        pool._network_backend = _PinnedBackend(_allowlist(session))
    return t


def client(session: Session | None = None, **kw) -> httpx.Client:
    """httpx.Client for addresses people typed in (webhook, ntfy, WebDAV, import APIs). Proxies from the environment
    keep working; then the proxy resolves the name."""
    return httpx.Client(transport=pinned_transport(session), **kw)


def request(method: str, url: str, session: Session | None = None, **kw) -> httpx.Response:
    timeout = kw.pop("timeout", 30)
    with client(session, timeout=timeout, follow_redirects=kw.pop("follow_redirects", False)) as c:
        return c.request(method, url, **kw)


def check_url(url: str, session: Session | None = None) -> None:
    u = urlparse(url or "")
    if u.scheme not in ("http", "https") or not u.hostname:
        raise CommandError("The address starts with http:// or https://", 400, code="bad_url")
    check_host(u.hostname, session)


def same_origin(base: str, url: str) -> bool:
    a, b = urlparse(base), urlparse(url)
    return (a.scheme, (a.hostname or "").lower(), a.port) == (b.scheme, (b.hostname or "").lower(), b.port)


# --- commands (administrators) ---------------------------------------------------------------------------------------

class NetworkOut(s.BaseModel):
    allow_internal: list[str] = s.Field([], description="Internal hosts, addresses or networks Docs may reach for "
                                        "webhooks, ntfy, IMAP, WebDAV and import APIs (e.g. nas.home.arpa, 192.168.1.10, 10.0.0.0/8)")
    from_env: list[str] = s.Field([], description="Set in DOCS_ALLOW_INTERNAL_HOSTS (read only)")


class NetworkIn(s.BaseModel):
    allow_internal: list[str] = []


@command("network.settings", "Internal hosts Docs may reach (webhooks, ntfy, IMAP, WebDAV, import)", input=s.Empty, output=NetworkOut,
         method="GET", path="/network", admin=True)
def get_network(ctx: Context, p: s.Empty) -> NetworkOut:
    row = ctx.session.get(m.Setting, KEY)
    return NetworkOut(allow_internal=list((row.value or {}).get("allow_internal") or []) if row else [],
                      from_env=[x.strip() for x in os.environ.get("DOCS_ALLOW_INTERNAL_HOSTS", "").split(",") if x.strip()])


@command("network.save", "Set the internal hosts Docs may reach (administrators, people only)", input=NetworkIn, output=NetworkOut,
         method="POST", path="/network", kind="write", admin=True, people_only=True)
def save_network(ctx: Context, p: NetworkIn) -> NetworkOut:
    from .auditlog import audit
    clean = sorted({x.strip().lower()[:200] for x in p.allow_internal if x.strip()})[:100]
    row = ctx.session.get(m.Setting, KEY)
    if row is None:
        ctx.session.add(m.Setting(key=KEY, value={"allow_internal": clean}))
    else:
        row.value = {"allow_internal": clean}
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "network_save", None, {"allow_internal": clean})
    return get_network(ctx, s.Empty())
