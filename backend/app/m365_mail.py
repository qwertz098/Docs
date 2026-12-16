"""Outlook mail over Microsoft Graph: a mailbox of kind `m365-mail` next to IMAP mailboxes (mail.py). Kristian
2026-12-12: "2 ja" (Outlook mail with categories over Graph).

- **Sign-in and tokens:** the same device-code sign-in, app registration and encrypted refresh token as the Microsoft
  365 file source (m365.py). Scopes: `Mail.Read` when mails are kept, `Mail.ReadWrite` when Docs moves them, marks
  them read or sets a category; plus `User.Read` and `offline_access`. Asking for more rights needs the sign-in again.
- **Rights:** like IMAP mailboxes – every person adds their own mailbox into a space they may write to; who may write
  in its space changes it. Sign-in and sign-out are people only (never an agent).
- **New mails:** one chosen mail folder, read with delta queries (only changes after the first run). Each new mail is
  fetched as MIME (`/messages/{id}/$value`) and taken by exactly the IMAP path (mail.take_message): the mail and its
  attachments as documents, allowed senders, `@name`/`#tag` markers, the shared-inbox address, notes for refused
  attachments. A mail already stored (same Message-ID) is not fetched again.
- **Categories:** Outlook categories become tags (a mapping category → tag, empty = ignore, editable), a flagged mail
  becomes "todo"; an optional "only category" takes only mails with that category.
- **Afterwards:** keep, move to a sub-folder of the watched folder (default `Docs-abgelegt`), mark read, or set a
  category (default `Docs`).
- **Network:** only Microsoft's login and Graph hosts (m365.Graph, pinned transport); no mail content leaves Docs."""
import copy
from datetime import datetime, timezone
from urllib.parse import quote

from sqlalchemy import select

from . import m365
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .mail import FetchOut, MailboxOut, TestOut, _box, _guard, _imap_out, take_message
from .sources import DeviceCodeOut

KIND = "m365-mail"
AFTER = ("keep", "move", "read", "category")
SELECT = "id,internetMessageId,categories,flag,isRead,subject"
MAX_MESSAGE = 150 * 1024 * 1024  # Graph allows up to 150 MB per mail
MAX_PAGES = 20
MAX_KEPT = 20000
DONE_KEPT = 5000


class M365MailIn(s.BaseModel):
    id: str | None = s.Field(None, description="Empty to create")
    name: str
    client_id: str | None = s.Field(None, description="Application (client) id of your own app registration (default DOCS_M365_CLIENT_ID)")
    tenant: str | None = s.Field(None, description="common | organizations | consumers | tenant id or domain (default DOCS_M365_TENANT)")
    after: str = s.Field("keep", description="keep | move (to the sub-folder move_to) | read (mark read) | category (set the category)")
    move_to: str = s.Field("Docs-abgelegt", description="Sub-folder of the watched folder for after = move")
    category: str = s.Field("Docs", description="Category to set for after = category")
    only_category: str | None = s.Field(None, description="Optional: only mails with this Outlook category")
    categories: dict[str, str] = s.Field({}, description="Outlook category -> tag name (empty: ignore); unmapped categories keep their name")
    sync_tags: bool = s.Field(True, description="Categories -> tags, flagged -> todo")
    store_mail: bool | None = s.Field(None, description="Keep every mail itself as a document (.eml); off: only the attachments, the "
                                                          "mail text as their note, the mail itself only with the marker #mail. Empty: off "
                                                          "for a new mailbox, unchanged for an existing one")
    interval_min: int = s.Field(15, ge=1)
    enabled: bool = False
    space_id: str | None = s.Field(None, description="Space its documents go to; default the personal space")
    tags: list[str] = s.Field([], description="Tags for every document from this mailbox (e.g. Sent Items: outgoing)")


class MailFolderOut(s.BaseModel):
    id: str
    name: str
    children: int = 0
    total: int | None = None
    unread: int | None = None


class MailFoldersOut(s.BaseModel):
    folder_id: str | None = s.Field(None, description="The folder shown; empty: the top level")
    path: str | None = None
    parent_id: str | None = None
    folders: list[MailFolderOut] = []


