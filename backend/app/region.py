"""Country of the installation: where the household or business files its taxes. It sets the tax year the built-in
tax views ("Tax last year", "Tax this year") use and which IBANs count as "abroad". Not set: taken from the reader's
locale (Accept-Language "de-AT" -> Austria; "de" alone -> Germany), else the tax year is the calendar year.

Tax years that do not start on 1 January are listed only where they are certain (individual income tax):
United Kingdom 6 April, Australia 1 July, New Zealand 1 April, India 1 April, South Africa 1 March,
Hong Kong 1 April. Every other country: 1 January.

The country also says how numeric dates with slashes or dashes are read (`date_order`, dates.py): month first in the
USA, year first in China, Japan, Korea …, day first elsewhere.
"""
import re
from contextvars import ContextVar
from datetime import date, timedelta

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

KEY = "region"
TAX_YEAR_START = {"GB": (4, 6), "AU": (7, 1), "NZ": (4, 1), "IN": (4, 1), "ZA": (3, 1), "HK": (4, 1)}
LANG_COUNTRY = {"de": "DE", "fr": "FR", "it": "IT", "es": "ES", "nl": "NL", "pt": "PT", "pl": "PL", "cs": "CZ", "da": "DK",
                "sv": "SE", "fi": "FI", "nb": "NO", "ja": "JP", "zh": "CN"}


# The reader's Accept-Language (set per request in api._ctx; None for background jobs)
reader_locale: ContextVar[str | None] = ContextVar("reader_locale", default=None)
MONTH_FIRST = {"US", "PH", "FM", "MH", "PW", "BZ", "GU", "PR", "AS", "VI", "MP", "UM"}
YEAR_FIRST = {"CN", "JP", "KR", "KP", "TW", "HU", "LT", "MN", "IR", "BT"}
MIXED = {"CA"}  # all three orders are in use


def _hint(accept_language: str | None) -> str | None:
    """A country from an Accept-Language list: the first entry with a region ("en, de-AT;q=0.8" -> AT; the web app
    sends its own language first, the browser's after it), else the first language that names one country."""
    tags = [part.split(";")[0].strip() for part in (accept_language or "").split(",") if part.strip()]
    found = [from_locale(t) for t in tags if re.fullmatch(r"[A-Za-z]{2,3}[-_](?:[A-Za-z]{4}[-_])?[A-Za-z]{2}", t)]
    return next((c for c in found if c), None) or next((c for c in (from_locale(t) for t in tags) if c), None)


def date_order(session) -> tuple[str, bool]:
    """How numeric dates with slashes or dashes are read: ("DMY" | "MDY" | "YMD", sure). The country set in the
    settings is sure; without one the reader's locale, else the installation's language (DOCS_LANGUAGE) gives a guess,
    and a date whose day and month could be swapped is then marked "check"."""
    c = stored(session) if session is not None else None
    sure = c is not None and c not in MIXED
    if c is None:
        from . import notify
        c = _hint(reader_locale.get()) or LANG_COUNTRY.get(notify.default_lang())
    return ("MDY" if c in MONTH_FIRST else "YMD" if c in YEAR_FIRST else "DMY"), sure


def from_locale(accept_language: str | None) -> str | None:
    first = (accept_language or "").split(",")[0].split(";")[0].strip()
    hit = re.fullmatch(r"([A-Za-z]{2,3})(?:[-_](?:[A-Za-z]{4}[-_])?([A-Za-z]{2}))?", first)
    if not hit:
        return None
    if hit.group(2):
        return hit.group(2).upper()
    return LANG_COUNTRY.get(hit.group(1).lower())


def stored(session) -> str | None:
    row = session.get(m.Setting, KEY)
    c = (row.value or {}).get("country") if row else None
    return c or None


def country(session, locale: str | None = None) -> str | None:
    return stored(session) or from_locale(locale)


def tax_year(country_code: str | None, which: str = "current", today: date | None = None) -> tuple[date, date]:
    """First and last day of the tax year that contains today ("current") or of the one before ("last")."""
    today = today or date.today()
    mo, d = TAX_YEAR_START.get((country_code or "").upper(), (1, 1))
    start = date(today.year, mo, d)
    if today < start:
        start = date(today.year - 1, mo, d)
    if which == "last":
        start = date(start.year - 1, mo, d)
    end = date(start.year + 1, mo, d) - timedelta(days=1)
    return start, end


def year_range(ctx: Context, value: str) -> tuple[date, date] | None:
    """The date range of a view's "year" filter: current | last (tax years of the country) | a calendar year."""
    if value in ("current", "last"):
        return tax_year(country(ctx.session, ctx.locale), value)
    if value.isdigit() and 1 <= int(value) <= 9999:
        y = int(value)
        return date(y, 1, 1), date(y, 12, 31)
    return None


class RegionOut(s.BaseModel):
    country: str | None = s.Field(None, description="ISO 3166 country code in use (set, or from the reader's locale)")
    stored: bool = s.Field(description="True when set in the settings; False: from the locale")
    tax_year_start: str = s.Field(description="MM-DD")
    current: tuple[date, date]
    last: tuple[date, date]
    special: dict[str, str] = s.Field(description="Countries whose tax year does not start on 1 January (MM-DD)")


class RegionIn(s.BaseModel):
    country: str | None = s.Field(None, description="ISO 3166 two-letter code; empty: take it from the locale")


def _out(ctx: Context) -> RegionOut:
    c = country(ctx.session, ctx.locale)
    mo, d = TAX_YEAR_START.get(c or "", (1, 1))
    return RegionOut(country=c, stored=stored(ctx.session) is not None, tax_year_start=f"{mo:02d}-{d:02d}",
                     current=tax_year(c, "current"), last=tax_year(c, "last"),
                     special={k: f"{v[0]:02d}-{v[1]:02d}" for k, v in TAX_YEAR_START.items()})


@command("region.get", "Country of the installation and its tax year (used by the tax views)", input=s.Empty, output=RegionOut,
         method="GET", path="/settings/region", tag="settings")
def get_region(ctx: Context, p: s.Empty) -> RegionOut:
    return _out(ctx)


@command("region.save", "Set the country (tax year of the tax views; IBANs abroad); empty: from the locale", input=RegionIn,
         output=RegionOut, method="POST", path="/settings/region", kind="write", tag="settings", shared=True, people_only=True)
def save_region(ctx: Context, p: RegionIn) -> RegionOut:
    c = (p.country or "").strip().upper() or None
    if c and not re.fullmatch(r"[A-Z]{2}", c):
        raise CommandError("Country: two letters (ISO 3166), e.g. DE, AT, CH, GB.", code="bad_country")
    row = ctx.session.get(m.Setting, KEY)
    if row is None:
        ctx.session.add(m.Setting(key=KEY, value={"country": c}))
    else:
        row.value = {**(row.value or {}), "country": c}
    ctx.session.flush()
    return _out(ctx)
