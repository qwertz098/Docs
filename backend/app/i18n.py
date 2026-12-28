"""Server texts. Messages are written in English (conventions); the web app translates by the machine-readable `code`
of an error. For texts the server shows itself (confirmation pages, error `detail`), the browser's Accept-Language
picks English or German (B9). Unknown texts stay English. `tr` keeps the MiniERP call style."""
import re

LANGS = ("en", "de")


def tr(text: str, *args) -> str:
    return text.format(*args) if args else text


class Msg(str):
    """A text for a person, made in English (it is a str: logs, joins and the CLI use it as before), that also carries a
    code and its arguments, so the web app shows it in the reader's language (sixth review, 8: the notes and errors of
    a restore, `rs_<code>` in the app's languages). Slicing or joining gives a plain str again."""
    code: str
    params: list[str]

    def __new__(cls, code: str, template: str, *args) -> "Msg":
        obj = super().__new__(cls, template.format(*args))
        obj.code, obj.params = code, [str(a) for a in args]
        return obj


def msg_out(text: str) -> dict:
    """{code, args, text} of a Msg (code None for a plain text): what a job reports for the app to translate."""
    return {"code": getattr(text, "code", None), "args": list(getattr(text, "params", [])), "text": str(text)}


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
    "file_key_missing": "Der Schlüssel der verschlüsselten Dateien fehlt; ein Administrator muss ihn wieder eintragen "
                        "(DOCS_FILES_KEY oder files.key).",
    "file_damaged": "Die gespeicherte Datei ist beschädigt. Ein Administrator kann sie aus einer Sicherung zurückholen.",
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
    "no_password": "Du hast in Docs noch kein Passwort: Eine andere Administratorin oder ein anderer Administrator vergibt eins über "
                   "„Passwort zurücksetzen“.",
    "oidc_off": "Dieses Docs hat keine Anmeldung über OpenID Connect.",
    "session_revoked": "Diese Anmeldung ist beendet; bitte neu anmelden.",
    "email_required": "Eine Mail-Adresse ist nötig: Der Anmeldedienst schickt die Codes für den zweiten Faktor dorthin.",
    "bad_host": "Dieser Hostname steht nicht in DOCS_ALLOWED_HOSTS.",
    "inactive": "Diese Person ist ausgeschaltet.",
    "shared_inbox": "Wer den gemeinsamen Eingang sieht, ist eine Einstellung (nur Administratoren oder alle Mitglieder).",
    "bad_name": "Eine Gruppe braucht einen Namen ohne Kommas und senkrechte Striche.",
    "reserved": "Dieser Name ist für die Administratoren beim Anmeldedienst reserviert.",
    "taken": "Diese Gruppe gibt es schon.",
    "sender": "Dieser Absender ist für diese Adresse nicht erlaubt.",
    "marker_refused": "Der @Name in der Mail ist unklar oder für diesen Absender nicht erlaubt.",
    "no_person": "In der Adresse wurde keine Person gefunden.",
    "own_address_taken": "Diese Adresse gehört schon einer anderen Person.",
    "confirm_invalid": "Dieser Bestätigungslink ist nicht (mehr) gültig oder wurde für jemand anderen erstellt.",
    "bad_recipient": "Empfänger ist eine Person oder eine Einheit.",
    "not_in_shared_inbox": "Das Dokument liegt nicht im gemeinsamen Eingang.",
    "not_from_shared_inbox": "Das Dokument kam nicht aus dem gemeinsamen Eingang.",
    "ai_token_scope": "Dieses Token gilt nur für KI-Werkzeuge (MCP unter /mcp).",
    "m365_app_unknown": "Microsoft 365 kennt diese Anwendungs-ID (Client-ID) nicht: bitte in der App-Registrierung prüfen.",
    "m365_public_client": "Microsoft 365: In der App-Registrierung „Öffentliche Clientflows zulassen“ einschalten (Authentifizierung).",
    "m365_other_tenant": "Dieses Microsoft-Konto gehört nicht zum Mandanten (Tenant) der Quelle.",
    "m365_consent": "Microsoft 365: Die Berechtigungen sind noch nicht erteilt (Zustimmung).",
    "m365_tenant_unknown": "Microsoft 365 kennt diesen Mandanten (Tenant) nicht.",
    "m365_forbidden": "Microsoft 365: kein Zugriff auf diesen Ordner oder diese Bibliothek.",
    "m365_not_found": "Microsoft 365: nicht gefunden (wurde der Ordner verschoben oder gelöscht?).",
    "m365_throttled": "Microsoft 365 bittet zu warten (zu viele Anfragen); der nächste Lauf macht weiter.",
    "personal_folder": "Dieser Ordner liegt in den persönlichen Einwurf-Ordnern; die legt Docs selbst ab.",
    "inbox_space": "Objekte können nicht im gemeinsamen Eingang liegen.",
    "object_not_found": "Objekt nicht gefunden.",
    "bad_category": "Diese Kostenart gibt es für diese Objektart nicht.",
    "cost_incomplete": "Eine bestätigte Kostenposition braucht einen Betrag und eine Kostenart.",
    "bad_period": "Der Zeitraum endet, bevor er beginnt.",
    "bad_currency": "Die Währung ist ein ISO-4217-Code wie EUR, CHF, USD oder GBP.",
    "retention_shorten": "Die Aufbewahrung wird hier nur verlängert: Das Vernichtungsdatum darf später werden, nicht früher und "
                         "nicht leer. Korrigieren mit document.retention (mit Begründung); für einen Agenten ist das ein Vorschlag, "
                         "den ein Mensch bestätigt.",
    "space_fixed": "Ein Objekt bleibt in seinem Bereich.",
    "name_required": "Ein Name ist nötig.",
    "name_too_long": "Der Name einer Ansicht hat höchstens 200 Zeichen.",
    "builtin_view": "Eine Ansicht, die Docs mitbringt, behält Namen und Filter; als Vorlage kopieren und die Kopie ändern.",
    "bad_filter": "Diesen Filter kann eine Ansicht nicht speichern.",
    "tag_parent_not_found": "Das übergeordnete Schlagwort gibt es nicht.",
    "tag_parent_self": "Ein Schlagwort kann nicht unter sich selbst stehen.",
    "tag_parent_status": "Status-Schlagworte bleiben oben und haben keine Schlagworte darunter.",
    "tag_cycle": "Ein Schlagwort kann nicht unter eines seiner untergeordneten (das wäre ein Kreis).",
    "tag_too_deep": "Schlagworte lassen sich höchstens 5 Ebenen tief verschachteln.",
    "tag_exists": "Ein Schlagwort mit diesem Namen gibt es unter diesem übergeordneten schon.",
    "categories_required": "Eine Objektart braucht mindestens eine Kostenart.",
    "not_blz": "Das ist nicht die Bankleitzahlendatei der Bundesbank (Text mit fester Breite, eine Bankleitzahl je Zeile).",
    "bad_base64": "content_base64 ist kein Base64.",
    "device_token_required": "Zuerst die Desktop-App in Docs verbinden (Einstellungen › Desktop-App).",
    "device_not_approved": "Noch nicht bestätigt.",
    "agent_down": "Der Agent-Container antwortet nicht. Mit dem Compose-Profil agent starten.",
    "reply_empty": "Die Antwort hat keinen Text.",
    "bad_target": "Unbekannter Empfänger im Feld „An“.",
    "remind_cannot_read": "Diese Person darf das Dokument nicht lesen.",
    "remind_group": "Nur Mitglieder einer Gruppe (oder Administratoren) erinnern diese Gruppe.",
    "not_mail": "Das Dokument ist keine lesbare Mail.",
    "not_pdf": "Nur ein PDF lässt sich mit einem Passwort öffnen.",
    "already_unlocked": "Das PDF ist schon geöffnet.",
    "password_missing": "Bitte das Passwort eingeben.",
    "wrong_password": "Das Passwort öffnet dieses PDF nicht.",
    "not_unlockable": "Das PDF lässt sich nicht öffnen.",
    "sandbox_unavailable": "Die Sandbox antwortet nicht; bitte später erneut versuchen.",
    "unlocked_suspicious": "Das geöffnete PDF wurde nicht behalten: Die Prüfung hat Auffälliges gefunden.",
    "label_is_password": "Der Name darf nicht das Passwort sein.",
    "too_many_passwords": "Ein Bereich behält höchstens 20 bekannte Passwörter; zuerst eines in den Einstellungen des Bereichs vergessen.",
    "private_address": "Diese Adresse liegt im internen Netz; Docs holt Kassenbons nur von öffentlichen Adressen.",
    "https_only": "Docs holt Kassenbons nur über https.",
    "fetch_failed": "Der Kassenbon ließ sich nicht abrufen.",
    "fetch_timeout": "Der Abruf hat zu lange gedauert.",
    "unsupported_type": "Unter dem Link liegt kein PDF, kein Bild und keine Webseite.",
    "too_many_redirects": "Zu viele Weiterleitungen.",
    "nothing_to_read": "Bitte den Text des Codes oder ein Bild mit dem Code angeben.",
    "not_clean": "Das Bild wurde nicht gelesen: Die Prüfung hat Auffälliges gefunden.",
    "no_picture": "Ein QR-Code wird aus einem Bild oder PDF gelesen.",
    "no_qr_reader": "Es ist kein Leser für QR-Codes installiert.",
    "unreadable": "Das Bild lässt sich nicht lesen.",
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
    (r"Too many wrong passwords; try again in (\d+) seconds\.", r"Zu viele falsche Passwörter; bitte in \1 Sekunden erneut versuchen."),
    (r"Too large\.", "Zu groß."),
    (r"Not accepted\.", "Nicht angenommen."),
    (r"Unknown link\.", "Unbekannter Link."),
    (r"Please check: (.*)", r"Bitte prüfen: \1"),
    (r"(.+) cannot be resolved\.", r"\1 lässt sich nicht auflösen."),
    (r"Unknown filter: (.+) \(a view takes the filters of document\.list\)\.", r"Unbekannter Filter: \1 (eine Ansicht nimmt die Filter der Dokumentliste)."),
    (r"Invalid filter (\S+): (.*)", r"Ungültiger Filter \1: \2"),
    (r"This is no web address Docs can fetch\.", "Das ist keine Webadresse, die Docs abrufen kann."),
    (r"(.+) is an internal address; Docs fetches receipts only from public addresses\.", r"\1 liegt im internen Netz; Docs holt Kassenbons nur von öffentlichen Adressen."),
    (r"(.+) answered HTTP (\d+)\.", r"\1 antwortete mit HTTP \2."),
    (r"(.+) could not be reached\.", r"\1 ist nicht erreichbar."),
    (r"(.+) took too long\.", r"\1 hat zu lange gebraucht."),
    (r"The receipt is larger than (\d+) MB\.", r"Der Kassenbon ist größer als \1 MB."),
    (r"(.+) sent no PDF, picture or web page \((.*)\)\.", r"\1 schickte kein PDF, kein Bild und keine Webseite (\2)."),
    # values given with a file (given.py, the folder script and mail markers) and the checks of custom fields (fields.py)
    (r"The space has no field „(.+)“\.", r"Der Bereich hat kein Feld „\1“."),
    (r"(.+): no value\.", r"\1: kein Wert."),
    (r"(.+): at most (\d+) field values per file\.", r"\1: höchstens \2 Feldwerte je Datei."),
    (r"(„.*“: )?[Aa] field value is given as Name=Value\.", r"\1Ein Feldwert wird als Name=Wert angegeben."),
    (r"(.+): „(.*)“ is not an option \(only an administrator adds options\)\.",
     r"\1: „\2“ ist keine Auswahl (neue Auswahlen ergänzt nur eine Administratorin oder ein Administrator)."),
    (r"(.+): „(.*)“ is not an option and the field has (\d+) options already\.", r"\1: „\2“ ist keine Auswahl, und das Feld hat schon \3 Auswahlen."),
    (r"(.+): a link to a document is not given by a name\.", r"\1: ein Verweis auf ein Dokument lässt sich nicht als Name angeben."),
    (r"(.+): a date as YYYY-MM-DD\.", r"\1: ein Datum als JJJJ-MM-TT (oder TT.MM.JJJJ)."),
    (r"(.+): a number\.", r"\1: eine Zahl."),
    (r"(.+): a finite number below (.+)\.", r"\1: eine Zahl unter \2."),
    (r"(.+): true or false\.", r"\1: ja oder nein."),
    (r"(.+): a text of 1 to (\d+) characters\.", r"\1: ein Text mit 1 bis \2 Zeichen."),
    (r"(.+): one of (.*)\.", r"\1: eines von \2."),
    (r"(.+): a web address starting with https:// or http://\.", r"\1: eine Webadresse, die mit https:// oder http:// beginnt."),
    (r"(.+): not an amount\.", r"\1: kein Betrag."),
    (r"(.+): an amount\.", r"\1: ein Betrag."),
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