class MailFoldersIn(s.BaseModel):
    id: str
    folder_id: str | None = None


class MailFolderIn(s.BaseModel):
    id: str
    folder_id: str


def out(b: m.Mailbox) -> MailboxOut:
    o = _imap_out(b)
    st = b.m365 or {}
    o.kind = KIND
    o.m365 = {"client_id": st.get("client_id") or "", "tenant": st.get("tenant") or "common", "cloud": m365.cloud(),
              "signed_in": bool(b.password_enc), "account": b.username, "signin_pending": bool(st.get("device")),
              "writes": "ReadWrite" in (st.get("scope") or ""), "folder_id": st.get("folder_id"), "after": st.get("after", "keep"),
              "move_to": st.get("move_to") or "Docs-abgelegt", "category": st.get("category") or "Docs",
              "only_category": st.get("only_category"), "categories": st.get("categories") or {},
              "seen_categories": sorted(st.get("seen_categories") or [])[:200]}
    return o


def _mine(ctx: Context, box_id: str) -> m.Mailbox:
    from . import auth
    b = _box(ctx.session, box_id)
    if b.kind != KIND:
        raise CommandError("This is not a Microsoft 365 mailbox.", 400, code="not_m365")
    auth.require(ctx, b.space_id, write=True)
    return b


def _clean(name: str, default: str) -> str:
    return " ".join((name or "").split())[:80] or default


# --- commands ----------------------------------------------------------------------------------------------------------

@command("mailbox.m365_save", "Create or change an Outlook mailbox over Microsoft Graph (Microsoft 365)", input=M365MailIn,
         output=MailboxOut, method="POST", path="/mailboxes/m365", kind="propose")
def save(ctx: Context, p: M365MailIn) -> MailboxOut:
    _guard()
    from . import auth
    from .auditlog import audit
    if p.after not in AFTER:
        raise CommandError("after: keep, move, read or category.")
    if not p.name.strip():
        raise CommandError("Please enter a name.")
    b = _box(ctx.session, p.id) if p.id else m.Mailbox()
    if p.id:
        if b.kind != KIND:
            raise CommandError("An IMAP mailbox stays one; create a new mailbox for Microsoft 365.", 400, code="kind_fixed")
        auth.require(ctx, b.space_id, write=True)
    d = m365.defaults()
    client_id, tenant = m365.check_settings(p.client_id or d["client_id"], p.tenant or d["tenant"])
    st = m365.state(b)
    again = (st.get("client_id"), st.get("tenant")) != (client_id, tenant) or \
        (m365.needs_write(p.after) and "ReadWrite" not in (st.get("scope") or "ReadWrite"))
    if again and b.password_enc:
        m365.sign_out(b)
        st = m365.state(b)
    if st.get("move_to") != _clean(p.move_to, "Docs-abgelegt"):
        st.pop("move_id", None)
    st.update(mail=True, client_id=client_id, tenant=tenant, after=p.after, move_to=_clean(p.move_to, "Docs-abgelegt"),
              category=_clean(p.category, "Docs"), only_category=_clean(p.only_category or "", "") or None,
              categories={_clean(k, ""): _clean(v, "") for k, v in list(p.categories.items())[:200] if _clean(k, "")})
    b.kind = KIND
    b.m365 = st
    b.name = p.name.strip()[:80]
    _, graph = m365.hosts()
    b.host, b.port, b.security = graph, 443, "ssl"
    b.folder = b.folder or ""
    b.interval_min, b.sync_tags, b.enabled = p.interval_min, p.sync_tags, p.enabled
    from .mail import clean_tags
    b.tags = clean_tags(p.tags)
    b.store_mail = bool(p.store_mail) if p.store_mail is not None or not p.id else b.store_mail  # default off (2026-12-13)
    b.read_only = p.after == "keep"
    b.mark_filed = p.after != "keep"
    b.only_keyword, b.filed_keyword = st["only_category"], st["category"]
    b.space_id = auth.default_space(ctx, p.space_id)
    ctx.session.add(b)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "mailbox_save", None, {"name": b.name, "kind": KIND, "tenant": tenant, "folder": b.folder,
                                                        "after": p.after, "signed_out": bool(again)})
    return out(b)


