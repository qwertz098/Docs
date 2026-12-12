# Rappels

Sous [Paramètres › Rappels](/settings/reminders), vous choisissez où les rappels vous parviennent : e-mail, notification sur le téléphone, Telegram, WhatsApp, ntfy, webhook. Il y a aussi un **abonnement de calendrier** pour le téléphone, avec toutes les échéances ouvertes et les délais des contrats.

- Telegram, WhatsApp, ntfy et les webhooks passent par les serveurs d’autres sociétés ; c’est pourquoi les messages y sont **courts** par défaut (sans titre, montant ni noms).
- Qui reçoit un rappel est indiqué dans son champ **À** (voir ci-dessous) ; chaque personne le reçoit par ses propres canaux, dans la langue où elle utilise Docs (choisie dans Paramètres › Général ; sinon la langue de l'installation, `DOCS_LANGUAGE`).
- Une sauvegarde planifiée qui échoue est aussi signalée aux administrateurs par ce biais.
- L’adresse du calendrier est la clé de ces dates : gardez-la pour vous. Elle vaut un an (la page indique jusqu’à quand) ; **Nouvelle adresse du calendrier** en crée une nouvelle à tout moment, et l’ancienne cesse aussitôt de fonctionner.

## Rappels sur un document

Sur chaque document, **Rappeler** programme un rappel pour un jour : avec un court message et le champ **À**. Docs l'envoie ce jour-là à partir de 8 heures. Une réponse à un courrier peut apporter son propre rappel pour le délai.

## À : qui reçoit un rappel

Le champ **À** existe pour les rappels sur un document, pour l'étape « Rappeler » des automatisations et pour les échéances des contrats.

- **Personnes :** vous et les personnes avec qui vous partagez un espace (administrateurs : tout le monde).
- **Un espace :** soit *tous ceux qui peuvent lire*, soit *seulement ceux qui peuvent écrire*.
- **Un groupe :** ses membres.
- **L'espace du document** (automatisations) : les personnes de l'espace où se trouve le document.
- Vide : la personne qui l'a créé. Les automatisations fournies avec Docs et les échéances de contrat sans destinataire vont, comme avant, à tous ceux qui peuvent écrire dans l'espace.

Docs détermine les destinataires au moment de l'envoi : qui a quitté un groupe ou un espace entre-temps ne reçoit rien, qui l'a rejoint le reçoit. Une personne nommée deux fois (directement et par un groupe) le reçoit une seule fois. Seules les personnes qui peuvent lire le document en sont informées ; une personne sans droit de lecture est refusée dès l'enregistrement. Pour rappeler d'autres personnes, il faut le droit d'écriture dans l'espace du document ; pour se rappeler soi-même, le droit de lecture suffit. Les agents ne font que proposer des rappels.
