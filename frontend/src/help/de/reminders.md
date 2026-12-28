# Erinnerungen

Unter [Einstellungen › Erinnerungen](/settings/reminders) legst du fest, wo dich Erinnerungen erreichen: E-Mail, Push aufs Telefon, Telegram, WhatsApp, ntfy, Webhook. Dazu ein **Kalender-Abo** für das Telefon mit allen offenen Fälligkeiten.

- Bei Telegram, WhatsApp, ntfy und Webhook gehen Nachrichten über fremde Server; ab Werk deshalb **kurz** (ohne Titel, Betrag, Namen).
- Wer eine Erinnerung bekommt, steht in ihrem Feld **An** (siehe unten); jede Person bekommt sie über ihre eigenen Kanäle, in der Sprache, in der sie Docs nutzt (unter Einstellungen › Allgemein gewählt; bis dahin die Sprache der Installation, `DOCS_LANGUAGE`).
- Eine fehlgeschlagene geplante Sicherung erreicht auf diesem Weg auch die Administratoren.
- Die Kalender-Adresse ist der Schlüssel zu diesen Terminen: für dich behalten. Sie gilt ein Jahr (die Seite zeigt, bis wann); **Neue Kalender-Adresse** erzeugt jederzeit eine neue, die alte gilt dann sofort nicht mehr.

## Telegram: deine Chat-ID

Telegram steht zur Wahl, sobald die Administration einen Bot angelegt (in Telegram mit [@BotFather](https://t.me/BotFather)) und sein Token als `DOCS_TELEGRAM_TOKEN` gesetzt hat. Die **Chat-ID** sagt dem Bot, wem er schreibt:

1. Öffne den Bot in Telegram (seinen Namen nennt dir die Administration) und schick ihm **/start**. Ein Bot darf nur Menschen schreiben, die ihm zuerst geschrieben haben.
2. Finde deine Chat-ID, eine Zahl wie `123456789`. Die Administration sieht sie nach deinem /start unter `https://api.telegram.org/bot<token>/getUpdates` (`"chat":{"id":…}`). Alternativ antwortet ein Bot wie @userinfobot damit – das ist ein fremder Dienst, er erfährt also dein Telegram-Konto.
3. Trag die Zahl unter [Einstellungen › Erinnerungen](/settings/reminders) › Telegram ein und drück **Testen**.

Für eine Gruppe: Füge den Bot der Gruppe hinzu, schreib dort etwas und nimm die ID der Gruppe (sie beginnt mit einem Minus, z. B. `-100123456789`).

## Erinnerungen an einem Dokument

An jedem Dokument setzt **Erinnern** eine Erinnerung für einen Tag: mit einer kurzen Nachricht und dem Feld **An**. Docs schickt sie an diesem Tag ab 8 Uhr. Eine Antwort auf ein Schreiben kann ihre eigene Erinnerung an die Frist mitbringen.

## An: wen eine Erinnerung erreicht

Das Feld **An** gibt es bei Erinnerungen an einem Dokument und beim Schritt „Erinnern“ in Abläufen.

- **Personen:** du und die Personen, mit denen du einen Bereich teilst (Administratoren: alle).
- **Ein Bereich:** entweder *alle mit Leserecht* oder *nur mit Schreibrecht*.
- **Eine Gruppe:** ihre Mitglieder.
- **Bereich des Dokuments** (Abläufe): die Personen des Bereichs, in dem das Dokument liegt.
- Leer: wer es angelegt hat. Mitgelieferte Abläufe gehen wie bisher an alle mit Schreibrecht im Bereich.

Docs ermittelt erst beim Senden, wer das ist: Wer bis dahin eine Gruppe oder einen Bereich verlassen hat, bekommt nichts, wer dazugekommen ist, bekommt sie. Wer doppelt genannt ist (direkt und über eine Gruppe), bekommt sie einmal. Über ein Dokument erfahren nur Personen, die es lesen dürfen; eine Person ohne Leserecht wird schon beim Speichern abgelehnt. Andere erinnern darf, wer im Bereich des Dokuments schreiben darf; sich selbst erinnern genügt Leserecht. Agenten schlagen Erinnerungen nur vor.

## Fristen und Termine aus dem Text

Neben der Fälligkeit liest Docs **Kündigungsfristen**, **Widerspruchsfristen**, **Ablaufdaten** (Ausweis, Garantie, Vertragsende) und **Termine** mit Uhrzeit aus dem Text eines Dokuments, nach Regeln („gültig bis“, „Kündigungsfrist: bis zum“, „Termin am … um 10:30 Uhr“, „innerhalb eines Monats nach Bekanntgabe“ vom Datum des Schreibens an gerechnet). Sie stehen auf der Dokumentseite und in den Details des Stapels mit ✓ gefunden oder ? prüfen.

- **Erinnerung anlegen** legt eine Erinnerung einige Tage vorher an (zwei Wochen vor einer Kündigungsfrist, einen Monat vor einem Ablauf, eine Woche vor einer Widerspruchsfrist, einen Tag vor einem Termin), an die Personen unter **An**; dann steht sie auch im Kalender-Abo. × verwirft einen Eintrag; er kommt beim erneuten Lesen nicht wieder.
- **Neu suchen** liest den Text noch einmal; **mit KI** fragt auch das Sprachmodell (seine Funde sind mit ✦ markiert und meist zu prüfen).
- Vorhandene Dokumente: **Jetzt suchen** unter [Einstellungen › Erinnerungen](/settings/reminders) sieht alle im Hintergrund durch, nach Regeln, auf Wunsch auch mit KI (eine Anfrage je Dokument).
