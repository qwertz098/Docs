"""Everything over the API and MCP (Kristian 2026-12-12: „Alles immer über api und mcp.“): every route of Docs is a
command (REST and MCP with the same rights) or one of the documented exceptions (api.NOT_COMMANDS, README "Not
commands, and why"); the web app calls nothing else; every command is an MCP tool."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "frontend" / "src"
README = ROOT / "README.md"


def _segments(path: str) -> list[str]:
    """/documents/{id}/payment → ["documents", "*", "payment"]; path parameters and ${…} become "*"."""
    return ["*" if re.fullmatch(r"\{[^}]*\}|\$\{[^}]*\}", seg) or "${" in seg else seg for seg in path.strip("/").split("/")]


def _matches(call: list[str], route: list[str], suffix: bool = False) -> bool:
    if suffix:  # a call that starts with a variable base (the intake link): compare the end
        if len(call) > len(route):
            return False
        route = route[len(route) - len(call):]
    if len(call) != len(route):
        return False
    return all(a == b or a == "*" or b == "*" for a, b in zip(call, route))


def _known():
    from app import api, main  # noqa: F401  (registers every command)
    from app.commands import REGISTRY
    routes = [(c.method, "/api/v1" + c.path, f"command {c.name}") for c in REGISTRY.values()]
    routes += [(m, p, f"exception: {why}") for m, p, why in api.NOT_COMMANDS if p != "/{path:path}"]
    return routes


_CALL = re.compile(r"\bhttp\.(get|post|put|patch|del|form)\b\s*(?:<(?:[^<>()]|<[^<>]*>|\([^()]*\))*>)?\s*\(\s*([`'\"])((?:(?!\2).)*)\2", re.S)
_SEND = re.compile(r"\bsend\(\s*'([A-Z]+)'\s*,\s*([^)]*?)(?:,\s*\{|\))", re.S)
_LITERAL = re.compile(r"([`'\"])(/(?:api/v1|i)/(?:(?!\1).)*)\1")
_METHOD = {"get": "GET", "post": "POST", "put": "PUT", "patch": "PATCH", "del": "DELETE", "form": "POST"}


def _clean(path: str) -> str:
    path = re.sub(r"\$\{[^}]*\?[^}]*\}", "", path)  # ${all ? '?all=1' : ''}: a query string
    return path.split("?")[0]


def _absolute(path: str) -> tuple[str, bool]:
    """(path as the server sees it, whether it starts with a variable base): lib/http.ts apiUrl."""
    if path.startswith("${"):
        return re.sub(r"^\$\{[^}]*\}", "", path), True
    if path.startswith(("/api/", "/i/")):
        return path, False
    return "/api/v1" + path, False


def frontend_calls() -> list[tuple[str, str, str, bool]]:
    """(method or *, path, file:line, starts with a variable base) of every API path the web app calls."""
    out = []
    for f in sorted(SRC.rglob("*.ts*")):
        rel = f.relative_to(SRC).as_posix()
        if rel.startswith("demo/") or ".test." in rel:
            continue
        text = f.read_text(encoding="utf-8")
        taken: set[int] = set()

        def add(method: str, raw: str, pos: int) -> None:
            path, var = _absolute(_clean(raw))
            if not path.startswith("/") and not var:
                return
            out.append((method, path, f"{rel}:{text.count(chr(10), 0, pos) + 1}", var))
        for m in _CALL.finditer(text):
            add(_METHOD[m.group(1)], m.group(3), m.start())
            taken.add(m.start(3) - 1)
        for m in _SEND.finditer(text):
            for lit in re.finditer(r"([`'\"])(/(?:(?!\1).)*)\1", m.group(2)):
                add(m.group(1), lit.group(2), m.start())
                taken.add(m.start(2) + lit.start())
        for m in _LITERAL.finditer(text):
            if m.start() not in taken:
                add("*", m.group(2), m.start())
    return out


def test_the_scan_finds_the_calls():
    calls = frontend_calls()
    paths = {(m, p) for m, p, _, _ in calls}
    assert ("GET", "/api/v1/documents") in paths and ("POST", "/api/v1/documents/upload") in paths
    assert ("GET", "/api/v1/objects/${id}") in paths and ("POST", "/api/v1/object-costs/${id}") in paths
    assert any(p.startswith("/api/v1/files/") for _, p in paths) and len(calls) > 120


def test_the_web_app_calls_only_commands_and_documented_exceptions():
    known = _known()
    wrong = []
    for method, path, where, var in frontend_calls():
        seg = _segments(path)
        hit = [why for m, p, why in known if (method in ("*", m) or m == "*") and _matches(seg, _segments(p), var)]
        if not hit:
            wrong.append(f"{where}: {method} {path}")
    assert not wrong, "not a command and not in api.NOT_COMMANDS:\n" + "\n".join(wrong)


def test_every_route_is_a_command_or_a_documented_exception(client):
    from app import api
    from app.commands import REGISTRY
    commands = {(c.method, "/api/v1" + c.path) for c in REGISTRY.values()}
    documented = {(m, p) for m, p, _ in api.NOT_COMMANDS}
    other = [(m, p) for m, p, _ in api.routes(client.app) if (m, p) not in commands and (m, p) not in documented and ("*", p) not in documented]
    assert not other, other
    # and the list names nothing that is not there (the SPA route only exists with a built web app; the intake port is its own app)
    from app import intake_server
    have = {(m, p) for m, p, _ in api.routes(client.app)} | {(m, p) for m, p, _ in api.routes(intake_server.app)}
    stale = [(m, p) for m, p in documented if p != "/{path:path}" and (m, p) not in have and not (m == "*" and any(q == p for _, q in have))]
    assert not stale, stale


def test_every_command_is_an_mcp_tool():
    import asyncio
    from app import main, mcp_server  # noqa: F401
    from app.commands import REGISTRY
    tools = {t.name for t in asyncio.run(mcp_server.build().list_tools())}
    missing = [c for c in REGISTRY if mcp_server.tool_name(c) not in tools]
    assert not missing and len(tools) == len(REGISTRY), missing


def test_people_only_tools_refuse_agents(client):
    """Over MCP the same rights: a tool only a person may use answers 403 people_only."""
    from app import auth, commands, db
    from app.commands import CommandError, Context
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
        ctx = Context(session=s, actor="agent", via="mcp", user_id=uid, how="agent")
        for name in ("account.password", "proposal.decide", "banking.blz_upload"):
            try:
                commands.run(ctx, name, {"current": "a", "new": "b"} if name == "account.password" else
                             {"id": "x", "accept": True} if name == "proposal.decide" else {"content_base64": ""})
                raise AssertionError(name)
            except CommandError as exc:
                assert exc.status == 403 and exc.code == "people_only", name


def test_the_readme_lists_every_exception():
    from app import api
    text = README.read_text(encoding="utf-8")
    part = text[text.index("### Not commands, and why"):]
    missing = [p for _, p, _ in api.NOT_COMMANDS if f"`{p}`" not in part]
    assert not missing, missing
