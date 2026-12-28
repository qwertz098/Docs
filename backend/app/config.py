"""Settings from the environment (`DOCS_*`). Defaults run a single user on SQLite with a local folder."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(_env("DOCS_DATA_DIR", "data")).resolve())
    database_url: str = field(default_factory=lambda: _env("DOCS_DATABASE_URL"))
    storage_dir: Path = None  # type: ignore[assignment]  # set in __post_init__ (DOCS_STORAGE_DIR or data/files)
    max_upload_mb: int = field(default_factory=lambda: int(_env("DOCS_MAX_UPLOAD_MB", "100")))
    # Virus scanner (clamd); empty = no scan, the other checks still run
    clamav_host: str = field(default_factory=lambda: _env("DOCS_CLAMAV_HOST"))
    clamav_port: int = field(default_factory=lambda: int(_env("DOCS_CLAMAV_PORT", "3310")))
    clamav_timeout_s: float = 60.0
    # Text recognition: off | tesseract | ai (OpenAI-compatible vision endpoint, e.g. llama.cpp with OvisOCR2)
    ocr: str = field(default_factory=lambda: _env("DOCS_OCR", "auto"))
    # Tesseract languages: empty = automatic per document (reading.languages); "deu+fra" fixes the list
    ocr_languages: str = field(default_factory=lambda: _env("DOCS_OCR_LANGUAGES", ""))
    ocr_url: str = field(default_factory=lambda: _env("DOCS_OCR_URL"))
    ocr_model: str = field(default_factory=lambda: _env("DOCS_OCR_MODEL", "ocr"))
    ocr_prompt: str = "Convert this document page to Markdown. Keep tables as Markdown tables. Output only the content."
    ocr_max_pages: int = field(default_factory=lambda: int(_env("DOCS_OCR_MAX_PAGES", "20")))
    # Page orientation (Tesseract OSD, `--psm 0`) before a page is recognised: a turned page is read upright and the
    # turn is proposed as the page's display rotation (pages.py); "0" switches it off
    ocr_orientation: bool = field(default_factory=lambda: _env("DOCS_OCR_ORIENTATION", "1") != "0")
    # Language model for suggestions (OpenAI-compatible chat endpoint, local by default); empty = rules only
    llm_url: str = field(default_factory=lambda: _env("DOCS_LLM_URL"))
    llm_model: str = field(default_factory=lambda: _env("DOCS_LLM_MODEL", "local"))
    llm_api_key: str = field(default_factory=lambda: _env("DOCS_LLM_API_KEY"))
    # Embeddings for semantic search (OpenAI-compatible /v1/embeddings, e.g. llama.cpp with Qwen3-Embedding); empty = word search only
    embed_url: str = field(default_factory=lambda: _env("DOCS_EMBED_URL"))
    embed_model: str = field(default_factory=lambda: _env("DOCS_EMBED_MODEL", "embed"))
    # Chat Krischan (optional): address of the gateway; empty = no chat in the UI
    assistant_url: str = field(default_factory=lambda: _env("DOCS_ASSISTANT_URL"))
    # Keep metadata (EXIF, XMP, IPTC) of camera captures by default
    keep_capture_metadata: bool = field(default_factory=lambda: _env("DOCS_KEEP_CAPTURE_METADATA", "1") != "0")
    trash_days: int = 30
    # Sign-in: none (one person, no password) | local (accounts with password, and OpenID Connect with DOCS_OIDC_ISSUER: oidc.py) | proxy
    auth: str = field(default_factory=lambda: _env("DOCS_AUTH", "none"))
    # "Only this computer" (desktop app, DOCS_AUTH=none on 127.0.0.1): every request needs DOCS_SERVICE_TOKEN as bearer
    # or the session cookie the app gets with it (/api/v1/auth/local), because every OS user and program of the PC can
    # reach 127.0.0.1. Kristian 2026-12-11.
    require_token: bool = field(default_factory=lambda: _env("DOCS_REQUIRE_TOKEN") == "1")
    # Only for a test over plain HTTP: session cookie without the Secure flag
    auth_insecure_cookie: bool = field(default_factory=lambda: _env("DOCS_INSECURE_COOKIE") == "1")
    # Encrypts stored mailbox passwords; empty = a random key in data/secret.key on first start
    secret_key: str = field(default_factory=lambda: _env("DOCS_SECRET_KEY"))
    # Encrypts the stored files (filecrypt.py): 32 random bytes (hex or Base64), several separated by commas (the first encrypts);
    # empty = a random key in data/files.key once files are encrypted
    files_key: str = field(default_factory=lambda: _env("DOCS_FILES_KEY"))
    web_dir: Path | None = field(default_factory=lambda: Path(_env("DOCS_WEB_DIR")) if _env("DOCS_WEB_DIR") else None)
    # The oldest desktop app this Docs works with ("0.2.0"): connected apps that are older show "The server expects at least
    # version …" with their update action (owner 2026-12-14). Empty: any version.
    desktop_min_version: str = field(default_factory=lambda: _env("DOCS_DESKTOP_MIN_VERSION"))

    def __post_init__(self) -> None:
        if not self.database_url:
            self.database_url = f"sqlite:///{self.data_dir / 'docs.sqlite3'}"
        import re
        # PostgreSQL driver pg8000 (BSD-3), as MiniERP
        self.database_url = re.sub(r"^postgres(?:ql)?(?:\+\w+)?://", "postgresql+pg8000://", self.database_url)
        if self.storage_dir is None:
            self.storage_dir = Path(_env("DOCS_STORAGE_DIR") or self.data_dir / "files").resolve()

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


# --- old names (safe updates, updates.py) ----------------------------------------------------------------------------
# Collected from the Git history and the README up to 0.1.0 (2026-12-13): no variable was renamed so far, four were
# retired. A rename from now on goes into RENAMED (old name → new name): the old one keeps working with a warning.
RENAMED: dict[str, str] = {}
RETIRED: dict[str, str] = {
    "DOCS_REMIND_DAYS": "invoice reminders are the workflow \"Erinnern vor Fälligkeit\" since 2026-12-11: change its days in "
                        "Settings › Workflows",
    "DOCS_REQUIRE_2FA": "Docs has no second factor of its own since 2026-12-11: require one in the sign-in service in front "
                        "(Authelia, DOCS_AUTH=proxy), see README › Sign-in",
    "DOCS_PAIN_XSD_DIR": "transfer files left Docs with contracts and accounts on 2026-12-12 (they belong to the ERP)",
    "DOCS_IMAGE_SUFFIX": "the agent runs in its own container since 2026-12-11: start Compose with the profile `agent`",
}


def legacy_env(environ=None) -> list[str]:
    """Warnings about old variable names; a renamed one is copied to its new name when that is not set (called once
    below, before the settings are read: os.environ is where every part of Docs reads its variables)."""
    env = os.environ if environ is None else environ
    out = []
    for old, new in RENAMED.items():
        if env.get(old, "").strip() == "":
            continue
        if env.get(new, "").strip():
            out.append(f"{old} is the old name of {new}; both are set, {old} is ignored. Remove {old} from .env.")
        else:
            env[new] = env[old]
            out.append(f"{old} is the old name of {new}; it still works, but rename it in .env.")
    for old, why in RETIRED.items():
        if env.get(old, "").strip():
            out.append(f"{old} is no longer read: {why}. Remove it from .env.")
    return out


# Read before the settings, so a renamed variable's old name reaches its new one; logged at startup (main.create_app).
ENV_WARNINGS = legacy_env()
settings = Settings()
