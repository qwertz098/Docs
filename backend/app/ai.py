"""Language models for these jobs, each set up on its own (like SolveCraft's SOLVECRAFT_AI_*):

- chat: tagging suggestions (ask: answers to questions; reply: drafts of replies to letters; both use chat's settings
  until they get their own)
- ocr:  reading scanned pages (a model that takes pictures)
- embed: vectors for the semantic search

Each job has a protocol (`anthropic` for Claude, `openai` for every OpenAI-compatible service: OpenAI, Mistral,
Gemini, OpenRouter, Ollama, vLLM, LM Studio, llama.cpp), a base address, a model and a key. Compose sets them with
DOCS_<JOB>_PROTOCOL / _URL / _MODEL / _API_KEY; Administration › AI overrides them (keys stored encrypted).

Kristian's rule: contact data and conversation contents go to no external service. Documents carry both, so a job
that points at a service outside the own network only runs after a person confirmed it (`external_ok`) in Settings, or
when the admin set it in Compose (DOCS_<JOB>_EXTERNAL_OK=1). Without that the job is treated as not set up.
"""
import base64
import logging
import os
import re
from typing import Any
from urllib.parse import urlparse

import httpx

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.ai")
JOBS = ("chat", "ask", "reply", "ocr", "embed")  # chat = suggestions when filing; ask = answers on the Ask page; reply = letters
ENV = {"chat": "LLM", "ask": "ASK", "reply": "REPLY", "ocr": "OCR", "embed": "EMBED"}
TEXT_JOBS = ("chat", "ask", "reply")
AGENT_JOBS = ("chat", "ask", "reply", "ocr")  # jobs an agent (subscription) may take; ocr sends page pictures
LIKE_CHAT = ("ask", "reply")  # without settings of their own these jobs use what the suggestions use
FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5")

# Presets for the settings page; the person can change every field.
PRESETS = {
    "local": {"label": "Lokal (Compose: llama.cpp)", "protocol": "openai", "url": {"chat": "http://llm:8080/v1", "ocr": "http://ocr:8080/v1", "embed": "http://embed:8080/v1"},
              "model": {"chat": "local", "ocr": "ocr", "embed": "embed"}},
    "ollama": {"label": "Ollama", "protocol": "openai", "url": "http://ollama:11434/v1", "model": {"chat": "qwen3.5:4b", "ocr": "qwen2.5vl:7b", "embed": "qwen3-embedding:0.6b"}},
    "anthropic": {"label": "Claude (Anthropic)", "protocol": "anthropic", "url": "https://api.anthropic.com",
                  "model": {"chat": "claude-opus-5-5", "ocr": "claude-opus-5-5"}, "models": ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]},
    "openai": {"label": "OpenAI", "protocol": "openai", "url": "https://api.openai.com/v1", "model": {"chat": "", "ocr": "", "embed": "text-embedding-3-small"}},
    "mistral": {"label": "Mistral", "protocol": "openai", "url": "https://api.mistral.ai/v1", "model": {"chat": "mistral-small-latest", "ocr": "", "embed": "mistral-embed"}},
    "gemini": {"label": "Google Gemini", "protocol": "openai", "url": "https://generativelanguage.googleapis.com/v1beta/openai", "model": {"chat": "", "ocr": "", "embed": ""}},
    "openrouter": {"label": "OpenRouter", "protocol": "openai", "url": "https://openrouter.ai/api/v1", "model": {"chat": "", "ocr": ""}},
    "custom": {"label": "Eigener Dienst (OpenAI-kompatibel)", "protocol": "openai", "url": "", "model": {}},
    "agent": {"label": "Agent (Abo): Claude Code, Codex, OpenCode", "protocol": "agent", "url": "", "model": {"chat": "", "ask": "", "reply": "", "ocr": ""}, "jobs": ["chat", "ask", "reply", "ocr"]},
    "off": {"label": "Aus", "protocol": "openai", "url": "", "model": {}},
}


