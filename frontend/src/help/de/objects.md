# Objekte

Ein **Objekt** ist etwas, dessen Papiere und Kosten zusammengehören: ein Haus, eine Wohnung, ein Auto. Unter [Objekte](/objects) bündelt jedes Objekt seine Dokumente über ein **eigenes Schlagwort** und führt grob seine Kosten – bewusst einfach: keine Vermietung, keine Bewohner, keine Buchhaltung.

## Ein Objekt anlegen

**Neues Objekt:** die Art wählen (**Immobilie** oder **Fahrzeug**; ein Administrator kann weitere anlegen), einen Namen, den Bereich, zu dem es gehört, die Adresse (Immobilie) oder das Kennzeichen (Fahrzeug) und bei einer Immobilie die Wohnfläche in m². Docs legt das Schlagwort mit an (oder nimmt ein vorhandenes Schlagwort dieses Namens). Wer den Bereich lesen oder schreiben darf, darf das Objekt lesen oder ändern – Gruppen eingeschlossen.

Jedes Dokument dieses Bereichs mit dem Schlagwort gehört zum Objekt: auf dem Stapel verschlagworten, per [Ablageregel](/help/filing), per [Workflow](/help/workflows) oder mit `#schlagwort` in einer weitergeleiteten Mail.

## Kosten

Aus jedem verschlagworteten Dokument liest Docs:

- den **Betrag**,
- den **Zeitraum** – einen Abrechnungszeitraum im Schreiben („Abrechnungszeitraum 01.07.2025 – 30.06.2026“, „für das Jahr 2026“), sonst das Dokumentdatum,
- die **Kostenart** – Immobilie: Strom, Gas, Wasser/Abwasser, Heizung, Müll, Straßenreinigung, Grundsteuer, Versicherung, Reparatur/Wartung; Fahrzeug: Kraftstoff/Laden, Versicherung, Kfz-Steuer, Werkstatt/Wartung, TÜV/HU, Reifen, Parken/Maut, Finanzierung/Leasing,
- bei einem Fahrzeug den **Kilometerstand** (Werkstattrechnungen nennen ihn meist).

Das sind **Vorschläge**: unter *Kostenpositionen zu bestätigen* prüfen, Falsches korrigieren und **Bestätigen** – oder ein Dokument als **Keine Kosten** markieren (ein Vertrag, ein Brief). Nur bestätigte Kosten zählen. Nimmst du einem Dokument den Tag ab (oder verschiebst es in einen anderen Bereich), wird seine bestätigte Kostenposition beiseitegelegt – nicht gezählt, nicht gezeigt –, und mit dem Tag kommt sie unverändert zurück; eine noch nicht bestätigte wird dann einfach neu gelesen. Eine Gutschrift wird als negative Kosten vorgeschlagen (Geld zurück), eine Mahnung ohne Betrag, weil sie eine Rechnung wiederholt – trag eine Mahngebühr ein, wenn sie zählen soll.

## Kosten je Jahr

Die Seite des Objekts zeigt die Kosten **je Jahr und Kostenart** als Tabelle und Diagramm, die Veränderung zum Vorjahr und – wo die Bezugsgröße bekannt ist – die Kosten **je m²** (Wohnfläche) oder **je 100 km** (im Jahr gefahrene Kilometer aus den Kilometerständen). Kosten, deren Zeitraum über zwei Jahre reicht, werden nach Tagen auf beide verteilt. **CSV (Tabelle)** und **CSV (alle Kosten)** laden die Zahlen für eine Tabellenkalkulation herunter, in deiner Sprache. Beträge in verschiedenen Währungen werden nie zusammengezählt: Summen, je m² und je 100 km stehen in der Währung, in der die meisten Kosten sind; Kosten in einer anderen Währung bekommen eine eigene Summe (auch in der Objektliste und im CSV).

## Kostenarten lernen

Docs erkennt eine Kostenart an ihren Stichwörtern und lernt aus dem, was du bestätigst, dazu – je Bereich, wie bei Schlagworten: Nach ein paar bestätigten Wasserrechnungen desselben Versorgers wird die nächste als Wasser vorgeschlagen, auch wenn das Wort darin nicht vorkommt. Das Gelernte steht unter [Einstellungen › Gelerntes](/settings/learned) (*Kostenarten der Objekte*), wo du es löschen kannst. Was in einem Bereich gelernt wurde, zeigt sich in keinem anderen.

## Für andere Programme

Objekte, ihre Dokumente und die gelesenen Kosten sind über die Schnittstelle (REST) und MCP mit denselben Rechten erreichbar. Eine Vermieter-App oder das ERP kann mehr (Mieter, Mieten, Nebenkostenabrechnung) und Docs als Ablage für die Papiere nutzen.
