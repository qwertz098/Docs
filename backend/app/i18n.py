"""Server texts. Messages are written in English (conventions); the web app translates by the machine-readable `code`
of an error. For texts the server shows itself (confirmation pages, error `detail`), the browser's Accept-Language
picks English or German (B9). Unknown texts stay English. `tr` keeps the MiniERP call style."""
import re

LANGS = ("en", "de")


def tr(text: str, *args) -> str:
    return text.format(*args) if args else text


def lang_of(accept_language: str | None) -> str:
    """The first supported language in an Accept-Language header (by q value), else English."""
    best, best_q = "en", -1.0
    for i, part in enumerate((accept_language or "").split(",")):
        bits = part.strip().split(";")
        tag = bits[0].strip().lower().split("-")[0]
        q = 1.0
        for b in bits[1:]:
            if b.strip().startswith("q="):
                try:
                    q = float(b.strip()[2:])
                except ValueError:
                    q = 0.0
        q -= i * 1e-6  # earlier entries win on equal q
        if tag in LANGS and q > 0 and q > best_q:
            best, best_q = tag, q
    return best


# Pages the server renders (reminder links).
PAGES = {
    "link_invalid": {"en": "Link invalid or expired.", "de": "Link ungültig oder abgelaufen."},
    "not_possible": {"en": "Not possible: {0}", "de": "Nicht möglich: {0}"},
    "done": {"en": "Done: {0}.", "de": "Erledigt: {0}."},
    "to_tasks": {"en": "To the tasks", "de": "Zu den Aufgaben"},
    "confirm": {"en": "“{0}”: {1}?", "de": "„{0}“: {1}?"},
}

# German for error texts: by message (patterns, so names and numbers stay), else by code.
BY_CODE = {
    "unauthenticated": "Bitte anmelden.",
    "admin_required": "Nur eine Administratorin oder ein Administrator darf das.",
    "people_only": "Das darf nur ein Mensch, kein Agent.",
    "password_change_required": "Bitte zuerst ein neues Passwort wählen.",
    "bad_password": "Das Passwort stimmt nicht.",
    "bad_login": "Login oder Passwort falsch.",
    "weak_password": "Das Passwort braucht mindestens 10 Zeichen.",
    "https_required": "Die Anmeldung braucht HTTPS: Docs über seine https://-Adresse öffnen (Caddy oder ein anderer Reverse Proxy). "
                      "Nur für einen Test im vertrauenswürdigen Netz: DOCS_INSECURE_COOKIE=1.",
    "too_many_attempts": "Zu viele fehlgeschlagene Anmeldungen; bitte später erneut versuchen.",
    "internal_address": "Diese Adresse liegt im internen Netz. Eine Administratorin oder ein Administrator kann sie freigeben "
                        "(Einstellungen › Quellen › Adressen im Heimnetz oder DOCS_ALLOW_INTERNAL_HOSTS).",
    "unknown_link": "Unbekannter Link.",
    "not_found": "Nicht gefunden.",
    "forbidden": "Für diesen Bereich nicht erlaubt.",
    "no_iban": "Keine IBAN auf der Rechnung gefunden.",
    "no_payee": "Kein Empfängername.",
    "too_large": "Die Datei ist zu groß.",
    "proxy_auth": "Die Anmeldung läuft über den vorgeschalteten Anmeldedienst.",
    "needs_review": "Bitte prüfen.",
    "foreign_origin": "Anfrage von einer fremden Webseite abgelehnt.",
    "same_password": "Das neue Passwort ist das alte.",
    "session_revoked": "Diese Anmeldung ist beendet; bitte neu anmelden.",
    "email_required": "Eine Mail-Adresse ist nötig: Der Anmeldedienst schickt die Codes für den zweiten Faktor dorthin.",
    "bad_host": "Dieser Hostname steht nicht in DOCS_ALLOWED_HOSTS.",
}
BY_TEXT = [
    (r"Please sign in\.", "Bitte anmelden."),
    (r"Document not found\.", "Dokument nicht gefunden."),
    (r"Not allowed for this space\.", "Für diesen Bereich nicht erlaubt."),
    (r"The file is empty\.", "Die Datei ist leer."),
    (r"The file is larger than (\d+) MB\.", r"Die Datei ist größer als \1 MB."),
    (r"„(.+)“ is already stored \(document (.+)\)\.", r"„\1“ ist schon abgelegt (Dokument \2)."),
    (r"„(.+)“ was not accepted: (.*)", r"„\1“ wurde nicht angenommen: \2"),
    (r"„(.+)“ was put into quarantine: (.*)", r"„\1“ wurde in die Quarantäne gelegt: \2"),
    (r"Too many failed sign-ins; try again in 1 second\.", "Zu viele fehlgeschlagene Anmeldungen; bitte in 1 Sekunde erneut versuchen."),
    (r"Too many failed sign-ins; try again in (\d+) seconds\.", r"Zu viele fehlgeschlagene Anmeldungen; bitte in \1 Sekunden erneut versuchen."),
    (r"Too many requests, try again in a minute\.", "Zu viele Anfragen, bitte in einer Minute erneut versuchen."),
    (r"Too large\.", "Zu groß."),
    (r"Not accepted\.", "Nicht angenommen."),
    (r"Unknown link\.", "Unbekannter Link."),
    (r"Please check: (.*)", r"Bitte prüfen: \1"),
]


def detail(text: str, code: str | None, lang: str) -> str:
    if lang != "de":
        return text
    for pattern, out in BY_TEXT:
        if re.fullmatch(pattern, text, re.S):
            return re.sub(pattern, out, text, count=1, flags=re.S)
    if code and code in BY_CODE:
        return BY_CODE[code]
    return text


def page(key: str, lang: str, *args) -> str:
    texts = PAGES[key]
    return (texts.get(lang) or texts["en"]).format(*args)