class AiError(Exception):
    pass


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _with_version(url: str) -> str:
    """OpenAI-compatible base address up to the version (…/v1). Old settings (http://llm:8080) get /v1 appended."""
    url = url.rstrip("/")
    return url if not url or re.search(r"/v\d[\w.]*(/|$)", url) else url + "/v1"


def is_external(url: str) -> bool:
    """True for services outside the own network: public host names and public IP addresses."""
    from .net import internal_ip, parse_ip
    host = (urlparse(url).hostname or "").lower()
    ip = parse_ip(host)  # also numeric spellings such as http://134744072/ (= 8.8.8.8)
    if ip is not None:
        return not internal_ip(ip)
    if not host or host == "localhost" or "." not in host or host.endswith((".local", ".lan", ".home.arpa", ".internal")):
        return False  # compose service names (llm, ollama), mDNS and home networks
    return True


def _stored(session) -> dict:
    if session is None:
        from . import db
        try:
            with db.SessionLocal() as own:
                row = own.get(m.Setting, "ai")
                return dict(row.value) if row is not None and row.value else {}
        except Exception:  # noqa: BLE001  no database yet (CLI tools): Compose settings only
            return {}
    row = session.get(m.Setting, "ai")
    return dict(row.value) if row is not None and row.value else {}


def config(job: str, session=None) -> dict:
    """Effective settings of one job: Administration › AI over Compose (environment) over the defaults."""
    from .config import settings
    e = ENV[job]
    stored = _stored(session).get(job)
    if job in LIKE_CHAT and not stored and not _env(f"DOCS_{e}_URL") and not _env(f"DOCS_{e}_PROTOCOL"):
        return {**config("chat", session), "source": "chat"}  # questions and replies use what the suggestions use
    env_url = {"chat": settings.llm_url, "ask": _env("DOCS_ASK_URL"), "reply": _env("DOCS_REPLY_URL"), "ocr": settings.ocr_url,
               "embed": settings.embed_url}[job]
    env_model = {"chat": settings.llm_model, "ask": _env("DOCS_ASK_MODEL"), "reply": _env("DOCS_REPLY_MODEL"), "ocr": settings.ocr_model,
                 "embed": settings.embed_model}[job]
    env_key = _env(f"DOCS_{e}_API_KEY") or (settings.llm_api_key if job in TEXT_JOBS else "")
    proto = _env(f"DOCS_{e}_PROTOCOL") or ("anthropic" if "anthropic.com" in env_url else "openai")
    cfg: dict[str, Any] = {"protocol": proto, "url": env_url, "model": env_model, "key": env_key, "external_ok": _env(f"DOCS_{e}_EXTERNAL_OK") == "1",
           "preset": "", "source": "compose" if env_url else "off", "agent": _env("DOCS_AGENT", "claude"), "agent_mcp": _env("DOCS_AGENT_MCP") == "1",
           "agent_ocr": _env("DOCS_OCR_AGENT_MODE", "weak")}
    if job in AGENT_JOBS and proto == "agent":
        cfg["url"], cfg["source"] = "acp:" + cfg["agent"], "compose"
    if stored and stored.get("url") is not None:
        from .mail import _fernet
        key = ""
        if stored.get("key_enc"):
            try:
                key = _fernet().decrypt(stored["key_enc"].encode()).decode()
            except Exception:  # noqa: BLE001  secret key changed: the key has to be entered again
                key = ""
        cfg = {"protocol": stored.get("protocol", "openai"), "url": stored.get("url", ""), "model": stored.get("model", ""),
               "key": key or (env_key if stored.get("url") == env_url else ""), "external_ok": bool(stored.get("external_ok")),
               "preset": stored.get("preset", ""), "source": "settings" if stored.get("url") else "off",
               "agent": stored.get("agent", "claude"), "agent_mcp": bool(stored.get("agent_mcp")),
               "agent_ocr": stored.get("agent_ocr", "weak")}
    if cfg["protocol"] == "openai":
        cfg["url"] = _with_version(cfg["url"])
    cfg["external"] = cfg["protocol"] == "agent" or (is_external(cfg["url"]) if cfg["url"] else False)  # an agent always talks to its provider
    return cfg


