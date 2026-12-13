"""One small WebDAV client for folder sources and backup targets (PROPFIND, GET, PUT, MKCOL, MOVE, DELETE).

Answers of the server are not trusted: an `href` is only followed when it has the same origin as the configured folder
and lies below its path, so a server cannot send Docs (with the stored password) to another host or folder."""
import posixpath
from dataclasses import dataclass
from urllib.parse import quote, unquote, urljoin, urlparse
from xml.etree import ElementTree

import httpx

from . import safexml
from .commands import CommandError
from .net import same_origin

NS = {"d": "DAV:"}


@dataclass
class Entry:
    url: str
    name: str
    is_dir: bool
    size: int | None = None
    modified: str | None = None


class Client:
    def __init__(self, base: str, auth: tuple[str, str] | None = None, timeout: float = 120, session=None):
        self.base = base.rstrip("/") + "/"
        self.auth = auth
        self.timeout = timeout
        self.session = session  # for the allowlist of internal hosts (S14)

    def inside(self, url: str) -> bool:
        if not same_origin(self.base, url):
            return False
        path = posixpath.normpath(unquote(urlparse(url).path))
        root = posixpath.normpath(unquote(urlparse(self.base).path))
        return path == root or path.startswith(root.rstrip("/") + "/")

    def request(self, method: str, url: str, ok_extra: tuple[int, ...] = (), **kw) -> httpx.Response:
        if not self.inside(url):
            raise CommandError(f"WebDAV: {url} is outside the configured folder.", 502, code="webdav_outside")
        from .net import request
        r = request(method, url, self.session, auth=self.auth, timeout=self.timeout, follow_redirects=False, **kw)
        if r.status_code >= 400 and r.status_code not in ok_extra:
            raise CommandError(f"WebDAV answers {r.status_code} for {method} {url}.", 502, code="webdav_error")
        return r

    def url(self, *parts: str) -> str:
        return self.base + "/".join(quote(p) for p in parts)

    def list(self, url: str | None = None) -> list[Entry]:
        """The entries directly in a folder (Depth 1), without the folder itself and without anything outside."""
        url = url or self.base
        r = self.request("PROPFIND", url, headers={"Depth": "1"})
        out = []
        try:
            listing = safexml.parse(r.content)  # no DTD, no entities (the answer comes from another server)
        except (safexml.Refused, ElementTree.ParseError) as exc:
            raise CommandError(f"WebDAV answers with a listing that cannot be read: {exc}"[:300], 502, code="webdav_error") from None
        for resp in listing.findall("d:response", NS):
            href = (resp.findtext("d:href", default="", namespaces=NS) or "").strip()
            full = urljoin(url, href)
            if not self.inside(full) or full.rstrip("/") == url.rstrip("/"):
                continue
            is_dir = resp.find(".//d:resourcetype/d:collection", NS) is not None
            size = resp.findtext(".//d:getcontentlength", default=None, namespaces=NS)
            out.append(Entry(url=full, name=posixpath.basename(unquote(urlparse(full).path).rstrip("/")), is_dir=is_dir,
                             size=int(size) if size and size.isdigit() else None,
                             modified=resp.findtext(".//d:getlastmodified", default=None, namespaces=NS)))
        return out

    def get(self, url: str) -> bytes:
        return self.request("GET", url).content

    def put(self, url: str, data: bytes) -> None:
        self.request("PUT", url, content=data)

    def mkcol(self, url: str) -> None:
        self.request("MKCOL", url, ok_extra=(405,))

    def delete(self, url: str) -> None:
        self.request("DELETE", url, ok_extra=(404,))

    def move(self, url: str, dest: str) -> None:
        if not self.inside(dest):
            raise CommandError(f"WebDAV: {dest} is outside the configured folder.", 502, code="webdav_outside")
        self.request("MOVE", url, headers={"Destination": dest, "Overwrite": "F"})