class SignInState(s.BaseModel):
    status: str = s.Field(description="pending | done | declined | expired")
    mailbox: MailboxOut


@command("mailbox.m365_signin", "Outlook mailbox: start the Microsoft sign-in (device code); people only", input=s.IdIn,
         output=DeviceCodeOut, method="POST", path="/mailboxes/{id}/m365/signin", kind="write", people_only=True)
def signin(ctx: Context, p: s.IdIn) -> DeviceCodeOut:
    from .auditlog import audit
    b = _mine(ctx, p.id)
    o = DeviceCodeOut(**m365.start_signin(ctx.session, b))
    audit(ctx.session, ctx.actor, "m365_signin_start", None, {"mailbox": b.name})
    return o


@command("mailbox.m365_poll", "Outlook mailbox: has the sign-in been completed?", input=s.IdIn, output=SignInState,
         method="POST", path="/mailboxes/{id}/m365/poll", kind="write", people_only=True)
def poll(ctx: Context, p: s.IdIn) -> SignInState:
    from .auditlog import audit
    b = _mine(ctx, p.id)
    status = m365.poll_signin(ctx.session, b)
    if status != "pending":
        audit(ctx.session, ctx.actor, "m365_signin", None, {"mailbox": b.name, "status": status, "account": b.username})
    return SignInState(status=status, mailbox=out(b))


@command("mailbox.m365_signout", "Outlook mailbox: forget the sign-in (the stored token)", input=s.IdIn, output=MailboxOut,
         method="POST", path="/mailboxes/{id}/m365/signout", kind="write", people_only=True)
def signout(ctx: Context, p: s.IdIn) -> MailboxOut:
    from .auditlog import audit
    b = _mine(ctx, p.id)
    m365.sign_out(b)
    audit(ctx.session, ctx.actor, "m365_signout", None, {"mailbox": b.name})
    return out(b)


def _folder(g: m365.Graph, fid: str) -> dict:
    return g.json("GET", f"/me/mailFolders/{quote(fid, safe='')}",
                  params={"$select": "id,displayName,parentFolderId,childFolderCount,totalItemCount,unreadItemCount"})


def _path(g: m365.Graph, fid: str) -> tuple[str, str | None]:
    """'Inbox › Rechnungen' and the parent folder id (None at the top level)."""
    root = g.json("GET", "/me/mailFolders/msgfolderroot", params={"$select": "id"}).get("id")
    names, cur, parent = [], fid, None
    for n in range(8):
        f = _folder(g, cur)
        names.append(str(f.get("displayName") or ""))
        if n == 0:
            parent = f.get("parentFolderId") if f.get("parentFolderId") != root else None
        if not f.get("parentFolderId") or f.get("parentFolderId") == root:
            break
        cur = f["parentFolderId"]
    return " › ".join(reversed(names)), parent


@command("mailbox.m365_folders", "Outlook mailbox: the mail folders (top level, or the sub-folders of one)", input=MailFoldersIn,
         output=MailFoldersOut, method="POST", path="/mailboxes/{id}/m365/folders")
def folders(ctx: Context, p: MailFoldersIn) -> MailFoldersOut:
    b = _mine(ctx, p.id)
    g = m365.Graph(ctx.session, b)
    o = MailFoldersOut()
    path = "/me/mailFolders"
    if p.folder_id:
        o.folder_id = p.folder_id
        o.path, o.parent_id = _path(g, p.folder_id)
        path = f"/me/mailFolders/{quote(p.folder_id, safe='')}/childFolders"
    nxt: str | None = path
    params: dict | None = {"$select": "id,displayName,childFolderCount,totalItemCount,unreadItemCount", "$top": "100"}
    for _ in range(10):
        if not nxt:
            break
        page = g.json("GET", nxt, params=params)
        o.folders += [MailFolderOut(id=str(f["id"]), name=str(f.get("displayName") or "")[:200], children=int(f.get("childFolderCount") or 0),
                                    total=f.get("totalItemCount"), unread=f.get("unreadItemCount")) for f in page.get("value") or []]
        nxt, params = page.get("@odata.nextLink"), None
    return o