def ready(job: str, session=None) -> bool:
    c = config(job, session)
    if not c["url"] or (job == "embed" and c["protocol"] in ("anthropic", "agent")):
        return False
    return not c["external"] or c["external_ok"]


AGENT_NAMES = {"claude": "Claude Code", "codex": "Codex", "opencode": "OpenCode"}
PROVIDER_NAMES = {"local": "Compose", "ollama": "Ollama", "anthropic": "Claude", "openai": "OpenAI", "mistral": "Mistral",
                  "gemini": "Gemini", "openrouter": "OpenRouter"}


def describe(job: str, session=None) -> str:
    """Which model does the job, for the status lines: "claude-opus-5-5 · Claude", "Claude Code", "" when off."""
    if not ready(job, session):
        return ""
    c = config(job, session)
    if c["protocol"] == "agent":
        name = AGENT_NAMES.get(c["agent"], c["agent"])
        return f"{name} · {c['model']}" if c["model"] else name
    from urllib.parse import urlparse
    host = urlparse(c["url"]).hostname or ""
    where = PROVIDER_NAMES.get(c["preset"]) or ("Compose" if host in ("llm", "embed", "ocr") else host)
    return " · ".join(x for x in (c["model"], where) if x)


def _cfg(job: str) -> dict:
    c = config(job)
    if not c["url"]:
        raise AiError(f"No model is set up for {job}.")
    if c["external"] and not c["external_ok"]:
        raise AiError(f"The {job} service is outside the own network and not confirmed in Administration › AI.")
    return c


