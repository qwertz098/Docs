# App aufs Telefon

Docs ist eine Web-App (PWA): im Browser öffnen und **Zum Startbildschirm** wählen. Installieren geht nur über **https** – zuhause Caddys Adresse mit dessen Stammzertifikat auf dem Telefon, siehe [Von außen erreichbar](/help/reach).

- **Zuhause:** die Adresse im Heimnetz öffnen und installieren; Scans unterwegs warten auf dem Telefon.
- **Unterwegs** mit VPN, oder über Authelia, wenn die App im Internet steht: volle App überall.
- **Einwurf-App:** dein Einwurf-Link als eigene App – nur scannen und senden.
- Am Telefon: unten Stapel, Dokumente, Scannen, Aufgaben und **Mehr** (Objekte, Einstellungen, Hilfe, **Dateien hochladen** und die wartenden Scans, wenn es welche gibt).
- **Wartende Scans:** Scans, die Docs noch nicht erreicht haben, stehen mit Grund unter [Scannen](/scan); ihre Zahl steht in der Leiste an Scannen. Jeden einzeln erneut senden, als PDF sichern oder löschen.

## Auf dem Server

Der Docs-Container läuft als Benutzer 10001. Ordner des Rechners, in die er schreibt – der Scanner-Ordner (`./consume`) und der Sicherungsordner (`./backups`) – müssen diesem Benutzer gehören, sonst scheitern Sicherungen und „nach Übernahme verschieben“. Einmal, im Docs-Ordner:

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Eine NAS-Freigabe mit `uid=10001` einhängen. Import-Ordner müssen nur lesbar sein.

**Webseiten und Office-Dateien als PDF (optional):** das Profil `render` zu `COMPOSE_PROFILES` hinzufügen und `DOCS_RENDER_URL=http://gotenberg:3000` in `.env` setzen. Gotenberg läuft dann in einem eigenen Container ohne Internet; *Status* in der Seitenleiste zeigt, ob es erreichbar ist.

## Desktop-App

Für Windows, Linux und macOS gibt es außerdem eine [Desktop-App](/help/desktop) mit beobachtetem Ordner, *Senden an › Docs*, Scanner und Symbol im Infobereich. Beim ersten Start wählst du:

- **Mit einem Docs-Server verbinden** – Docs läuft auf einem Server oder NAS (diese Seite); die App ist ein Client. Für mehrere Personen und Zugriff von überall.
- **Nur dieser Rechner** – die App startet ihr eigenes Docs, ohne Server, Docker oder Anmeldung. Zum Ausprobieren oder für eine Person an einem PC. Texterkennung mit Tesseract; KI nur über einen Anbieter deiner Wahl oder deinen Abo-Agenten – keine KI-Modelle auf dem PC. Später kannst du mit einem Sicherungssatz [auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).