@command("mailbox.m365_folder", "Outlook mailbox: take new mails from this folder", input=MailFolderIn, output=MailboxOut,
         method="POST", path="/mailboxes/{id}/m365/folder", kind="propose")
def choose(ctx: Context, p: MailFolderIn) -> MailboxOut:
    from .auditlog import audit
    b = _mine(ctx, p.id)
    g = m365.Graph(ctx.session, b)
    f = _folder(g, p.folder_id)
    path, _ = _path(g, str(f["id"]))
    st = m365.state(b)
    if st.get("folder_id") != str(f["id"]):
        for k in ("delta", "next", "pending", "move_id"):
            st.pop(k, None)
    st["folder_id"] = str(f["id"])
    b.m365 = st
    b.folder = path[:200]
    audit(ctx.session, ctx.actor, "mailbox_save", None, {"name": b.name, "kind": KIND, "folder": b.folder})
    return out(b)


# --- fetching -----------------------------------------------------------------------------------------------------------

def test(ctx: Context, b: m.Mailbox) -> TestOut:
    st = m365.state(b)
    if not st.get("folder_id"):
        raise CommandError("Microsoft 365: choose a mail folder first.", 400, code="m365_no_folder")
    f = _folder(m365.Graph(ctx.session, b), st["folder_id"])
    total = int(f.get("totalItemCount") or 0)
    return TestOut(ok=True, folder=b.folder, messages=total, matching=total, keywords_allowed="ReadWrite" in (st.get("scope") or ""))


def _tags(st: dict, categories: list[str]) -> list[str]:
    mapping = st.get("categories") or {}
    own = (st.get("category") or "Docs").lower() if st.get("after") == "category" else None
    out = []
    for c in categories:
        if own and c.lower() == own:
            continue
        tag = mapping.get(c, c)
        if tag and tag not in out:
            out.append(tag)
    return out


def _move_target(g: m365.Graph, st: dict) -> str:
    if st.get("move_id"):
        return st["move_id"]
    base = f"/me/mailFolders/{quote(st['folder_id'], safe='')}/childFolders"
    name = st.get("move_to") or "Docs-abgelegt"
    safe = name.replace("'", "''")
    hit = g.json("GET", base, params={"$filter": f"displayName eq '{safe}'", "$select": "id"}).get("value") or []
    if hit:
        st["move_id"] = str(hit[0]["id"])
    else:
        r = g.request("POST", base, json={"displayName": name}, ok=(409,))
        if r.status_code == 409:
            hit = g.json("GET", base, params={"$filter": f"displayName eq '{safe}'", "$select": "id"}).get("value") or []
            if not hit:
                raise CommandError(f"Microsoft 365: the folder {name} cannot be created.", 502, code="m365_error")
            st["move_id"] = str(hit[0]["id"])
        else:
            st["move_id"] = str(r.json()["id"])
    return st["move_id"]


def _after(g: m365.Graph, st: dict, mid: str, info: dict) -> None:
    after = st.get("after", "keep")
    msg = f"/me/messages/{quote(mid, safe='')}"
    if after == "move":
        g.request("POST", f"{msg}/move", json={"destinationId": _move_target(g, st)})
    elif after == "read":
        g.request("PATCH", msg, json={"isRead": True})
    elif after == "category":
        cat = st.get("category") or "Docs"
        have = list(info.get("c") or [])
        if cat not in have:
            g.request("PATCH", msg, json={"categories": have + [cat]})


