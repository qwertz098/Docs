# Erinnerungen

Unter [Einstellungen › Erinnerungen](/settings/reminders) legst du fest, wo dich Erinnerungen erreichen: E-Mail, Push aufs Telefon, Telegram, WhatsApp, ntfy, Webhook. Dazu ein **Kalender-Abo** für das Telefon mit allen offenen Fälligkeiten und Vertragsfristen.

- Bei Telegram, WhatsApp, ntfy und Webhook gehen Nachrichten über fremde Server; ab Werk deshalb **kurz** (ohne Titel, Betrag, Namen).
- Wer eine Erinnerung bekommt, steht in ihrem Feld **An** (siehe unten); jede Person bekommt sie über ihre eigenen Kanäle, in der Sprache, in der sie Docs nutzt (unter Einstellungen › Allgemein gewählt; bis dahin die Sprache der Installation, `DOCS_LANGUAGE`).
- Eine fehlgeschlagene geplante Sicherung erreicht auf diesem Weg auch die Administratoren.
- Die Kalender-Adresse ist der Schlüssel zu diesen Terminen: für dich behalten. Sie gilt ein Jahr (die Seite zeigt, bis wann); **Neue Kalender-Adresse** erzeugt jederzeit eine neue, die alte gilt dann sofort nicht mehr.

## Erinnerungen an einem Dokument

An jedem Dokument setzt **Erinnern** eine Erinnerung für einen Tag: mit einer kurzen Nachricht und dem Feld **An**. Docs schickt sie an diesem Tag ab 8 Uhr. Eine Antwort auf ein Schreiben kann ihre eigene Erinnerung an die Frist mitbringen.

## An: wen eine Erinnerung erreicht

Das Feld **An** gibt es bei Erinnerungen an einem Dokument, beim Schritt „Erinnern“ in Abläufen und bei Vertragsfristen.

- **Personen:** du und die Personen, mit denen du einen Bereich teilst (Administratoren: alle).
- **Ein Bereich:** entweder *alle mit Leserecht* oder *nur mit Schreibrecht*.
- **Eine Gruppe:** ihre Mitglieder.
- **Bereich des Dokuments** (Abläufe): die Personen des Bereichs, in dem das Dokument liegt.
- Leer: wer es angelegt hat. Mitgelieferte Abläufe und Vertragsfristen ohne An gehen wie bisher an alle mit Schreibrecht im Bereich.

Docs ermittelt erst beim Senden, wer das ist: Wer bis dahin eine Gruppe oder einen Bereich verlassen hat, bekommt nichts, wer dazugekommen ist, bekommt sie. Wer doppelt genannt ist (direkt und über eine Gruppe), bekommt sie einmal. Über ein Dokument erfahren nur Personen, die es lesen dürfen; eine Person ohne Leserecht wird schon beim Speichern abgelehnt. Andere erinnern darf, wer im Bereich des Dokuments schreiben darf; sich selbst erinnern genügt Leserecht. Agenten schlagen Erinnerungen nur vor.
