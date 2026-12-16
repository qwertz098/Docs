# Raggiungibile da fuori

![Vie di accesso: porte e indirizzi, reverse proxy, servizio di accesso, Docs, servizi, servizi cloud](/help/architecture.png)

Principio: **aprire il meno possibile.** Ogni porta viene pubblicata solo sull'indirizzo indicato per lei nel `.env`. Docker scavalca il firewall della macchina (le regole di ufw non valgono), quindi questo indirizzo è il vero limite – per l'app mai `0.0.0.0`.

| Configurazione | Aperto verso internet | Fuori casa |
|---|---|---|
| `single.env` | niente | – |
| `team-lan.env` | niente | VPN |
| `team-full.env` | 443 invio, 25 mail | VPN; invio, mail |
| `exposed-caddy.env` | 443 app con Authelia | ovunque |
| `exposed-npm.env` | 443 app con Authelia | ovunque |

## Come si collegano le parti

L’immagine qui sopra, dall’esterno verso l’interno:

- **Porte:** ognuna ha il suo indirizzo in `.env`: 443 (e 80) per i siti pubblici del proxy, 8443 per il sito della rete di casa sull’indirizzo LAN, 25 per il ricevitore di posta. La porta propria dell’app (8090) e la porta di invio (8091) restano su `127.0.0.1`.
- **Reverse proxy:** Caddy o Nginx Proxy Manager riceve l’https e lo passa a Docs – per l’app pubblica solo dopo il sì di Authelia, insieme al segreto condiviso `DOCS_PROXY_SECRET`.
- **Docs** serve l’app, l’API, MCP per gli strumenti di IA e i caricamenti dell’app desktop. La porta di invio e il ricevitore di posta non hanno rete verso Docs: consegnano i file tramite un socket Unix che accetta solo invii. Il container dell’agente raggiunge Docs allo stesso modo, tramite un proprio socket e con una chiave di breve durata.
- **All’interno:** la sandbox, l’antivirus e il lettore IA stanno in una rete senza internet; solo Docs raggiunge il database. I servizi fuori dalla tua rete (fornitori di IA, Microsoft 365, WebDAV, caselle di posta) vengono usati solo dove li configuri.
- Ogni impostazione è una riga in `.env`; l’elenco completo è in `.env.example` e nel README.

## Nella rete di casa (Caddy)

Docs fa accedere solo via **https**; via http semplice verso il server risponde "https richiesto". Caddy (profilo `caddy`) dà alla rete di casa un indirizzo proprio:

1. Nel `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` e `DOCS_LAN_BIND=` l'indirizzo di questa macchina nella rete di casa (`hostname -I`, ad esempio `192.168.178.20`).
2. Nel DNS del router (o nel file hosts di ogni dispositivo): `docs.home.arpa` → questo indirizzo.
3. Apri `https://docs.home.arpa:8443`. Il certificato viene dall'autorità di certificazione propria di Caddy; installa una volta il suo certificato radice su ogni dispositivo. Prendilo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Impostazioni › Sicurezza › Installa certificato › Certificato CA*; iPhone: apri il file, installa il profilo, poi attivalo in *Generali › Info › Impostazioni certificati attendibili*; Windows e macOS: importalo come autorità radice attendibile.

Questo sito ha una porta propria (8443), pubblicata solo sull'indirizzo della rete locale. Non si fida dell'indirizzo del client: dietro Docker rootless, Docker Desktop, Podman o IPv6 ogni connessione può sembrare provenire dalla rete di casa.

Solo in una rete di cui ti fidi completamente: `DOCS_INSECURE_COOKIE=1` permette l'accesso via semplice `http://<macchina>:8090` – password e sessione sono allora leggibili lungo il percorso.

## Fuori casa con una VPN

La VPN la configuri tu; a Docs non serve nulla:

