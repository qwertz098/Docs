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
    "inbox_space": "Konten und Verträge können nicht im gemeinsamen Eingang liegen.",
    "agent_down": "Der Agent-Container antwortet nicht. Mit dem Compose-Profil agent starten.",
    "reply_empty": "Die Antwort hat keinen Text.",
    "bad_target": "Unbekannter Empfänger im Feld „An“.",
    "remind_cannot_read": "Diese Person darf das Dokument nicht lesen.",
    "remind_group": "Nur Mitglieder einer Gruppe (oder Administratoren) erinnern diese Gruppe.",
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
    (r"(.+) cannot be resolved\.", r"\1 lässt sich nicht auflösen."),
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


# Banking (banking.py, iban.py, qrbill.py, statement import): every text by key, in English and German. Made in the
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
    # match reasons
    "reason_amount": ("Same amount", "Betrag gleich"),
    "reason_invoice": ("Invoice number {0} in the purpose", "Rechnungsnummer {0} im Verwendungszweck"),
    "reason_reference": ("Payment reference {0} in the booking", "Zahlungsreferenz {0} in der Buchung"),
    "reason_iban": ("IBAN as on the invoice", "IBAN wie auf der Rechnung"),
    "reason_name": ("Name matches ({0})", "Name passt ({0})"),
    "reason_date": ("Date fits", "Datum passt"),
    "reason_manual": ("By hand", "Von Hand"),
    "purpose_invoice": ("Invoice {0}", "Rechnung {0}"),
    # errors
    "err_iban": ("IBAN: {0}", "IBAN: {0}"),
    "err_item_iban": ("{0}: IBAN {1}: {2}", "{0}: IBAN {1}: {2}"),
    "err_account": ("Account not found.", "Konto nicht gefunden."),
    "err_proposal": ("Proposal not found.", "Vorschlag nicht gefunden."),
    "err_booking": ("Booking not found.", "Buchung nicht gefunden."),
    "err_transfer_file": ("Transfer file not found.", "Überweisungsdatei nicht gefunden."),
    "err_no_transfers": ("No transfers.", "Keine Überweisungen."),
    "err_payee": ("Every transfer needs a payee name.", "Jede Überweisung braucht einen Empfängernamen."),
    "err_version": ("Format: pain.001.001.09 or .03.", "Format: pain.001.001.09 oder .03."),
    "err_pain_invalid": ("The transfer file does not pass the check against the pain.001 schema, so Docs does not offer it: {0}",
                         "Die Überweisungsdatei besteht die Prüfung gegen das pain.001-Schema nicht, deshalb bietet Docs sie nicht an: {0}"),
    "err_currency": ("Unknown currency {0} (ISO 4217 code such as EUR, CHF, GBP).", "Unbekannte Währung {0} (ISO-4217-Code wie EUR, CHF, GBP)."),
    "err_sepa_account": ("SEPA transfer files are in euro only; the account “{0}” is kept in {1}.",
                         "SEPA-Überweisungsdateien gibt es nur in Euro; das Konto „{0}“ wird in {1} geführt."),
    "err_sepa_item": ("SEPA transfer files are in euro only; “{0}” is in {1}.", "SEPA-Überweisungsdateien gibt es nur in Euro; „{0}“ ist in {1}."),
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
    # statement import
    "err_statement": ("Statement not readable: {0}", "Kontoauszug nicht lesbar: {0}"),
    "err_other_account": ("The statement belongs to {0}, not to {1}.", "Der Kontoauszug gehört zu {0}, nicht zu {1}."),
    "st_unknown": ("Unknown statement format (CAMT.053/052, MT940 or CSV).", "Unbekanntes Format (CAMT.053/052, MT940 oder CSV)."),
    "st_doctype": ("XML with a DOCTYPE is not read.", "XML mit DOCTYPE wird nicht gelesen."),
    "st_amount": ("“{0}” is not an amount.", "„{0}“ ist kein Betrag."),
    "st_amount_dec": ("“{0}” is not an amount with the decimal sign “{1}”.", "„{0}“ ist kein Betrag mit dem Dezimalzeichen „{1}“."),
    "csv_dec_against": ("CSV: amounts like “{0}” use “{1}” as decimal sign; please check the decimal sign.",
                        "CSV: Beträge wie „{0}“ haben „{1}“ als Dezimalzeichen; bitte das Dezimalzeichen prüfen."),
    "csv_dec_unclear": ("CSV: amounts like “{0}” can be read two ways; please choose the decimal sign and confirm it.",
                        "CSV: Beträge wie „{0}“ lassen sich zweifach lesen; bitte das Dezimalzeichen wählen und bestätigen."),
    "csv_dec_places": ("CSV: “{0}” would have more than two decimal places; please check the decimal sign.",
                       "CSV: „{0}“ hätte mehr als zwei Nachkommastellen; bitte das Dezimalzeichen prüfen."),
    "csv_date_unclear": ("CSV: dates like “{0}” fit {1}; please choose the date format and confirm it.",
                         "CSV: Daten wie „{0}“ passen zu {1}; bitte das Datumsformat wählen und bestätigen."),
    "st_date": ("“{0}” is not a date ({1}).", "„{0}“ ist kein Datum ({1})."),
    "csv_columns": ("CSV: the columns for date and amount were not found – please assign the columns.",
                    "CSV: Spalten für Datum und Betrag nicht gefunden – bitte die Spalten zuordnen."),
    "csv_row": ("CSV line {0}: {1}", "CSV-Zeile {0}: {1}"),
    "csv_empty": ("CSV: no bookings found.", "CSV: keine Buchungen gefunden."),
    "csv_mapping": ("Unknown CSV layout: please assign the columns once; Docs remembers them for this account.",
                    "Unbekanntes CSV-Format: bitte einmal die Spalten zuordnen; Docs merkt sie sich für dieses Konto."),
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
