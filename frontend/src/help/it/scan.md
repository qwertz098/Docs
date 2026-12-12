# Scansionare con telefono e PC

In [Scansiona](/scan) fotografi la carta; Docs trova gli angoli, raddrizza e ritaglia. Puoi regolare la cornice con la lente e scegliere un filtro (colore, grigio, bianco e nero). Più pagine diventano un unico PDF.

- **Scatta foto** apre la fotocamera del telefono (nelle viste incorporate a volte la galleria).
- **Fotocamera dal vivo** mostra l'immagine della fotocamera direttamente nella pagina e resta aperta per più pagine.
- **Sul PC:** trascina le foto nel riquadro o usa la webcam.
- Senza connessione le scansioni aspettano sul dispositivo e vengono caricate dopo. Se Docs ne rifiuta una (troppo grande, link non più valido …), resta con il motivo in **Scansioni in attesa** su questa pagina: riprova, salva come PDF o elimina.
- Le foto originali sono conservate accanto al PDF; i loro metadati (EXIF) solo se lo scegli.

## Scanner centrale: posta comune

Un amministratore segna una cartella sorgente come **posta comune** in [Impostazioni › Fonti](/settings/sources) (per esempio la cartella in cui scrive lo scanner dell'ufficio). Docs legge il **destinatario** nel blocco dell'indirizzo di ogni lettera e lo confronta con le persone e le entità che conosce e con le grafie già imparate.

- **Sicuro** (un nome corrisponde chiaramente, nessun altro): il documento va direttamente nello spazio di quella persona o entità; nessun altro lo vede.
- **Incerto:** aspetta nella **[posta comune](/shared-inbox)**. Un clic su *A …* lo assegna (con annulla); Docs impara come è scritto quel destinatario nel blocco dell'indirizzo (per esempio «Familie S.») – mai le righe del mittente – e dopo due assegnazioni uguali invia lì queste lettere da solo.
- **Destinatario sbagliato:** sul documento, *Destinatario sbagliato* lo rimanda nella posta comune; in seguito lettere simili aspettano sempre lì.
- Chi vede la posta comune si imposta: **solo amministratori** (predefinito) o **tutti i membri**. Nessun altro vede mai i suoi documenti.

## Cartella di consegna personale

Con **Cartelle di consegna personali** attivo (amministratori, [Impostazioni › Fonti](/settings/sources)) Docs crea `/consume/personal/<login>/` per ogni persona attiva. Ciò che vi arriva – per esempio da un profilo dello scanner «Scansione per Anna» – va nello spazio personale di quella persona; le sottocartelle diventano etichette (`Steuer/2026/beleg.pdf` riceve *Steuer* e *2026*). La tua cartella è indicata in [Impostazioni › Generale](/settings). I collegamenti nella cartella vengono rifiutati, il percorso non si può scegliere e la cartella di una persona disattivata viene ignorata.

## Come Docs legge il destinatario

- Conta solo il **blocco dell'indirizzo del destinatario**: le righe subito sopra la sua riga del codice postale (la finestra dell'indirizzo). L'intestazione del mittente, la sua riga di ritorno e il testo della lettera non decidono mai.
- Un nome nel testo («il tuo medico Bob Meier sarà informato») rende quella persona al massimo una candidata.
- Un modo di scrivere appreso decide da solo solo dopo **due assegnazioni uguali**; prima è il primo suggerimento. *Destinatario sbagliato* lo disimpara.
- Tutto ciò che è stato appreso è elencato in [Impostazioni › Appreso](/settings/learned) e lì si può eliminare.
- Se **tutti i membri** vedono la posta comune, ognuno può assegnare lì ogni documento a chiunque, anche a sé stesso – sceglilo solo dove va bene.
- `DOCS_CONSUME_DISPLAY` (per esempio `\\nas\scan`) mostra le cartelle personali di deposito come le si conosce in rete.