- **Fritzbox / router con WireGuard:** nella Fritzbox "VPN (WireGuard)", collega il telefono con il codice QR. Il telefono può attivare la VPN da solo quando non è sul Wi-Fi di casa.
- **Tailscale o Headscale:** sul telefono e sulla macchina Docker. Il sito della rete di casa ascolta solo sull'indirizzo locale: fai annunciare alla macchina la rete di casa come subnet route, oppure metti in `DOCS_LAN_BIND` il suo indirizzo Tailscale.

Se Docs non è raggiungibile (VPN spenta, nessuna rete), l'app si apre comunque e chiede della VPN. Le scansioni attendono sul dispositivo; se la porta di invio è pubblica (`DOCS_INTAKE_URL`), l'app le tenta anche tramite il tuo link di invio personale, e l'avviso dice che arrivano lì solo dopo che una ci è arrivata.

## Solo la porta di invio pubblica

La porta di invio accetta scansioni e file con un codice personale e non mostra nulla:

1. Nel `.env`: profili `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (lungo, casuale), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.
2. Nel DNS: `in.your-domain.com` → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina Docker.
3. Caddy ottiene il certificato da solo. Il tuo link personale è in [Impostazioni › Fonti](/settings/sources).

La porta di invio stessa resta su `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy la raggiunge. Non sta mai dietro il servizio di accesso – il codice personale è la chiave.

## L'intera app su internet (Authelia)

Solo con un servizio di accesso davanti: **Authelia** (profilo `authelia`) chiede la password **e** un secondo fattore (app di autenticazione o passkey) prima che si possa raggiungere qualsiasi cosa di Docs. A casa resta la scheda di accesso di Docs – stesso account, stessa password.

1. Parti da `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, gli host `DOCS_APP_HOST` (l'app) e `DOCS_AUTH_HOST` (la pagina di Authelia) sotto un unico dominio `DOCS_AUTH_DOMAIN`, più `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.
2. DNS di entrambi gli host → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina. Poi `docker compose up -d`; le chiavi di Authelia si creano da sole.
3. Apri l'indirizzo dell'app, accedi sulla pagina di Authelia come amministratore e configura il secondo fattore. Authelia invia un codice di conferma: per mail se `DOCS_AUTH_SMTP_*` è impostato, altrimenti in un file – il primissimo lo leggi sul server con `docker compose exec docs cat /authelia/notify/notification.txt`.

Senza servizio di accesso (`DOCS_FORWARD_AUTH=off`) il sito pubblico rifiuta ogni richiesta. I tunnel tramite servizi di terzi (ad es. Cloudflare) non sono previsti: rompono la cifratura.

**Due cose proteggono l’accesso:**

- `DOCS_PROXY_SECRET` (crealo con `openssl rand -hex 32`): solo il passaggio di accesso di Caddy o NPM lo invia a Docs, e Docs accetta una persona dal proxy solo insieme a esso. Un host proxy senza lo snippet di Authelia mostra quindi la scheda di accesso invece di consegnare l’account di qualcuno. Senza il segreto Docs non si avvia in questa configurazione.
- Un dominio proprio per Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con il portale su `auth.docs.example.com`. Ogni sito sotto il dominio del cookie riceve il cookie di accesso di Authelia, quindi non `example.com` se lì gira anche altro.

**Quanto dura un accesso:** `DOCS_AUTH_INACTIVITY` (predefinito 1h senza richieste), `DOCS_AUTH_EXPIRATION` (al massimo 12h), `DOCS_AUTH_REMEMBER_ME` (3d con «ricordami»; `-1` lo disattiva). Quando un accesso è scaduto, l’app installata va da sola alla pagina di Authelia e poi torna alla pagina in cui era.

**Link con una propria chiave:** l’abbonamento al calendario (`/calendar/…`) e i pulsanti nei promemoria (`/act/…`) passano Authelia, così il calendario del telefono può scaricare le scadenze anche da fuori. Docs firma questi link e scadono; chi ne ha uno può usarlo: rinnova il link del calendario in [Impostazioni › Promemoria](/settings/reminders) se è finito in mani sbagliate. Qualche settimana prima che il link del calendario scada, Docs te lo ricorda.

