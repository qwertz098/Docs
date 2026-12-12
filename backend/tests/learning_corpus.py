"""A small synthetic corpus for the learning tests (no real people, firms or addresses): letters and invoices from ten
senders to four recipients (two people, an entity and an entity shared with a group), German and English, in fixed
variants. Deterministic: the same call always gives the same texts."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Sender:
    key: str
    block: tuple[str, ...]  # name, street, postcode and city
    subject: str
    body: tuple[str, ...]  # sentences with the sender's own words
    tag: str  # what Anna files it under (never a word of the letter)
    label: str  # Anna's correspondent name for it (not the letterhead)
    doc_type: str  # code of the document type Anna gives it
    english: bool = False


SENDERS = [
    Sender("stadtwerke", ("Stadtwerke Musterstadt", "Hauptstr. 1", "12345 Musterstadt"), "Abschlagsplan Strom {n}",
           ("Ihr neuer Abschlag für Strom und Erdgas beträgt {a} Euro monatlich.", "Zählernummer 4711-{n}, Verbrauchsstelle Gartenweg.",
            "Der Abschlag wird per Lastschrift eingezogen.", "Kundennummer 880{n} Tarif Grundversorgung Kilowattstunden"),
           "Haushalt-Energie", "Stromversorger", "abschlag"),
    Sender("versicherung", ("Sicher & Gut Versicherung AG", "Am Ring 7", "20095 Hafenstadt"), "Beitragsrechnung Kfz-Police {n}",
           ("Ihre Kraftfahrzeug-Haftpflicht und Teilkasko für das Fahrzeug HS-AB {n}.", "Schadenfreiheitsklasse SF 12, Jahresbeitrag {a} Euro.",
            "Versicherungsschein Nummer KV-77{n} Fahrzeughalter", "Bitte überweisen Sie den Beitrag bis zum Monatsende."),
           "Auto-Kosten", "Kfz-Versicherer", "insurance"),
    Sender("praxis", ("Praxis Dr. Weiss", "Am Markt 2", "12345 Musterstadt"), "Privatliquidation {n}",
           ("Für die Behandlung am {n}. März berechnen wir nach GOÄ {a} Euro.", "Diagnose Kontrolluntersuchung, Ziffer 1 und 5 Beratung.",
            "Bitte reichen Sie die Liquidation bei Ihrer Krankenkasse ein.", "Patientennummer P-{n}55 Behandlungsdatum"),
           "Gesundheit", "Hausarzt", "invoice"),
    Sender("funkwelle", ("Funkwelle Mobil GmbH", "Senderweg 3", "50667 Domstadt"), "Ihre Mobilfunkrechnung {n}",
           ("Ihre Mobilfunkrechnung für Rufnummer 0170 555{n} beträgt {a} Euro.", "Tarif Flatrate Datenvolumen Roaming inklusive.",
            "Einzelverbindungsnachweis im Kundenportal abrufbar.", "Vertragskonto MF-{n}21 Mobilfunkvertrag"),
           "Telefon-Kosten", "Handyvertrag", "invoice"),
    Sender("northwind", ("Northwind Books Ltd", "12 Paper Lane", "London SW1A 1AA"), "Invoice NB-{n}",
           ("Thank you for your order of paperback novels and atlases.", "Order number NB-{n}88, dispatched by courier.",
            "Total due {a} GBP, payable within thirty days.", "Bookshop customer reference bookworm {n}"),
           "Buecher", "Buchladen", "invoice", True),
    Sender("harbor", ("Harbor Energy Co", "5 Dock Road", "Bristol BS1 4DJ"), "Your energy statement {n}",
           ("Your electricity and gas usage for the quarter, meter reading {n}.", "Standing charge and unit rate per kilowatt hour.",
            "Direct debit of {a} GBP will be collected.", "Supply point reference HE-{n}04 smart meter"),
           "Energie-England", "Energy UK", "utility_bill", True),
    Sender("sparkasse", ("Kreissparkasse Beispieltal", "Bankplatz 9", "34567 Beispieltal"), "Kontoauszug {n}/2026",
           ("Kontoauszug Girokonto Nummer {n} mit Saldo und Umsätzen.", "Alter Kontostand, neuer Kontostand, Buchungstag, Wertstellung.",
            "Dispositionskredit und Zinsen laut Preisaushang.", "Bankleitzahl Filiale Beispieltal Auszugsnummer"),
           "Bank-Unterlagen", "Hausbank", "kontoauszug"),
    Sender("finanzamt", ("Finanzamt Musterstadt", "Steuerallee 4", "12345 Musterstadt"), "Bescheid für {n}",
           ("Bescheid über Einkommensteuer und Solidaritätszuschlag für das Jahr 202{n}.", "Steuernummer 123/456/{n}789 Veranlagung.",
            "Die Erstattung von {a} Euro wird überwiesen.", "Rechtsbehelfsbelehrung Einspruch innerhalb eines Monats"),
           "Steuer-Unterlagen", "Steuerbehoerde", "tax"),
    # payment reminder and credit note (built-in types since 2026-12-12): the rules know them from the subject line
    Sender("gasversorgung", ("Gasversorgung Talblick GmbH", "Brunnenweg 5", "34568 Talblick"), "2. Mahnung zur Rechnung GT-{n}",
           ("Leider ist unsere Rechnung GT-{n} über {a} Euro noch nicht beglichen.", "Wir berechnen eine Mahngebühr von 5 Euro.",
            "Bitte zahlen Sie innerhalb von sieben Tagen auf das bekannte Konto.", "Zählpunkt Gasanschluss Heizperiode Brennwert"),
           "Haushalt-Gas", "Gasversorger", "reminder"),
    Sender("bluebell", ("Bluebell Outdoor Ltd", "3 Meadow Row", "Leeds LS1 2AB"), "Credit note BO-{n}",
           ("We have credited {a} GBP for the returned tent and sleeping bag.", "Original order BO-{n}61, returned by courier.",
            "The amount will be refunded to your card within five days.", "Camping gear rucksack hiking boots"),
           "Freizeit", "Outdoorladen", "credit_note", True),
]
CUSTOM_TYPES = {"abschlag": "Abschlag", "utility_bill": "Utility bill", "kontoauszug": "Kontoauszug"}


@dataclass(frozen=True)
class Recipient:
    key: str
    name: str  # the person's or entity's name in Docs
    plain: tuple[str, ...]  # written so that Docs knows it at once
    variant: tuple[str, ...]  # written so that Docs has to learn it


RECIPIENTS = [
    Recipient("anna", "Anna Schmidt", ("Frau", "Anna Schmidt"), ("Familie Schmidt",)),
    Recipient("bob", "Bob Meier", ("Herrn", "Bob Meier"), ("Eheleute Meier",)),
    Recipient("verein", "Musikverein Harmonie", ("Musikverein Harmonie",), ("An den Vorstand", "MV Harmonie e.V.")),
    Recipient("ferienhaus", "Ferienhaus Ahorn", ("Ferienhaus Ahorn",), ("Haus Ahorn", "z. Hd. Vermietung")),
]
ADDRESS = {"anna": ("Gartenweg 3", "54321 Beispielstadt"), "bob": ("Lindenallee 8", "54321 Beispielstadt"),
           "verein": ("Probenraum, Schulstr. 2", "54322 Nachbarort"), "ferienhaus": ("Seeweg 1", "23999 Insel")}


def letter(sender: Sender, n: int, recipient: str = "anna", written: str = "plain", mention: str | None = None) -> str:
    """One letter: sender block, recipient's address block, subject, body. `mention` puts a name in the body only."""
    r = next(x for x in RECIPIENTS if x.key == recipient)
    to = r.plain if written == "plain" else r.variant
    amount = f"{40 + n * 7},{10 + n:02d}" if not sender.english else f"{40 + n * 7}.{10 + n:02d}"
    lines = [*sender.block, "", *to, *ADDRESS[recipient], "", sender.subject.format(n=n), ""]
    lines += [x.format(n=n, a=amount) for x in sender.body]
    if mention:
        lines.append(f"A copy goes to {mention}." if sender.english else f"Eine Kopie erhält {mention}.")
    lines += ["", "Kind regards" if sender.english else "Mit freundlichen Grüßen", sender.block[0]]
    return "\n".join(lines) + "\n"


@dataclass
class Score:
    """Hits per field, before and after learning."""
    rows: list[tuple[str, str, int, int]] = field(default_factory=list)  # (scenario, measure, hits, total)

    def add(self, scenario: str, measure: str, hits: int, total: int) -> float:
        self.rows.append((scenario, measure, hits, total))
        return hits / total if total else 0.0


REPORT = Score()