def chat(job: str, system: str, text: str, image_png: bytes | None = None, max_tokens: int = 900, temperature: float = 0.0,
         user_id: str | None = None) -> str:
    """One request, one answer (text). job: chat or ocr. `user_id`: the asking person; only then may an agent use
    Docs' tools (with that person's rights, as an agent: `propose` tools become proposals, other writes run)."""
    c = _cfg(job)
    if c["protocol"] == "anthropic":
        return _anthropic(c, system, text, image_png)
    if c["protocol"] == "agent":
        from . import agent
        try:
            return agent.ask(system, text, user_id=user_id, job=job, image_png=image_png)
        except agent.AcpError as exc:
            raise AiError(str(exc)) from exc
    content: list | str = text
    if image_png is not None:
        content = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(image_png).decode()}},
                   {"type": "text", "text": text}]
    body = {"model": c["model"], "max_tokens": max_tokens, "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": content}]}
    if not c["external"]:  # llama.cpp knobs; public services reject unknown fields or sampling on reasoning models
        body.update(temperature=temperature, chat_template_kwargs={"enable_thinking": False})
        if job == "ocr":
            body["repeat_penalty"] = 1.1
    headers = {"Authorization": f"Bearer {c['key']}"} if c["key"] else {}
    try:
        r = httpx.post(c["url"] + "/chat/completions", json=body, headers=headers, timeout=600)
    except httpx.HTTPError as exc:
        raise AiError(f"The model service is not reachable: {exc}") from exc
    if r.status_code != 200:
        raise AiError(f"The model service reports an error ({r.status_code}): {r.text[:200]}")
    try:
        return (r.json()["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, ValueError) as exc:
        raise AiError("The answer of the model service is unusable.") from exc


def _anthropic(c: dict, system: str, text: str, image_png: bytes | None) -> str:
    """Claude over the official SDK. Current models think on their own; max_tokens leaves room for that."""
    import anthropic
    if not c["key"]:
        raise AiError("No API key for Claude (console.anthropic.com › API keys).")
    client = anthropic.Anthropic(api_key=c["key"], base_url=c["url"] or None, timeout=600, max_retries=2)
    content: list = [{"type": "text", "text": text}]
    if image_png is not None:
        content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.standard_b64encode(image_png).decode()}})
    args = {"model": c["model"], "max_tokens": 16000, "messages": [{"role": "user", "content": content}]}
    if system:
        args["system"] = system
    try:
        if c["model"] in FALLBACK_MODELS:  # a declined request is run again on a fallback model inside the same call
            resp = client.beta.messages.create(**args, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        else:
            resp = client.messages.create(**args)
    except anthropic.AuthenticationError as exc:
        raise AiError("Claude rejects the API key.") from exc
    except anthropic.RateLimitError as exc:
        raise AiError("Claude: rate limit reached, try again later.") from exc
    except anthropic.APIStatusError as exc:
        raise AiError(f"Claude reports an error ({exc.status_code}).") from exc
    except anthropic.APIConnectionError as exc:
        raise AiError(f"Claude is not reachable: {exc}") from exc
    if resp.stop_reason == "refusal":
        raise AiError("Claude declined the request.")
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def embed(texts: list[str]) -> tuple[list[list[float]], str]:
    c = _cfg("embed")
    if c["protocol"] != "openai":
        raise AiError("Embeddings need an OpenAI-compatible service (Claude has none).")
    headers = {"Authorization": f"Bearer {c['key']}"} if c["key"] else {}
    r = httpx.post(c["url"] + "/embeddings", json={"model": c["model"], "input": texts}, headers=headers, timeout=300)
    r.raise_for_status()
    data = sorted(r.json()["data"], key=lambda x: x["index"])
    return [d["embedding"] for d in data], c["model"]


# --- commands (Administration › AI) ---------------------------------------------------------------------------------

class JobOut(s.BaseModel):
    job: str
    protocol: str
    url: str
    model: str
    has_key: bool
    external: bool
    external_ok: bool
    ready: bool
    source: str = s.Field(description="compose (environment), settings (this page) or off")
    preset: str = ""
    agent: str = ""
    agent_mcp: bool = False
    agent_ocr: str = "weak"


class AiOut(s.BaseModel):
    jobs: list[JobOut]
    presets: dict


class JobIn(s.BaseModel):
    job: str = s.Field(description="chat (suggestions) | ask (questions) | reply (replies to letters) | ocr | embed")
    preset: str = ""
    protocol: str = s.Field("openai", description="anthropic | openai | agent (chat only: a signed-in coding agent over ACP)")
    agent: str = s.Field("claude", description="With protocol agent: claude | codex | opencode")
    agent_mcp: bool = s.Field(False, description="With protocol agent: the agent may use Docs' MCP tools as the asking person")
    agent_ocr: str = s.Field("weak", description="Text recognition by the agent: weak = only pages Tesseract reads badly, always = every page")
    url: str = s.Field("", description="Empty: switch the job off (or back to Compose with reset)")
    model: str = ""
    api_key: str | None = s.Field(None, description="None keeps the stored key, empty removes it")
    external_ok: bool = s.Field(False, description="Confirmed: documents may go to this service outside the own network")
    reset: bool = s.Field(False, description="Forget this page's settings and use Compose again")


def _out(session, job: str) -> JobOut:
    c = config(job, session)
    return JobOut(job=job, protocol=c["protocol"], url=c["url"], model=c["model"], has_key=bool(c["key"]), external=c["external"],
                  external_ok=c["external_ok"], ready=ready(job, session), source=c["source"], preset=c["preset"],
                  agent=c.get("agent", "") if c["protocol"] == "agent" else "", agent_mcp=bool(c.get("agent_mcp")),
                  agent_ocr=c.get("agent_ocr", "weak"))


@command("ai.settings", "Language models for tagging/questions, AI text recognition and semantic search", input=s.Empty,
         output=AiOut, method="GET", path="/ai")
def ai_settings(ctx: Context, p: s.Empty) -> AiOut:
    return AiOut(jobs=[_out(ctx.session, j) for j in JOBS], presets=presets())


# Services of the Compose stack (llama.cpp, Ollama by its compose name). The desktop app's own Docs ("only this
# computer", DOCS_LOCAL_APP=desktop) has none of them; Kristian 2026-12-11: „Würde bei Desktop-App nur Tesseract und
# externe LLM bzw. Agent anbieten.“ – a self-run Ollama or LM Studio goes in as "custom".
COMPOSE_PRESETS = ("local", "ollama")


def desktop_app() -> bool:
    return _env("DOCS_LOCAL_APP") == "desktop"


def presets() -> dict:
    return {k: v for k, v in PRESETS.items() if not (desktop_app() and k in COMPOSE_PRESETS)}


@command("ai.save", "Set the model service of one job (admin; not for agents)", input=JobIn, output=JobOut, method="POST",
         path="/ai", kind="write", admin=True, people_only=True)
def ai_save(ctx: Context, p: JobIn) -> JobOut:
    from .mail import _fernet
    from .auditlog import audit
    if p.job not in JOBS or p.protocol not in ("anthropic", "openai", "agent"):
        raise CommandError("job: chat, ask, reply, ocr, embed; protocol: anthropic, openai, agent")
    if desktop_app() and p.preset in COMPOSE_PRESETS:
        raise CommandError("The desktop app has no Compose services: choose a provider or enter your own service.", code="no_compose")
    if p.protocol == "agent":
        from .agent import AGENTS
        if p.job not in AGENT_JOBS:
            raise CommandError("The agent (subscription) takes suggestions, questions, replies and text recognition, no embeddings.")
        if p.agent_ocr not in ("weak", "always"):
            raise CommandError("agent_ocr: weak | always")
        if p.agent not in AGENTS:
            raise CommandError(f"agent: {', '.join(AGENTS)}")
        p.url = "acp:" + p.agent
    if p.job == "embed" and p.protocol == "anthropic":
        raise CommandError("Claude offers no embeddings; choose an OpenAI-compatible service for the search.")
    if p.url and p.protocol != "agent" and not p.url.startswith(("http://", "https://")):
        raise CommandError("The address starts with http:// or https://")
    row = ctx.session.get(m.Setting, "ai")
    data = dict(row.value) if row is not None and row.value else {}
    if p.reset:
        data.pop(p.job, None)
    else:
        old = data.get(p.job, {})
        key_enc = old.get("key_enc", "")
        if p.api_key is not None:
            key_enc = _fernet().encrypt(p.api_key.encode()).decode() if p.api_key else ""
        external = p.protocol == "agent" or (is_external(p.url) if p.url else False)
        data[p.job] = {"preset": p.preset, "protocol": p.protocol, "url": p.url.strip(), "model": p.model.strip(), "key_enc": key_enc,
                       "external_ok": bool(p.external_ok and external), "agent": p.agent, "agent_mcp": p.agent_mcp,
                       "agent_ocr": p.agent_ocr}
    if row is None:
        ctx.session.add(m.Setting(key="ai", value=data))
    else:
        row.value = data
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "ai_settings", None, {"job": p.job, "url": p.url, "model": p.model, "external_ok": p.external_ok, "reset": p.reset})
    return _out(ctx.session, p.job)


class TestOut(s.BaseModel):
    ok: bool
    message: str


@command("ai.test", "Try the model service of one job with a tiny request", input=JobIn, output=TestOut,
         method="POST", path="/ai/test", kind="write", admin=True, people_only=True)
def ai_test(ctx: Context, p: JobIn) -> TestOut:
    try:
        if p.job == "embed":
            vecs, model = embed(["Probe"])
            return TestOut(ok=True, message=f"{model}: {len(vecs[0])} dimensions")
        answer = chat(p.job, "", "Antworte nur mit: OK", max_tokens=50)
        return TestOut(ok=True, message=answer[:200] or "(empty answer)")
    except (AiError, httpx.HTTPError) as exc:
        return TestOut(ok=False, message=str(exc))
