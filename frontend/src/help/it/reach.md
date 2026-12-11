# Raggiungibile da fuori

![Vie d'accesso: porte e indirizzi, reverse proxy, Docs, servizi, servizi cloud](/help/architecture.png)

Regola: **apri il meno possibile.** Docs stesso resta nella rete di casa; va fuori solo ciò che ti serve.

| Configurazione | Aperto verso internet | Docs fuori casa |
|---|---|---|
| `single.env` | niente | – (solo questa macchina) |
| `team-ocr.env` | niente | tramite la tua VPN |
| `team-full.env` | 443 invio, 25 posta | tramite la tua VPN; scansione e posta anche senza |
| + `DOCS_REQUIRE_2FA=1` | 443 l'intera app | ovunque, con passkey o codice |

## Fuori casa con una VPN (consigliato)

La VPN la configuri tu; a Docs non serve nulla:

- **Fritzbox / router con WireGuard:** nella Fritzbox "VPN (WireGuard)", collega il telefono tramite codice QR. Il telefono può accendere la VPN da solo ogni volta che non è nel Wi-Fi di casa.
- **Tailscale o Headscale:** nessuna porta aperta; l'app sul telefono e sulla macchina Docker, fatto.

L'app si installa solo tramite **https** (serve anche alla fotocamera dal vivo). A casa funziona con Caddy (`tls internal`, profilo `caddy`) o con il certificato di Tailscale.

Se Docs non è raggiungibile (VPN spenta, nessuna rete), l'app si apre comunque, chiede della VPN e scansiona tramite la porta di invio.

## Solo la porta di invio pubblica

La porta di invio accetta scansioni e file e non mostra nulla – è l'unica cosa che deve essere aperta senza VPN:

1. Nel `.env`: profili `intake,caddy` (o `intake,npm`), `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INTAKE_BIND=127.0.0.1`, `DOCS_TRUSTED_PROXIES=172.16.0.0/12`, `DOCS_INBOX_TOKEN=` (lungo, casuale), `DOCS_INTAKE_URL=https://in.your-domain.com`.
2. Nel DNS: `in.your-domain.com` → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina Docker.
3. Caddy ottiene il certificato da solo. Il tuo link personale è in [Impostazioni › Fonti](/settings/sources).

## Caddy

Profilo `caddy`, regole in `caddy/Caddyfile`: la porta di invio pubblica, l'app (`DOCS_LAN_HOST`) solo per indirizzi della rete di casa. Non c'è niente da impostare oltre ai due indirizzi nel `.env`.

## Nginx Proxy Manager

Profilo `npm`, gestito nel browser su `http://<machine>:81` (primo accesso `admin@example.com` / `changeme`, cambialo subito):

1. *Hosts › Proxy Hosts › Add*: dominio `in.your-domain.com`, inoltro `http`, host `intake`, porta `8091`.
2. *SSL*: "Request a new SSL Certificate", "Force SSL", "HTTP/2".
3. *Advanced*: `client_max_body_size 100m;`
4. Per l'app nella rete di casa un secondo proxy host → `docs`, porta `8080`, con una *Access List* che consente solo la rete di casa.

## L'intera app pubblica

Solo con un secondo fattore: `DOCS_AUTH=local` e `DOCS_REQUIRE_2FA=1`. Allora ogni accesso richiede la password **e** una passkey o un codice (vedi [Persone](/help/people)). Nel proxy pubblica l'app come la porta di invio (senza il limite alla rete di casa). I tunnel attraverso altri servizi (ad es. Cloudflare) non sono previsti: aprono la cifratura.

## Condividere dal telefono

- **Android:** l'app installata compare nel menu di condivisione; i file condivisi finiscono nella pila.
- **iPhone:** Apple non ammette le app web nel menu di condivisione. Aiuta un comando rapido: nell'app *Comandi Rapidi* creane uno, attiva "Mostra nel foglio di condivisione" (file, immagini, PDF), azione *Ottieni contenuti dell'URL*: URL = il tuo link di invio + `/capture`, metodo *POST*, corpo della richiesta *Modulo*, campo `pdf` di tipo *File* = *Input comando rapido*. Allora "Docs" compare nel menu di condivisione – anche senza VPN.
