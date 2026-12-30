"""Test papers: typical German documents with a real layout, all contents invented, to be printed, mistreated and scanned.

Every page carries a small QR code (DT-03-2: document 3, page 2), so a scan finds its way back to the text it should
give, whatever the file is called. Writes to testdata/paper/: one PDF with everything, one per document, the exact text
of every page (from the PDF) and what to do with it (ANLEITUNG.pdf and .md).

    backend/.venv/bin/python tools/paper/make.py      (needs Node with Playwright's Chromium and pdftotext)
"""
import html
import json
import os
import random
import subprocess
import tempfile
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "testdata" / "paper"
rnd = random.Random(7)

HANDLING = {
    "A": ("Nichts tun", "glatt lassen, das ist die Vergleichsseite"),
    "B": ("Brief", "zweimal quer falten wie für einen Fensterumschlag, wieder aufklappen, nicht glattbügeln"),
    "C": ("Kreuzfalte", "einmal längs und einmal quer falten, Falze fest nachziehen, aufklappen"),
    "D": ("Knüllen", "zu einer Kugel knüllen, mit der Hand wieder glattstreichen"),
    "E": ("Eselsohr und Riss", "eine Ecke umknicken (umgeknickt lassen), an einer Seite etwa 3 cm einreißen"),
    "F": ("Kaffee", "Tasse mit nassem Boden daraufstellen, ein paar Tropfen dazu, trocknen lassen"),
    "G": ("Abgeheftet", "lochen, die Blätter des Dokuments oben links tackern und zum Fotografieren geheftet lassen"),
    "H": ("Bearbeitet", "zwei Zeilen mit Textmarker anstreichen, mit Kugelschreiber eine Notiz an den Rand und eine Unterschrift"),
    "I": ("Gerollt", "eng zusammenrollen, eine Stunde mit Gummiband liegen lassen, danach wellt es sich"),
    "K": ("Klebezettel", "einen kleinen Klebezettel auf eine freie Stelle, die Kante darf ein paar Buchstaben verdecken"),
    "L": ("Blass", "blass drucken (Tonersparen oder Entwurf) oder einmal kopieren und die Kopie nehmen"),
    "M": ("Kassenbon", "beide Bons ausschneiden, einen einen Tag in der Hosentasche tragen, den anderen glatt lassen"),
}

e = html.escape


def eur(cents: int) -> str:
    s = f"{abs(cents) / 100:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return ("-" if cents < 0 else "") + s