## Persone con Authelia

Nessuno modifica file: Docs gestisce le persone e scrive da sé l'elenco utenti di Authelia.

- **Primo amministratore:** dal `.env` al primo avvio.
- **Creare, disattivare, rendere amministratore:** [Amministrazione › Persone](/admin/people), come sempre. Disattivata significa nessun accesso, né dalla scheda di accesso né tramite Authelia; le sessioni aperte terminano.
- **Password:** una sola password per entrambe le vie. Un cambio, o un reset da parte di un amministratore (password monouso), vale per entrambe insieme.
- **Secondo fattore:** ogni persona lo configura sulla pagina di Authelia (link in [Impostazioni › Generale](/settings)). Senza mail gli amministratori trovano i codici in Amministrazione › Persone › **Messaggi di accesso** e li consegnano di persona.
- **In Docs:** spazi, entità, appartenenze, amministratori. **In Authelia:** il secondo fattore e l'accesso da fuori.
- **Indirizzo e-mail:** serve per ogni persona, perché Authelia vi invia i codici del secondo fattore.
- **Reimpostazione, disattivazione, «Esci ovunque»:** Docs chiude anche le sessioni Authelia che ha visto. Limite: Authelia non dice a Docs quando una sessione ha fatto l’accesso; Docs si basa su quando l’ha vista per la prima volta. Una sessione mai arrivata prima a Docs, e il suo uso su altri siti dello stesso dominio del cookie, durano finché Authelia non le chiude: tieni «ricordami» breve.
- **Altri servizi:** Authentik (come nella Werkbank) con `DOCS_AUTH_PROXY=external` e `DOCS_FORWARD_AUTH=authentik` – le persone sono allora gestite in Authentik e Docs riprende ciascuna alla sua prima visita. Una directory utenti con interfaccia web come LLDAP (container a sé) può stare dietro Authelia o Authentik.

## Nginx Proxy Manager

Profilo `npm` (modello `exposed-npm.env`), gestito nel browser su `http://127.0.0.1:81` sulla macchina (da altrove: `ssh -L 81:127.0.0.1:81 <macchina>`). Il suo primo accesso `admin@example.com` / `changeme` è noto pubblicamente – cambia subito e-mail e password. Poi tre proxy host, ciascuno con "Request a new SSL Certificate", "Force SSL" e "HSTS", e in *Advanced* il testo del file della cartella `npm/`:

| Host | Inoltra a | Advanced |
|---|---|---|
| app | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| invio | `intake`, 8091 | `intake-advanced.conf` |

Il configuratore della homepage elenca questi proxy host con i tuoi nomi, il testo per *Advanced* pronto da copiare.

`docs-advanced.conf` invia anche `DOCS_PROXY_SECRET` (`authelia-init` lo scrive per NPM dal `.env`). Usalo su ogni host proxy verso `docs` che passa da Authelia; un host senza di esso non può indicare nessuna persona.

NPM serve ogni host sulla sua porta pubblica 443; un host per la rete di casa sarebbe quindi raggiungibile anche da internet. A casa usa l'indirizzo di Authelia, oppure scegli Caddy, che serve la rete di casa su una porta propria.

## Condividere dal telefono

Android: l'app installata e l'app di invio installata compaiono nel menu di condivisione (Chrome, Edge, Samsung Internet; non Firefox); ciò che è condiviso attende sul telefono finché Docs o la porta di invio sono raggiungibili. iPhone: un comando rapido che ogni persona crea una volta con il proprio link di invio; serve solo la porta di invio, nessuna VPN. Passo per passo: [Scansionare con telefono e PC › Condividere dal telefono](/help/scan#condividere-dal-telefono).
