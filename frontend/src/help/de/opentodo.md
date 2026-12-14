# OpenTodo

Wenn Sie [OpenTodo](https://open-todo.app/) nutzen (eine selbst betriebene Aufgabenverwaltung), wird ein Dokument dort zur Aufgabe oder Notiz, oder es wird mit einer vorhandenen verknüpft. Die Aufgabe gehört OpenTodo, das Dokument Docs: Docs behält nur einen Verweis und zeigt Titel, Fälligkeit und Stand.

## Verbinden

- Unter [Einstellungen › OpenTodo](/settings/opentodo) die Adresse Ihres OpenTodo und Ihr eigenes **API-Token** eintragen (in OpenTodo: Einstellungen → Integrationen → API-Tokens, Zugriff *voll*). Docs prüft es vor dem Speichern; das Token wird verschlüsselt gespeichert und nur an diese Adresse gesendet.
- **Verbindung prüfen** zeigt Konto und Serverversion und lädt Ihre Projekte; wählen Sie eines für neue Aufgaben, oder den Eingang.
- *Erledigt in OpenTodo: Schlagwort „zu erledigen“ wird „erledigt“* tauscht das Status-Schlagwort eines Dokuments, sobald seine letzte offene Aufgabe erledigt ist.
- Ihre Verbindung und Ihre Verknüpfungen gehören nur Ihnen: Niemand sonst sieht oder nutzt sie. **Trennen** löscht das Token; die Verknüpfungen bleiben für eine spätere Verbindung.

## Aufgaben und Notizen aus einem Dokument

- Am Dokument bietet der Kasten **Aufgaben in OpenTodo** **Aufgabe anlegen**, **Notiz anlegen** und **Verknüpfen…**. Eine Aufgabe ist vorausgefüllt: Aus einer Rechnung mit Betrag und Fälligkeit wird „Bezahlen: Partner Betrag“, fällig zu ihrer Fälligkeit; der Text nennt Partner, Betrag, Datum und ASN und enthält einen Link zurück zum Dokument.
- Auf dem Stapel steht **Aufgabe** bei den Angaben (am Telefon im Blatt *Angaben*).
- In der Dokumentliste Dokumente ankreuzen und in der Leiste **Aufgabe** wählen: eine Aufgabe je Dokument, oder eine für alle (höchstens 50).
- **Erinnern** an einem Dokument kann stattdessen eine Aufgabe anlegen, fällig am gewählten Tag.
- In Abläufen legt der Schritt **Aufgabe in OpenTodo anlegen** eine an, mit der Verbindung der handelnden Person, sonst der des Ablauf-Erstellers; er wird übersprungen, wenn keiner verbunden ist oder schon eine offene Aufgabe verknüpft ist.

## Eine vorhandene Aufgabe verknüpfen

**Verknüpfen…** sucht Ihre Aufgaben und Notizen nach Wörtern, oder nimmt einen in OpenTodo kopierten Link (oder die Id). **×** entfernt nur die Verknüpfung in Docs (mit Rückgängig); die Aufgabe bleibt in OpenTodo.

## Erledigt, gelöscht, verschlüsselt

- Erledigt oder gelöscht kommt per **Webhook** zurück. Docs richtet ihn in OpenTodo ein, wenn es kann; ins Heimnetz sendet OpenTodo nur, wenn sein Besitzer es erlaubt (*Ziele im privaten Netz erlauben*). Sonst zeigen die Einstellungen die Adresse zum Eintragen in OpenTodo und nehmen sein Geheimnis an. Ohne Webhook wird der Stand geholt, wenn ein Dokument geöffnet wird.
- Bei einem **Ende-zu-Ende-verschlüsselten** OpenTodo-Konto gehen Anlegen und der Stand, aber Docs kann Titel nicht lesen und nicht suchen: Fügen Sie stattdessen den Link der Aufgabe ein.
- Agenten (MCP) arbeiten mit Ihren Rechten: Sie dürfen anlegen und verknüpfen, verbinden oder trennen können nur Sie.

## Für Administratoren: OpenTodo neben Docs

Mit dem Compose-Profil `opentodo` läuft das offizielle OpenTodo-Image als eigener Container neben Docs (README › OpenTodo › In the Compose file). Setzen Sie `DOCS_OPENTODO_URL=http://opentodo:8080` und `DOCS_OPENTODO_PUBLIC_URL` (die Adresse, die Menschen öffnen, über Caddy mit `DOCS_TODO_SITE=on` oder ein eigener Port im Heimnetz): Die Adresse unter Einstellungen › OpenTodo ist dann fest, jede Person trägt nur ihren Token ein, und der Webhook zurück zu Docs wird von selbst eingerichtet. Das erste Konto braucht den Einrichtungscode aus `docker compose logs opentodo`. Sicherungen nehmen die Daten von OpenTodo mit; zurückgespielt werden sie mit `opentodo restore`, während OpenTodo gestoppt ist (`opentodo/README.txt` in der Sicherung).