def table(head, rows, right=(), foot=(), cls=""):
    cell = lambda tag, i, v: f'<{tag}{" class=r" if i in right else ""}>{v}</{tag}>'
    return (f'<table class="{cls}"><thead><tr>' + "".join(cell("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(cell("td", i, v) for i, v in enumerate(r)) + "</tr>" for r in rows) + "</tbody>"
            + ("<tfoot>" + "".join("<tr>" + "".join(cell("td", i, v) for i, v in enumerate(r)) + "</tr>" for r in foot) + "</tfoot>" if foot else "") + "</table>")


def letter(sender, line, to, facts, body, marks=True):
    """A business letter after DIN 5008 form B."""
    return (f'<div class="sender">{sender}</div><div class="window"><small>{line}</small>{"<br>".join(to)}</div>'
            f'<div class="facts">{"".join(f"<span>{a}</span><b>{b}</b>" for a, b in facts)}</div>'
            + ('<i class="mark" style="top:105mm"></i><i class="mark" style="top:148.5mm"></i><i class="mark" style="top:210mm"></i>' if marks else "")
            + f'<div class="body">{body}</div>')


TO = ["Frau", "Marlene Beispiel", "Lindenweg 12", "12345 Musterstadt"]
IBAN = "DE89 3704 0044 0532 0130 00"
DOCS = []


def doc(title, handling, pages, css="", landscape=False):
    """`handling`: letters for the whole document, or one list per page."""
    handling = handling if isinstance(handling[0], list) else [handling] * len(pages)
    DOCS.append({"title": title, "handling": handling, "pages": pages, "css": css, "landscape": landscape})


# 1 – craftsman's invoice
items = [("1", "Heizkörper Typ 22, 600 × 1000 mm", "2", "Stk", 18950), ("2", "Thermostatventil mit Fühler", "2", "Stk", 2890), ("3", "Kupferrohr 15 mm, isoliert", "7,5", "m", 1140),
         ("4", "Fittings und Kleinmaterial", "1", "psch", 4600), ("5", "Arbeitszeit Meister", "4", "Std", 7200), ("6", "Arbeitszeit Geselle", "6,5", "Std", 5850), ("7", "An- und Abfahrt", "2", "×", 3500)]
rows, net = [], 0
for p, name, q, unit, price in items:
    total = round(float(q.replace(",", ".")) * price); net += total
    rows.append((p, name, q, unit, eur(price), eur(total)))
vat = round(net * .19)
doc("Rechnung Handwerker", ["B"], [letter(
    '<div class="logo" style="background:#0b5d8f">HB</div><h1>Heizungsbau Beispiel GmbH</h1>Sanitär · Heizung · Klima', "Heizungsbau Beispiel GmbH · Werkstraße 3 · 12345 Musterstadt", TO,
    [("Rechnungsnummer", "RE-2026-0417"), ("Kundennummer", "20118"), ("Leistungsdatum", "19.11.2026"), ("Rechnungsdatum", "24.11.2026")],
    "<h2>Rechnung RE-2026-0417</h2><p>Sehr geehrte Frau Beispiel,</p><p>für die Erneuerung der Heizkörper im Wohn- und Arbeitszimmer berechnen wir Ihnen wie vereinbart:</p>"
    + table(["Pos.", "Bezeichnung", "Menge", "Einheit", "Einzelpreis €", "Gesamt €"], rows, (2, 4, 5), [("", "Summe netto", "", "", "", eur(net)), ("", "zzgl. 19 % Umsatzsteuer", "", "", "", eur(vat)), ("", "<b>Rechnungsbetrag</b>", "", "", "", f"<b>{eur(net + vat)}</b>")])
    + f"<p>Bitte überweisen Sie den Betrag bis zum <b>08.12.2026</b> auf das unten genannte Konto. Bei Zahlung innerhalb von 7 Tagen gewähren wir 2 % Skonto.</p><p>In der Rechnung sind {eur(28800 + 38025)} € Lohnkosten enthalten, die Sie nach § 35a EStG geltend machen können. Bewahren Sie diese Rechnung zwei Jahre auf.</p><p>Mit freundlichen Grüßen<br>Heizungsbau Beispiel GmbH</p>")
    + f'<div class="base"><div>Heizungsbau Beispiel GmbH<br>Werkstraße 3<br>12345 Musterstadt</div><div>Telefon 030 23125 014<br>info@heizung.example<br>www.heizung.example</div><div>IBAN {IBAN}<br>BIC COBADEFFXXX<br>Musterbank</div><div>Amtsgericht Musterstadt HRB 1234<br>USt-IdNr. DE123456788<br>Geschäftsführung: K. Beispiel</div></div>'])

# 2 – electricity, three pages
months = ["Dezember 2025", "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November 2026"]
use = [rnd.randint(180, 340) for _ in months]; kwh = sum(use); work = round(kwh * 31.42); base = 14388; gross = work + base; paid = 12 * 9200
bars = "".join(f'<div><i style="height:{u / 9:.1f}mm"></i><small>{m[:3]}</small></div>' for u, m in zip(use, months))
doc("Stromrechnung, drei Seiten", ["B", "G"], [
    letter('<h1 style="color:#1a7f37">Stadtwerke Musterstadt</h1>Energie für die Region', "Stadtwerke Musterstadt · Postfach 1100 · 12345 Musterstadt", TO,
           [("Vertragskonto", "4400 118 207"), ("Zählernummer", "1EMH0012345678"), ("Rechnungsnummer", "SW-88120934"), ("Datum", "10.12.2026")],
           f"<h2>Ihre Stromrechnung 2026</h2><p>Guten Tag Frau Beispiel,</p><p>vom 01.12.2025 bis 30.11.2026 haben Sie <b>{kwh // 1000}.{kwh % 1000:03d} kWh</b> Strom verbraucht.</p>"
           + table(["Ihre Abrechnung", "Betrag €"], [("Stromkosten brutto", eur(gross)), ("Ihre Abschläge (12 × 92,00 €)", eur(-paid))], (1,), [("<b>" + ("Nachzahlung" if gross > paid else "Guthaben") + "</b>", f"<b>{eur(abs(gross - paid))}</b>")])
           + f"<p>Den Betrag {'buchen wir am 28.12.2026 von Ihrem Konto ab' if gross > paid else 'überweisen wir Ihnen bis zum 28.12.2026'}. Ihr neuer Abschlag beträgt ab dem 01.01.2027 monatlich <b>{eur(round(gross / 12, -2))} €</b>.</p><p>Sie haben ein Sonderkündigungsrecht, wenn sich Ihre Preise ändern. Ihr Vertrag läuft bis zum 31.05.2027 und verlängert sich danach auf unbestimmte Zeit; die Kündigungsfrist beträgt einen Monat.</p><p>Einzelheiten finden Sie auf den folgenden Seiten.</p>"),
    f'<div class="body plain"><h2>Ihr Verbrauch im Einzelnen</h2><div class="bars">{bars}</div>' + table(["Monat", "Zählerstand", "Verbrauch kWh", "Arbeitspreis ct/kWh", "Kosten €"], [(m, f"{20412 + sum(use[:i + 1])}", u, "31,42", eur(round(u * 31.42))) for i, (m, u) in enumerate(zip(months, use))], (1, 2, 3, 4), [("Summe", "", kwh, "", eur(work))])
    + table(["Grundpreis", "Zeitraum", "Tage", "Kosten €"], [("143,88 € im Jahr", "01.12.2025 – 30.11.2026", "365", eur(base))], (2, 3)) + "</div>",
    '<div class="body plain"><h2>Preisbestandteile und Hinweise</h2>' + table(["Bestandteil", "ct/kWh"], [("Beschaffung und Vertrieb", "13,870"), ("Netzentgelt", "8,420"), ("Stromsteuer", "2,050"), ("Konzessionsabgabe", "1,590"), ("KWKG-Umlage", "0,277"), ("Offshore-Netzumlage", "0,196"), ("Umsatzsteuer 19 %", "5,017")], (1,))
    + '<div class="small">' + "".join(f"<p><b>{h}</b> {t}</p>" for h, t in [("Verbrauch vergleichen.", "Ein Haushalt mit drei Personen verbraucht in einer Wohnung ohne elektrische Warmwasserbereitung im Mittel 2.500 kWh im Jahr, mit elektrischer Warmwasserbereitung 3.600 kWh."), ("Fragen und Beschwerden.", "Wenden Sie sich zuerst an unseren Kundenservice unter 030 23125 200, montags bis freitags von 8 bis 18 Uhr. Wir antworten innerhalb von vier Wochen."), ("Schlichtung.", "Können wir Ihrer Beschwerde nicht abhelfen, steht Ihnen die Schlichtungsstelle Energie offen. Der Antrag ist kostenfrei."), ("Stromkennzeichnung.", "Erneuerbare Energien 64,1 %, Erdgas 17,3 %, Kohle 16,2 %, sonstige 2,4 %. Umweltauswirkungen: 212 g CO₂ und 0,0001 g radioaktiver Abfall je Kilowattstunde."), ("Zählerstand selbst ablesen.", "Teilen Sie uns den Stand bis zum 15. eines Monats mit. Ohne Angabe schätzen wir den Verbrauch nach dem Vorjahr.")]) + "</div></div>"])

# 3 – official notice, two pages
doc("Bescheid einer Behörde, zwei Seiten", ["B"], [
    letter('<h1 style="font-family:Liberation Serif">Stadt Musterstadt</h1>Der Oberbürgermeister · Amt für Finanzen', "Stadt Musterstadt · Rathausplatz 1 · 12345 Musterstadt", TO,
           [("Aktenzeichen", "20.3-GrA-0077/26"), ("Bearbeitung", "Herr Muster, Zimmer 214"), ("Telefon", "030 23125 330"), ("Datum", "02.12.2026")],
           "<h2>Bescheid über Grundbesitzabgaben 2027</h2><p>Objekt: Lindenweg 12, Flur 4, Flurstück 118/2</p><p>Sehr geehrte Frau Beispiel,</p><p>für das oben genannte Grundstück werden die Abgaben für das Kalenderjahr 2027 wie folgt festgesetzt:</p>"
           + table(["Abgabe", "Bemessung", "Satz", "Jahresbetrag €"], [("Grundsteuer B", "Messbetrag 74,20 €", "480 v. H.", "356,16"), ("Straßenreinigung", "16 Frontmeter", "2,35 €", "37,60"), ("Niederschlagswasser", "142 m²", "0,89 €", "126,38"), ("Abfall, 120 l, 14-täglich", "1 Behälter", "198,00 €", "198,00")], (2, 3), [("<b>Summe</b>", "", "", "<b>718,14</b>")])
           + table(["Fälligkeit", "15.02.2027", "15.05.2027", "15.08.2027", "15.11.2027"], [("Betrag €", "179,54", "179,54", "179,53", "179,53")], (1, 2, 3, 4)) + "<p>Bitte geben Sie bei jeder Zahlung das Aktenzeichen an.</p>"),
    '<div class="body plain"><p class="r">Seite 2 zum Bescheid vom 02.12.2026, 20.3-GrA-0077/26</p><h3>Begründung</h3><p>Grundlage der Festsetzung sind das Grundsteuergesetz, das Kommunalabgabengesetz und die Satzungen der Stadt Musterstadt in der jeweils gültigen Fassung. Der Grundsteuermessbetrag wurde vom Finanzamt mit Bescheid vom 14.03.2025 festgestellt; die Stadt ist daran gebunden.</p><p>Dieser Bescheid gilt auch für die folgenden Jahre, solange kein neuer Bescheid ergeht. Änderungen der Eigentumsverhältnisse sind innerhalb eines Monats schriftlich anzuzeigen.</p><h3>Rechtsbehelfsbelehrung</h3><p>Gegen diesen Bescheid kann innerhalb eines Monats nach Bekanntgabe Widerspruch erhoben werden. Der Widerspruch ist schriftlich oder zur Niederschrift bei der Stadt Musterstadt, Rathausplatz 1, 12345 Musterstadt, einzulegen. Er hat keine aufschiebende Wirkung; die festgesetzten Beträge sind auch dann fristgerecht zu zahlen.</p><h3>Zahlungsweg</h3><p>IBAN ' + IBAN + ", BIC COBADEFFXXX, Musterbank. Gläubiger-Identifikationsnummer DE98ZZZ09999999999.</p><p>Dieser Bescheid wurde maschinell erstellt und ist ohne Unterschrift gültig.</p></div>"])

# 4 – reminder, serif
doc("Mahnung", ["D"], [letter("<h1>Möbelhaus Muster KG</h1>Einrichten mit Verstand", "Möbelhaus Muster KG · Ringstraße 80 · 12345 Musterstadt", TO,
    [("Kundennummer", "77-3021"), ("Rechnung", "2026-10-5512"), ("Datum", "01.12.2026")],
    "<h2>2. Mahnung</h2><p>Sehr geehrte Frau Beispiel,</p><p>auf unsere Zahlungserinnerung vom 14.11.2026 haben wir leider keine Antwort erhalten. Folgender Betrag ist weiterhin offen:</p>" + table(["Rechnung", "vom", "fällig am", "Betrag €"], [("2026-10-5512", "12.10.2026", "26.10.2026", "849,00"), ("Mahngebühr", "", "", "5,00"), ("Verzugszinsen", "26.10. – 01.12.2026", "", "6,12")], (3,), [("<b>Offener Betrag</b>", "", "", "<b>860,12</b>")])
    + "<p>Wir bitten Sie, den Betrag bis spätestens <b>15.12.2026</b> zu zahlen. Andernfalls geben wir die Forderung ohne weitere Ankündigung an ein Inkassounternehmen ab. Die dadurch entstehenden Kosten gehen zu Ihren Lasten.</p><p>Hat sich Ihre Zahlung mit diesem Schreiben überschnitten, betrachten Sie es bitte als gegenstandslos.</p><p>Mit freundlichen Grüßen</p><p>Möbelhaus Muster KG<br>Buchhaltung</p>")], "font-family:Liberation Serif,serif;font-size:11.5pt")

# 5 – bank statement, dense, two pages
who = ["Supermarkt Beispiel", "Tankstelle Nord", "Stadtwerke Musterstadt", "Apotheke am Markt", "Bäckerei Muster", "Versicherung Beispiel AG", "Verkehrsbetriebe", "Buchhandlung Beispiel", "Telefon Muster GmbH", "Baumarkt Beispiel", "Miete Hausverwaltung", "Gehalt Beispiel AG", "Drogerie Muster", "Restaurant Linde", "Sportverein Musterstadt"]
bal, pages5 = 241837, []
for pg in range(2):
    r = [("", "", "Kontostand am 31.10.2026" if pg == 0 else "Übertrag", eur(bal))]
    for i in range(30):
        w = who[11] if (pg, i) == (1, 28) else who[10] if (pg, i) == (0, 1) else rnd.choice(who[:10] + who[12:]); a = 318450 if w.startswith("Gehalt") else -rnd.randint(320, 14990) if not w.startswith("Miete") else -98500
        bal += a; d = 1 + pg * 15 + i // 2
        r.append((f"{d:02d}.11.", f"{d:02d}.11.", f"{w}, {rnd.choice(['Kartenzahlung', 'Lastschrift', 'Überweisung', 'Dauerauftrag'])} {rnd.randint(10**9, 10**10 - 1)}", eur(a)))
    pages5.append(f'<div class="body plain dense"><h2>Musterbank · Kontoauszug 11/2026</h2><p>Marlene Beispiel · IBAN {IBAN} · Blatt {pg + 1} von 2</p>' + table(["Buchung", "Wert", "Vorgang", "Betrag €"], r, (3,), [("", "", "<b>Neuer Kontostand</b>" if pg else "<b>Übertrag</b>", f"<b>{eur(bal)}</b>")]) + "</div>")
doc("Kontoauszug, zwei Seiten", [["A"], ["C"]], pages5, "font-size:8.5pt")


def code(text: str) -> str:
    q = segno.make(text, error="h", micro=False)
    side = q.symbol_size(border=0)[0]
    return q.svg_inline(border=0).replace("<svg ", f'<svg viewBox="0 0 {side} {side}" ', 1)


# 6 – two till receipts to cut out
def receipt(shop, items, card, pid):
    tot = sum(p for _, p in items); n = round(tot / 1.07)
    return (f'<div class="bon"><center><b>{shop}</b><br>Marktplatz 5<br>12345 Musterstadt<br>Tel. 030 23125 77</center><hr>' + "".join(f"<p><span>{e(a)}</span><span>{eur(b)} A</span></p>" for a, b in items)
            + f'<hr><p class="sum"><span>SUMME EUR</span><span>{eur(tot)}</span></p><p><span>{card}</span><span>{eur(tot)}</span></p><hr><p><span>A 7,0 % Netto</span><span>{eur(n)}</span></p><p><span>MwSt</span><span>{eur(tot - n)}</span></p><hr><p><span>28.11.2026 17:42</span><span>Kasse 3</span></p><p><span>Bon-Nr. 4711</span><span>TSE 88120</span></p><center>Vielen Dank für Ihren Einkauf!<br>Umtausch nur mit Bon<br>{code(pid)}</center></div>')


doc("Zwei Kassenbons zum Ausschneiden", ["M"], ['<div class="bons">' + receipt("SUPERMARKT BEISPIEL", [("Vollmilch 3,5% 1l", 129), ("Bauernbrot 750g", 345), ("Bananen 1,124 kg", 224), ("Butter 250g", 229), ("Eier 10 Stk Freiland", 319), ("Tomaten Rispe", 289), ("Gouda jung 400g", 399), ("Kaffee gemahlen", 749), ("Pfand 0,25", 25)], "EC-Karte", "DT-06-A") + receipt("BÄCKEREI MUSTER", [("Brötchen 6 x 0,42", 252), ("Laugenstange", 145), ("Apfelkuchen Stück", 295), ("Kaffee klein", 240)], "BAR", "DT-06-B") + "</div>"])

# 7 – insurance policy, two columns, small print
para = ["Der Versicherer ersetzt den Wiederbeschaffungswert der versicherten Sachen am Tag des Schadens, höchstens jedoch die vereinbarte Versicherungssumme.", "Der Versicherungsnehmer hat jeden Schaden unverzüglich, spätestens innerhalb einer Woche, anzuzeigen und eine Liste der abhandengekommenen Sachen vorzulegen.", "Nicht versichert sind Schäden durch Vorsatz, Krieg, innere Unruhen, Kernenergie sowie allmähliche Einwirkung von Feuchtigkeit.", "Der Vertrag verlängert sich um jeweils ein Jahr, wenn er nicht spätestens drei Monate vor Ablauf in Textform gekündigt wird.", "Nach einem Versicherungsfall können beide Parteien den Vertrag kündigen. Die Kündigung muss spätestens einen Monat nach Abschluss der Verhandlungen über die Entschädigung zugehen.", "Ändert sich der Beitragssatz, ohne dass sich der Umfang des Schutzes ändert, kann der Versicherungsnehmer mit Frist von einem Monat kündigen.", "Wertsachen sind bis zu 20 % der Versicherungssumme mitversichert, Bargeld außerhalb eines Wertschutzschranks bis 1.500 €.", "Fahrräder sind gegen einfachen Diebstahl versichert, wenn sie mit einem Schloss gesichert waren; die Entschädigung ist auf 2.000 € begrenzt."]
doc("Versicherungsschein mit Kleingedrucktem", ["I"], ['<div class="body plain"><div class="band" style="background:#7a1f3d">Versicherung Beispiel AG</div><h2>Versicherungsschein Hausrat</h2>' + table(["Versicherungsschein-Nr.", "Beginn", "Ablauf", "Jahresbeitrag €"], [("HR 40.118.207-5", "01.02.2027, 0 Uhr", "01.02.2028", "148,75")], (3,)) + table(["Versicherte Gefahr", "Summe €", "Selbstbeteiligung €"], [("Feuer, Blitz, Explosion", "65.000", "0"), ("Einbruchdiebstahl, Raub", "65.000", "150"), ("Leitungswasser", "65.000", "150"), ("Sturm, Hagel", "65.000", "150"), ("Fahrraddiebstahl", "2.000", "0")], (1, 2)) + '<h3>Auszug aus den Bedingungen</h3><div class="fine">' + "".join(f"<p><b>§ {i + 1}</b> {p}</p>" for i, p in enumerate(para * 2)) + "</div></div>"])

# 8 – lab report
labs = [("Hämoglobin", "14,2", "g/dl", "12,0 – 15,5", ""), ("Leukozyten", "6,8", "/nl", "3,9 – 10,2", ""), ("Thrombozyten", "251", "/nl", "150 – 370", ""), ("Glukose nüchtern", "104", "mg/dl", "70 – 99", "↑"), ("Kreatinin", "0,81", "mg/dl", "0,50 – 0,90", ""), ("Cholesterin gesamt", "218", "mg/dl", "&lt; 200", "↑"), ("LDL-Cholesterin", "131", "mg/dl", "&lt; 116", "↑"), ("HDL-Cholesterin", "62", "mg/dl", "&gt; 45", ""), ("Triglyceride", "125", "mg/dl", "&lt; 150", ""), ("TSH basal", "1,94", "mU/l", "0,27 – 4,20", ""), ("Ferritin", "23", "µg/l", "15 – 150", ""), ("Vitamin D (25-OH)", "18", "ng/ml", "30 – 60", "↓")]
doc("Laborbefund", ["F"], [letter('<h1 style="color:#444">Praxis Dr. med. Muster</h1>Fachärztin für Allgemeinmedizin', "Praxis Dr. Muster · Gartenstraße 9 · 12345 Musterstadt", TO, [("Geboren", "04.05.1980"), ("Entnahme", "25.11.2026, 08:10"), ("Befund vom", "27.11.2026")], "<h2>Laborbefund</h2>" + table(["Untersuchung", "Wert", "Einheit", "Referenz", ""], labs, (1,)) + "<p><b>Beurteilung:</b> Leicht erhöhter Nüchternzucker und erhöhte Blutfette. Vitamin-D-Mangel. Wir empfehlen eine Kontrolle in drei Monaten und bitten um einen Termin bis zum 28.02.2027.</p><p>Mit freundlichen Grüßen<br>Dr. med. A. Muster</p>")], "font-family:Carlito,sans-serif;font-size:11pt")

# 9 – contract, three pages
sec = [("Mietsache", "Vermietet wird die Wohnung im 2. Obergeschoss links, Lindenweg 12, 12345 Musterstadt, bestehend aus drei Zimmern, Küche, Bad, Flur und Balkon, mit einer Wohnfläche von 78,5 m². Mitvermietet sind der Kellerraum Nr. 4 und ein Stellplatz."), ("Mietzeit", "Das Mietverhältnis beginnt am 01.02.2027 und läuft auf unbestimmte Zeit. Beide Parteien verzichten für die Dauer von zwölf Monaten auf das Recht zur ordentlichen Kündigung."), ("Miete und Nebenkosten", "Die Grundmiete beträgt monatlich 845,00 €. Daneben zahlt der Mieter Vorauszahlungen für Betriebskosten von 140,00 € und für Heizung und Warmwasser von 95,00 €. Die Gesamtmiete beträgt 1.080,00 €."), ("Zahlung", "Die Miete ist im Voraus, spätestens am dritten Werktag eines Monats, auf das Konto des Vermieters zu zahlen. Für die Rechtzeitigkeit kommt es auf die Erteilung des Auftrags an."), ("Kaution", "Der Mieter leistet eine Kaution in Höhe von drei Grundmieten, also 2.535,00 €. Er ist berechtigt, sie in drei gleichen monatlichen Teilen zu zahlen."), ("Schönheitsreparaturen", "Der Mieter verpflichtet sich, während der Mietzeit die Räume pfleglich zu behandeln und Schönheitsreparaturen auszuführen, soweit sie durch seinen Gebrauch erforderlich werden."), ("Kleinreparaturen", "Die Kosten kleiner Instandhaltungen trägt der Mieter bis zu 100,00 € im Einzelfall und höchstens 6 % der Jahresgrundmiete im Kalenderjahr."), ("Tierhaltung", "Kleintiere sind erlaubt. Das Halten von Hunden und Katzen bedarf der Zustimmung des Vermieters, die nur aus wichtigem Grund versagt werden darf."), ("Untervermietung", "Eine Untervermietung ist nur mit vorheriger Erlaubnis des Vermieters in Textform zulässig."), ("Betreten der Wohnung", "Der Vermieter darf die Wohnung nach Ankündigung von mindestens drei Tagen zu üblichen Tageszeiten betreten, wenn ein sachlicher Grund besteht."), ("Kündigung", "Die Kündigung muss schriftlich bis zum dritten Werktag eines Monats zum Ablauf des übernächsten Monats erfolgen. Für den Vermieter verlängert sich die Frist nach fünf und acht Jahren um jeweils drei Monate."), ("Rückgabe", "Bei Ende des Mietverhältnisses ist die Mietsache geräumt, sauber und mit allen Schlüsseln zurückzugeben. Einbauten sind zu entfernen, wenn nichts anderes vereinbart ist.")]
cl = lambda a, b: "".join(f"<h3>§ {i + 1} {h}</h3><p>{t}</p>" for i, (h, t) in list(enumerate(sec))[a:b])
doc("Mietvertrag, drei Seiten", ["H", "G"], [
    '<div class="body plain"><h1>Mietvertrag über Wohnraum</h1><p>zwischen</p><p><b>Karl Muster</b>, Ringstraße 4, 12345 Musterstadt<br>– nachfolgend „Vermieter“ –</p><p>und</p><p><b>Marlene Beispiel</b>, Lindenweg 12, 12345 Musterstadt<br>– nachfolgend „Mieterin“ –</p>' + cl(0, 4) + "</div>",
    '<div class="body plain">' + cl(4, 9) + "</div>",
    '<div class="body plain">' + cl(9, 12) + '<p>Änderungen dieses Vertrags bedürfen der Textform. Ist eine Bestimmung unwirksam, bleibt der übrige Vertrag bestehen.</p><div class="sign"><div>Ort, Datum</div><div>Ort, Datum</div><div>Unterschrift Vermieter</div><div>Unterschrift Mieterin</div></div></div>'], "font-family:Liberation Serif,serif;font-size:12pt;line-height:1.45")

# 10 – form
f = lambda label, w: f'<div class="f" style="width:{w}%"><small>{label}</small></div>'
doc("Formular zum Ausfüllen", ["H", "K"], ['<div class="body plain form"><h2>Antrag auf Erstattung von Auslagen</h2><p>Bitte in Druckbuchstaben mit blauem oder schwarzem Stift ausfüllen (erfundene Angaben).</p><div class="fs">' + "".join(f(a, b) for a, b in [("Name, Vorname", 60), ("Personalnummer", 40), ("Straße, Hausnummer", 60), ("PLZ, Ort", 40), ("IBAN", 100), ("Zeitraum von", 25), ("bis", 25), ("Anlass der Reise", 50)]) + "</div><h3>Art der Auslagen</h3><p class=\"tick\">" + "".join(f"<span><i></i>{x}</span>" for x in ["Fahrtkosten", "Übernachtung", "Verpflegung", "Porto", "Fortbildung", "Sonstiges"]) + "</p>" + table(["Datum", "Beschreibung", "Beleg-Nr.", "Betrag €"], [("&nbsp;", "", "", "")] * 8, (3,), [("<b>Summe</b>", "", "", "")], "blank") + '<p class="tick"><span><i></i>Belege liegen im Original bei.</span></p><div class="sign"><div>Ort, Datum</div><div>Unterschrift</div></div></div></div>'])

# 11 – coloured flyer: dark band to the edge, picture-like area, coloured boxes
doc("Farbiges Angebot mit dunklem Kopf", ["E"], ['<div class="flyer"><header>Gartencenter Beispiel<small>Frühjahrsangebote 2027</small></header><div class="pic"></div><div class="boxes">' + "".join(f'<div style="background:{c}"><b>{n}</b><span>{t}</span><strong>{p} €</strong></div>' for c, n, t, p in [("#fff3c4", "Rosen", "Strauchrose, 3-Liter-Topf, verschiedene Farben", "12,99"), ("#d9f0d3", "Kräuter", "Basilikum, Thymian, Salbei im Tontopf", "3,49"), ("#d6e9fb", "Teichpflanzen", "Seerose winterhart, Pflanzkorb", "18,90"), ("#fbdcdc", "Tomaten", "Jungpflanze, alte Sorten, veredelt", "4,29")]) + '</div><p>Gültig vom 01.03.2027 bis 31.03.2027, solange der Vorrat reicht. Öffnungszeiten: Montag bis Samstag 9 bis 19 Uhr. Gartenstraße 200, 12345 Musterstadt.</p></div>'])

# 12 – delivery note, landscape
goods = ["Ordner A4 breit, blau", "Kopierpapier 80 g/m², 500 Blatt", "Toner schwarz XL", "Kugelschreiber blau, 50er", "Heftklammern 24/6", "Versandtaschen C4, 250er", "Klebezettel 76 × 76 mm", "Textmarker sortiert", "Locher bis 30 Blatt", "Register A–Z", "Batterien AA, 20er", "USB-Stick 64 GB"]
doc("Lieferschein im Querformat", ["C"], ['<div class="body plain"><h2>Bürobedarf Muster OHG · Lieferschein LS-26-90412</h2><p>Lieferung an: Verein Beispiel e. V., Vereinsweg 1, 12345 Musterstadt · Bestellung B-1187 vom 20.11.2026 · Lieferdatum 26.11.2026 · 3 Pakete, 27,4 kg</p>' + table(["Pos.", "Artikel-Nr.", "Bezeichnung", "bestellt", "geliefert", "Rückstand", "Karton", "geprüft"], [(i + 1, f"{rnd.randint(10000, 99999)}-{rnd.randint(10, 99)}", g, (q := rnd.randint(1, 20)), (k := q - rnd.choice([0, 0, 0, 1])), q - k or "–", rnd.randint(1, 3), "☐") for i, g in enumerate(goods)], (0, 3, 4, 5, 6)) + "<p>Bitte prüfen Sie die Ware sofort auf Vollständigkeit und melden Sie Schäden innerhalb von drei Tagen.</p></div>"], landscape=True)

# 13 – chart: type sizes, grey, fine lines, inverse print
words = "Vertrag Kündigung 0123456789 Straße Größe Übernahme IBAN 1,50 €"
doc("Prüfblatt: Schriftgrößen und Kontrast", ["L"], ['<div class="body plain"><h2>Prüfblatt</h2>' + "".join(f'<p style="font-size:{s}pt;margin:1.1mm 0">{s} pt {words}</p>' for s in (4, 5, 6, 7, 8, 9, 10, 12, 14)) + "<h3>Grauer Druck</h3>" + "".join(f'<p style="color:rgb({g},{g},{g});margin:1mm 0">Grau {round(100 - g / 2.55)} % {words}</p>' for g in (0, 90, 130, 160, 185, 205)) + "<h3>Farbiger Druck</h3>" + "".join(f'<p style="color:{c};margin:1mm 0">{n} {words}</p>' for n, c in [("Rot", "#c00"), ("Blau", "#06c"), ("Grün", "#080"), ("Gelb", "#d9b500")]) + "<h3>Schrift auf Fläche</h3>" + "".join(f'<p style="background:{b};color:{c};padding:1.5mm;margin:1mm 0">{words}</p>' for b, c in [("#222", "#fff"), ("#0b5d8f", "#fff"), ("#ffe28a", "#000"), ("#ddd", "#000")]) + '<div class="wedge">' + "".join(f'<i style="background:rgb({v},{v},{v})"></i>' for v in range(0, 256, 17)) + '</div><p style="font-family:Liberation Serif">Serifen: ' + words + '</p><p style="font-family:Liberation Mono">Feste Breite: ' + words + "</p><p><i>Kursiv: " + words + "</i></p></div>"])

CSS = """@page{margin:0;size:A4}@page quer{size:A4 landscape;margin:0}*{box-sizing:border-box}body{margin:0;-webkit-print-color-adjust:exact}
.page{position:relative;width:210mm;height:296.8mm;overflow:hidden;break-after:page;font:10pt/1.4 'Liberation Sans',sans-serif;color:#111}.page.quer{page:quer;width:297mm;height:209.8mm}
h1{font-size:17pt;margin:0 0 1mm}h2{font-size:13pt;margin:0 0 3mm}h3{font-size:1.05em;margin:4mm 0 1mm}p{margin:0 0 2.5mm}.r{text-align:right}
.sender{position:absolute;left:25mm;top:12mm;right:20mm}.logo{float:right;width:18mm;height:18mm;color:#fff;font:bold 18pt/18mm 'Liberation Sans';text-align:center}
.window{position:absolute;left:25mm;top:45mm;width:80mm;font-size:10.5pt}.window small{display:block;font-size:6.5pt;text-decoration:underline;margin-bottom:4mm}
.facts{position:absolute;right:20mm;top:48mm;width:68mm;display:grid;grid-template-columns:auto auto;gap:.8mm 3mm;font-size:8.5pt}.mark{position:absolute;left:0;width:6mm;border-top:.25mm solid #555}
.body{position:absolute;left:25mm;right:20mm;top:97mm}.body.plain{top:20mm}.quer .body{left:15mm;right:15mm}table{width:100%;border-collapse:collapse;margin:2mm 0 4mm}
th{text-align:left;border-bottom:.4mm solid #333;padding:1mm;font-size:.92em}td{padding:1mm;border-bottom:.15mm solid #bbb}tfoot td{border-bottom:0}td.r,th.r{text-align:right}.dense td{padding:.75mm 1mm}
.base{position:absolute;left:25mm;right:20mm;bottom:19mm;border-top:.2mm solid #888;padding-top:2mm;display:grid;grid-template-columns:repeat(4,auto);gap:4mm;font-size:6.8pt;color:#444}
.bars{display:flex;gap:3mm;height:46mm;align-items:flex-end;margin-bottom:5mm}.bars div{flex:1;text-align:center}.bars i{display:block;background:#1a7f37}.small{font-size:8pt;margin-top:6mm}
.fine{columns:2;column-gap:7mm;font-size:6.5pt;line-height:1.35;text-align:justify}.band{margin:-6mm 0 8mm;padding:4mm;color:#fff;font-size:14pt;font-weight:bold}
.bons{position:absolute;left:18mm;top:15mm;display:flex;gap:16mm;align-items:flex-start}.bon{width:76mm;border:.2mm dashed #999;padding:6mm 5mm;font:9.5pt/1.35 'Liberation Mono',monospace}.bon p{display:flex;justify-content:space-between;margin:0}.bon hr{border:0;border-top:.3mm dashed #333}.bon .sum{font-weight:bold;font-size:12pt}.bon center{margin:1mm 0}.bon svg{width:12mm;height:12mm;margin-top:2mm}
.sign{display:grid;grid-template-columns:1fr 1fr;gap:16mm 14mm;margin-top:20mm}.sign div{border-top:.25mm solid #111;padding-top:1mm;font-size:8pt}
.fs{display:flex;flex-wrap:wrap}.f{height:13mm;border:.25mm solid #666;margin:-.12mm;padding:.6mm 1.5mm}.f small{font-size:6.5pt;color:#444}.tick{display:flex;flex-wrap:wrap;gap:2mm 8mm}.tick i{display:inline-block;width:3.6mm;height:3.6mm;border:.3mm solid #222;margin-right:2mm;vertical-align:-.6mm}.blank td{height:8.5mm;border:.15mm solid #777}
.flyer header{background:#12382a;color:#fff;font:bold 26pt/1.2 'Liberation Sans';padding:14mm 20mm 10mm}.flyer header small{display:block;font-size:13pt;font-weight:normal}.flyer .pic{height:85mm;background:radial-gradient(circle at 25% 60%,#e85d75 0 9%,transparent 10%),radial-gradient(circle at 45% 40%,#f7c948 0 12%,transparent 13%),radial-gradient(circle at 70% 62%,#b967c7 0 10%,transparent 11%),radial-gradient(circle at 85% 30%,#fff 0 7%,transparent 8%),linear-gradient(#8ec5e8,#cfe8d0 55%,#3c7a3f 56%,#1f4f28)}
.boxes{display:grid;grid-template-columns:1fr 1fr;gap:5mm;padding:8mm 20mm}.boxes div{padding:5mm;display:grid;gap:1mm}.boxes b{font-size:15pt}.boxes strong{font-size:20pt;color:#a11}.flyer>p{padding:0 20mm;font-size:8.5pt}
.wedge{display:flex;height:9mm;margin:4mm 0}.wedge i{flex:1}
.code{position:absolute;right:9mm;bottom:7mm;display:flex;gap:2mm;align-items:flex-end;font-size:6pt;line-height:1.25;color:#333;text-align:right}.code svg{width:11mm;height:11mm}"""


def page_html(d, no, i, n):
    pid = f"DT-{no:02d}-{i}"
    qr = code(pid)
    h = " + ".join(d["handling"][i - 1])
    return (f'<section class="page{" quer" if d["landscape"] else ""}" style="{d["css"]}">{d["pages"][i - 1]}'
            f'<div class="code"><div>{pid} · Blatt {i} von {n} · Behandlung {h}<br>Testdokument, alle Angaben erfunden</div>{qr}</div></section>')


def handled(d) -> str:
    each = [" + ".join(h) for h in d["handling"]]
    return each[0] if len(set(each)) == 1 else ", ".join(f"Blatt {i}: {h}" for i, h in enumerate(each, 1))


def guide() -> tuple[str, str]:
    total = sum(len(d["pages"]) for d in DOCS)
    lots = [(f"DT-{n:02d}", d["title"], len(d["pages"]), handled(d)) for n, d in enumerate(DOCS, 1)]
    steps = ["Alles einmal drucken: <b>alle.pdf</b>, einseitig, in Originalgröße (100 %, nicht „an Seite anpassen“), in Farbe, wenn möglich.",
             "<b>Runde 1, unberührt:</b> den ganzen Stapel durch den Scanner, <b>300 dpi, Farbe</b>, eine PDF-Datei. Das ist der Vergleich.",
             "Die Blätter behandeln. Der Buchstabe steht unten auf jedem Blatt, die Bedeutung in der Tabelle.",
             "<b>Runde 2, behandelt:</b> alles noch einmal mit <b>300 dpi, Farbe</b>. Was nicht durch den Einzug geht, auf das Glas.",
             "<b>Runde 3, Auflösungen:</b> nur DT-01, DT-05, DT-07 und DT-13 mit <b>100, 200 und 600 dpi</b>, dazu einmal <b>200 dpi Schwarzweiß</b> (nicht Grau).",
             "<b>Runde 4, Scannerfehler:</b> fünf beliebige Blätter schief auf das Glas (etwa 5 bis 10 Grad), eins kopfüber, eins quer, eins mit offenem Deckel.",
             "<b>Runde 5, Handy:</b> jedes Blatt einmal mit der normalen Kamera-App, so wie du es im Alltag tun würdest. Dabei abwechseln: Holztisch, weißer Tisch, gemusterte Decke, in der Hand; Tageslicht, Lampe von der Seite mit Schatten der Hand, Blitz. Fünf Fotos absichtlich schlecht: zwei mit abgeschnittener Ecke, zwei verwackelt, eins sehr dunkel."]
    notes = ["Dateinamen, Reihenfolge und ob eine Datei je Blatt oder eine für alles sind egal: Der kleine Code unten rechts sagt, welches Blatt es ist. Er darf ruhig leiden, bitte aber nicht ganz abdecken.",
             "Einstellungen wie „Text verbessern“, „automatisch gerade richten“ oder „leere Seiten überspringen“ am Scanner bitte ausschalten.", "Handyfotos unverändert als JPG oder HEIC schicken, nicht über einen Messenger (der verkleinert sie).", "Beim Formular DT-10 und bei Unterschriften nur erfundene Namen verwenden: Die Bilder kommen in ein öffentliches Repository.", "Wenn die Zeit knapp ist: Runde 2 und 5 sind am wichtigsten."]
    h = ('<section class="page"><div class="body plain" style="font-size:9.3pt"><h1>Anleitung für die Testdokumente</h1>' + f"<p>{len(DOCS)} Dokumente, {total} Blätter. Alle Angaben sind erfunden.</p><ol>" + "".join(f"<li>{s}</li>" for s in steps) + "</ol><h3>Hinweise</h3><ul>" + "".join(f"<li>{s}</li>" for s in notes) + "</ul></div></section>"
         '<section class="page"><div class="body plain" style="font-size:9.3pt"><h2>Behandlung</h2>' + table(["", "Name", "Was tun"], [(f"<b>{k}</b>", a, b) for k, (a, b) in HANDLING.items()]) + "<p>Stehen zwei Buchstaben auf dem Blatt, bitte beides.</p><h2>Dokumente</h2>" + table(["Nr.", "Dokument", "Blätter", "Behandlung"], lots, (2,)) + "</div></section>")
    strip = lambda s: s.replace("<b>", "**").replace("</b>", "**")
    md = (f"# Anleitung für die Testdokumente\n\n{len(DOCS)} Dokumente, {total} Blätter. Alle Angaben sind erfunden. Erzeugt von `tools/paper/make.py`.\n\n" + "\n".join(f"{i}. {strip(s)}" for i, s in enumerate(steps, 1)) + "\n\n## Hinweise\n\n" + "\n".join(f"- {strip(s)}" for s in notes)
          + "\n\n## Behandlung\n\n| | Name | Was tun |\n|---|---|---|\n" + "\n".join(f"| **{k}** | {a} | {b} |" for k, (a, b) in HANDLING.items()) + "\n\n## Dokumente\n\n| Nr. | Dokument | Blätter | Behandlung |\n|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in lots) + "\n")
    return h, md


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wrap = lambda body: f'<!doctype html><html lang="de"><meta charset="utf-8"><style>{CSS}</style><body>{body}</body></html>'
    jobs, every = [], ""
    names = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}
    for n, d in enumerate(DOCS, 1):
        body = "".join(page_html(d, n, i, len(d["pages"])) for i in range(1, len(d["pages"]) + 1))
        every += body
        slug = "".join(names.get(c, c) if c.isalnum() else "-" for c in d["title"].lower().split(",")[0].split(":")[0])
        jobs.append((f"DT-{n:02d}-{slug}", wrap(body), d))
    g, md = guide()
    (OUT / "ANLEITUNG.md").write_text(md)
    with tempfile.TemporaryDirectory() as tmp:
        todo = []
        for name, page in [(j[0], j[1]) for j in jobs] + [("alle", wrap(every)), ("ANLEITUNG", wrap(g))]:
            (Path(tmp) / f"{name}.html").write_text(page)
            todo.append([f"{tmp}/{name}.html", str(OUT / f"{name}.pdf")])
        js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();for(const [a,o] of JSON.parse(process.argv[1])){await p.goto('file://'+a);await p.pdf({path:o,preferCSSPageSize:true,printBackground:true})}await b.close()})()"
        subprocess.run(["node", "-e", js, json.dumps(todo)], check=True, env=os.environ)
    for n, (name, _, d) in enumerate(jobs, 1):
        text = subprocess.run(["pdftotext", "-layout", str(OUT / f"{name}.pdf"), "-"], capture_output=True, text=True, check=True).stdout.split("\f")[:-1]
        assert len(text) == len(d["pages"]), f"{name}: {len(text)} pages instead of {len(d['pages'])}"
        for i, t in enumerate(text, 1):
            (OUT / f"DT-{n:02d}-{i}.txt").write_text(t.strip("\n") + "\n")
        if d["handling"][0] == ["M"]:  # the receipts are cut out: each has its own code and text
            for part, x in (("A", 50), ("B", 311)):
                t = subprocess.run(["pdftotext", "-layout", "-x", str(x), "-y", "40", "-W", "217", "-H", "420", str(OUT / f"{name}.pdf"), "-"], capture_output=True, text=True, check=True).stdout
                (OUT / f"DT-{n:02d}-{part}.txt").write_text(t.strip("\n\f") + "\n")
    print(len(DOCS), "documents,", sum(len(d["pages"]) for d in DOCS), "sheets")


main()
