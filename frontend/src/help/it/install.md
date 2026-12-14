# App sul telefono

Docs è un'app web (PWA): aprila nel browser e scegli **Aggiungi a schermata Home**. L'installazione richiede **https** – a casa l'indirizzo di Caddy, con il suo certificato radice sul telefono, vedi [Raggiungibile da fuori](/help/reach).

- **A casa:** apri l'indirizzo nella rete di casa e installa; le scansioni fatte fuori aspettano sul telefono.
- **Fuori casa** con una VPN, o tramite Authelia quando l'app è su internet: l'app completa ovunque.
- **App di invio:** il tuo link di invio come app a sé – solo scansionare e inviare.
- Sul telefono: in basso Pila, Documenti, Scansiona, Attività e **Altro** (oggetti, impostazioni, aiuto, **Carica file** e le scansioni in attesa, se ce ne sono).
- **Scansioni in attesa:** quelle che non hanno ancora raggiunto Docs sono elencate con il motivo in [Scansiona](/scan); il loro numero compare su Scansiona nella barra. Per ciascuna: riprova, salva come PDF o elimina.

## Sul server

Il container di Docs gira come utente 10001. Le cartelle della macchina in cui scrive – la cartella dello scanner (`./consume`) e quella dei backup (`./backups`) – devono appartenere a questo utente, altrimenti i backup e "sposta dopo la presa in carico" falliscono. Una volta, nella cartella di Docs:

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Monta una condivisione NAS con `uid=10001`. Le cartelle di importazione devono solo essere leggibili.

**Pagine web e file Office come PDF (facoltativo):** aggiungi il profilo `render` a `COMPOSE_PROFILES` e imposta `DOCS_RENDER_URL=http://gotenberg:3000` in `.env`. Gotenberg gira allora in un proprio container senza internet; *Stato* nella barra laterale mostra se è raggiungibile.

## App desktop

Per Windows, Linux e macOS c’è anche un’[app desktop](/help/desktop) con cartella sorvegliata, *Invia a › Docs*, scanner e icona nell’area di notifica. Al primo avvio scegli:

- **Collegarsi a un server Docs** – Docs gira su un server o un NAS (questa pagina); l’app è un client. Per più persone e accesso da ovunque.
- **Solo questo computer** – l’app avvia il proprio Docs, senza server, Docker né accesso. Per provarlo o per una persona su un PC. Riconoscimento del testo con Tesseract; IA solo tramite un fornitore a tua scelta o il tuo agente in abbonamento – nessun modello di IA sul PC. Più avanti puoi [passare a un server](/help/desktop#passare-a-un-server) con un set di backup.