# Banking (banking.py, iban.py, qrbill.py, bank files): every text by key, in English and German. Made in the
# reader's language where it is shown (IBAN checks, warnings, match reasons are stored as codes, not as text).
BANK = {
    # IBAN check
    "iban_format": ("Not an IBAN (two letters, two check digits, then the account number).",
                    "Keine IBAN (zwei Buchstaben, zwei Prüfziffern, dann die Kontonummer)."),
    "iban_country": ("{0} is not a country with IBANs.", "{0} ist kein Land mit IBAN."),
    "iban_length": ("An IBAN from {0} has {1} characters, this one has {2}.", "Eine IBAN aus {0} hat {1} Stellen, diese hat {2}."),
    "iban_check": ("The check digits do not match (typing or reading error).", "Die Prüfziffer stimmt nicht (Tipp- oder Lesefehler)."),
    "iban_bban": ("The account part does not have the format of an IBAN from {0}.", "Der Kontoteil hat nicht das Format einer IBAN aus {0}."),
    "iban_national": ("The check digit of the account number does not match (rules of {0}).",
                      "Die Prüfziffer der Kontonummer stimmt nicht (Regeln für {0})."),
    # payee history
    "warn_other_name": ("This IBAN belonged to {0} so far – not to “{1}”.", "Diese IBAN gehörte bisher zu: {0} – nicht zu „{1}“."),
    "warn_new_iban": ("“{0}” was paid to another IBAN so far ({1}). New bank details? Ask the partner through a known channel.",
                      "„{0}“ wurde bisher auf eine andere IBAN bezahlt ({1}). Neue Bankverbindung? Beim Partner auf bekanntem Weg nachfragen."),
    "warn_foreign": ("Account abroad ({0}).", "Konto im Ausland ({0})."),
    "purpose_invoice": ("Invoice {0}", "Rechnung {0}"),
    # errors
    "err_girocode_currency": ("The GiroCode (EPC QR) is for euro payments only; this invoice is in {0}.",
                              "Der GiroCode (EPC-QR) ist nur für Zahlungen in Euro; diese Rechnung ist in {0}."),
    "err_girocode_chf": ("The GiroCode (EPC QR) is for euro payments only; for CHF use the Swiss QR-bill.",
                         "Der GiroCode (EPC-QR) ist nur für Zahlungen in Euro; für CHF die Schweizer QR-Rechnung nehmen."),
    "err_no_iban": ("No IBAN found on the invoice.", "Keine IBAN auf der Rechnung gefunden."),
    "err_no_payee": ("No payee name.", "Kein Empfängername."),
    "err_qr_currency": ("The Swiss QR-bill is for CHF and EUR only; this invoice is in {0}.",
                        "Die Schweizer QR-Rechnung gibt es nur in CHF und EUR; diese Rechnung ist in {0}."),
    "err_qr_iban": ("The Swiss QR-bill needs an IBAN from Switzerland or Liechtenstein.",
                    "Die Schweizer QR-Rechnung braucht eine IBAN aus der Schweiz oder Liechtenstein."),
    "err_qr_address": ("The Swiss QR-bill needs the payee's postal code, town and country.",
                       "Die Schweizer QR-Rechnung braucht Postleitzahl, Ort und Land des Empfängers."),
    "err_qr_needs_qrr": ("A QR-IBAN needs a QR reference (27 digits).", "Eine QR-IBAN braucht eine QR-Referenz (27 Ziffern)."),
    "err_qr_no_qrr": ("A QR reference belongs to a QR-IBAN; this IBAN takes a creditor reference (RF…) or none.",
                      "Eine QR-Referenz gehört zu einer QR-IBAN; diese IBAN nimmt eine Creditor Reference (RF…) oder keine."),
    "err_qr_reference": ("The reference “{0}” is neither a QR reference (27 digits) nor a creditor reference (RF…), or its check digit is wrong.",
                         "Die Referenz „{0}“ ist weder eine QR-Referenz (27 Ziffern) noch eine Creditor Reference (RF…), oder ihre Prüfziffer stimmt nicht."),
    "err_qr_amount": ("The amount must be between 0.01 and 999,999,999.99.", "Der Betrag muss zwischen 0,01 und 999.999.999,99 liegen."),
    "err_qr_read": ("Reading payment QR codes is not installed (zxing-cpp).", "Das Lesen von Zahlungs-QR-Codes ist nicht installiert (zxing-cpp)."),
    "err_qr_page": ("The pages of this document cannot be read as pictures.", "Die Seiten dieses Dokuments lassen sich nicht als Bild lesen."),
    # bank files
    "err_statement": ("Bank file not readable: {0}", "Bankdatei nicht lesbar: {0}"),
    "err_not_bank_file": ("This document is not a bank file (camt.053/052, MT940, CSV statement of a known layout, pain.001).",
                          "Dieses Dokument ist keine Bankdatei (camt.053/052, MT940, CSV-Kontoauszug in bekanntem Format, pain.001)."),
    "st_doctype": ("XML with a DOCTYPE is not read.", "XML mit DOCTYPE wird nicht gelesen."),
}


def bank(key: str, lang: str, *args) -> str:
    en, de = BANK[key]
    return (de if lang == "de" else en).format(*args)


def _template_regex(template: str) -> re.Pattern:
    parts = re.split(r"(\{\d\})", template)
    return re.compile("".join("(.*)" if re.fullmatch(r"\{\d\}", p) else re.escape(p) for p in parts), re.S)


def bank_from_en(text: str, lang: str) -> str:
    """A banking text that was made in English (parsers, the sandbox) in the reader's language; nested texts too."""
    if lang == "en" or not text:
        return text
    for en, de in BANK.values():
        hit = _template_regex(en).fullmatch(text)
        if hit:
            args = [bank_from_en(g, lang) for g in hit.groups()]
            return de.format(*args) if lang == "de" else en.format(*args)
    return text
