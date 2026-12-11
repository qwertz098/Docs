var e=`# Sicurezza e raggiungibilità

- **Sandbox (facoltativa):** controlla e legge ogni file che arriva da fuori in un proprio container senza internet, database né archivio. Se non risponde, il file va in quarantena.
- **Solo la porta di invio pubblica (facoltativo):** da fuori è raggiungibile solo l'invio; l'app vera e propria resta nella rete di casa.
- **App completa fuori casa:** tramite una VPN (Fritzbox, WireGuard, Tailscale) – così nient'altro è pubblico.
- Gli originali non vengono mai modificati; ogni modifica è nel registro (con una catena di checksum).
`;export{e as default};