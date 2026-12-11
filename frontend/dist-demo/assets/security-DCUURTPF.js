var e=`# Sicherheit und Erreichbarkeit

- **Sandbox (optional):** prüft und liest jede Datei von außen in einem eigenen Container ohne Internet, ohne Datenbank und Speicher. Antwortet sie nicht, kommt die Datei in die Quarantäne.
- **Nur Annahme-Port öffentlich (optional):** nach außen ist nur der Einwurf erreichbar; die App selbst bleibt im Heimnetz.
- **Volle App unterwegs:** über VPN (Fritzbox, WireGuard, Tailscale) – dann ist nichts weiter öffentlich.
- Originale werden nie verändert; jede Änderung steht im Protokoll (mit Prüfsummenkette).
`;export{e as default};