def _sync(g: m365.Graph, st: dict) -> None:
    """Read the delta pages into st["pending"] (mail id -> Message-ID, categories, flagged)."""
    start = f"/me/mailFolders/{quote(st['folder_id'], safe='')}/messages/delta"
    pending: dict[str, dict] = st.get("pending") or {}
    seen: set[str] = set(st.get("seen_categories") or [])
    nxt = st.get("next") or st.get("delta") or start
    params: dict | None = None if (st.get("next") or st.get("delta")) else {"$select": SELECT}
    for _ in range(MAX_PAGES):
        r = g.request("GET", nxt, params=params, headers={"Prefer": "odata.maxpagesize=50"}, ok=(410,))
        params = None
        if r.status_code == 410:  # the delta link expired: start over (stored mails are recognised by Message-ID)
            st.pop("delta", None)
            st.pop("next", None)
            nxt, params = start, {"$select": SELECT}
            continue
        page = r.json()
        for v in page.get("value") or []:
            mid = str(v.get("id") or "")
            if not mid:
                continue
            if "@removed" in v:
                pending.pop(mid, None)
                continue
            cats = [str(c)[:80] for c in v.get("categories") or []][:20]
            seen.update(cats)
            pending[mid] = {"m": (v.get("internetMessageId") or "")[:300] or None, "c": cats,
                            "f": ((v.get("flag") or {}).get("flagStatus") == "flagged")}
        if page.get("@odata.deltaLink"):
            st["delta"] = page["@odata.deltaLink"]
            st.pop("next", None)
            break
        nxt = page.get("@odata.nextLink")
        if not nxt:
            break
        st["next"] = nxt
    st["pending"] = dict(list(pending.items())[-MAX_KEPT:])
    st["seen_categories"] = sorted(seen)[:200]


def fetch(ctx: Context, b: m.Mailbox, limit: int = 100) -> FetchOut:
    from .auditlog import audit
    stats = FetchOut()
    try:
        if not b.password_enc:
            raise CommandError("Microsoft 365: not signed in (Settings › Sources › Sign in).", 400, code="m365_signin_required")
        st = m365.state(b)
        if not st.get("folder_id"):
            raise CommandError("Microsoft 365: choose a mail folder first.", 400, code="m365_no_folder")
        g = m365.Graph(ctx.session, b)
        _sync(g, st)
        _keep(b, st)
        ctx.session.commit()  # the delta position and the waiting mails, before anything is taken
        done: list[str] = st.get("done") or []
        for mid, info in list(st["pending"].items())[:limit]:
            try:
                drop = mid in done or (st.get("only_category") and st["only_category"] not in (info.get("c") or [])) or (
                    info.get("m") and ctx.session.scalars(select(m.MailRef).where(m.MailRef.message_id == info["m"])).first())
                if drop:  # taken before (our own change shows it again), or not for Docs
                    st["pending"].pop(mid, None)
                    _keep(b, st)
                    ctx.session.commit()
                    continue
                r = g.request("GET", f"/me/messages/{quote(mid, safe='')}/$value")
                if len(r.content) > MAX_MESSAGE:
                    raise CommandError("The mail is larger than 150 MB.", 422, code="too_large")
                docs = take_message(ctx, b, r.content, stats, keywords=_tags(st, info.get("c") or []) if b.sync_tags else [],
                                    flagged=bool(info.get("f")))
                if docs is None:
                    stats.duplicate += 1
                elif docs:
                    _after(g, st, mid, info)
                st["pending"].pop(mid, None)
                st["done"] = done = (done + [mid])[-DONE_KEPT:]
                _keep(b, st)
                ctx.session.commit()
            except CommandError as exc:
                ctx.session.rollback()
                if exc.code in ("m365_signin_required", "m365_throttled"):
                    raise
                b = _box(ctx.session, b.id)
                stats.failed += 1
                stats.errors.append(f"{mid[:12]}…: {exc}"[:300])
            except Exception as exc:  # one broken mail does not stop the run; it stays waiting
                ctx.session.rollback()
                b = _box(ctx.session, b.id)
                stats.failed += 1
                stats.errors.append(f"{mid[:12]}…: {exc}"[:300])
        b = _box(ctx.session, b.id)
        b.last_error = stats.errors[-1][:300] if stats.failed else None
    except CommandError as exc:
        ctx.session.rollback()
        b = _box(ctx.session, b.id)
        b.last_error = str(exc)[:300]
        raise
    finally:
        b.last_run_at = datetime.now(timezone.utc)
        audit(ctx.session, ctx.actor, "mail_fetch", None, {"mailbox": b.name, "kind": KIND, **stats.model_dump(exclude={"errors"})})
        ctx.session.commit()
    return stats


def _keep(b: m.Mailbox, st: dict) -> None:
    b.m365 = copy.deepcopy(st)  # a new object, so the JSON column is written


def due(b: m.Mailbox) -> bool:
    return bool(b.password_enc and (b.m365 or {}).get("folder_id"))

