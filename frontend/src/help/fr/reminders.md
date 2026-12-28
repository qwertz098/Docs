# Rappels

Sous [Paramètres › Rappels](/settings/reminders), vous choisissez où les rappels vous parviennent : e-mail, notification sur le téléphone, Telegram, WhatsApp, ntfy, webhook. Il y a aussi un **abonnement de calendrier** pour le téléphone, avec toutes les échéances ouvertes.

- Telegram, WhatsApp, ntfy et les webhooks passent par les serveurs d’autres sociétés ; c’est pourquoi les messages y sont **courts** par défaut (sans titre, montant ni noms).
- Qui reçoit un rappel est indiqué dans son champ **À** (voir ci-dessous) ; chaque personne le reçoit par ses propres canaux, dans la langue où elle utilise Docs (choisie dans Paramètres › Général ; sinon la langue de l'installation, `DOCS_LANGUAGE`).
- Une sauvegarde planifiée qui échoue est aussi signalée aux administrateurs par ce biais.
- L’adresse du calendrier est la clé de ces dates : gardez-la pour vous. Elle vaut un an (la page indique jusqu’à quand) ; **Nouvelle adresse du calendrier** en crée une nouvelle à tout moment, et l’ancienne cesse aussitôt de fonctionner.

## Telegram : votre identifiant de chat

Telegram est proposé dès que l’administration a créé un bot (dans Telegram avec [@BotFather](https://t.me/BotFather)) et défini son jeton comme `DOCS_TELEGRAM_TOKEN`. L’**identifiant de chat** indique au bot à qui écrire :

1. Ouvrez le bot dans Telegram (l’administration vous donne son nom) et envoyez-lui **/start**. Un bot ne peut écrire qu’aux personnes qui lui ont écrit d’abord.
2. Trouvez votre identifiant de chat, un nombre comme `123456789`. L’administration le voit après votre /start dans `https://api.telegram.org/bot<token>/getUpdates` (`"chat":{"id":…}`). Sinon, un bot comme @userinfobot vous le donne – c’est un autre service, qui apprend donc votre compte Telegram.
3. Saisissez ce nombre dans [Paramètres › Rappels](/settings/reminders) › Telegram et appuyez sur **Tester**.

Pour un groupe : ajoutez le bot au groupe, écrivez-y quelque chose et utilisez l’identifiant du groupe (il commence par un moins, p. ex. `-100123456789`).

## Rappels sur un document

Sur chaque document, **Rappeler** programme un rappel pour un jour : avec un court message et le champ **À**. Docs l'envoie ce jour-là à partir de 8 heures. Une réponse à un courrier peut apporter son propre rappel pour le délai.

## À : qui reçoit un rappel

Le champ **À** existe pour les rappels sur un document et pour l'étape « Rappeler » des automatisations.

- **Personnes :** vous et les personnes avec qui vous partagez un espace (administrateurs : tout le monde).
- **Un espace :** soit *tous ceux qui peuvent lire*, soit *seulement ceux qui peuvent écrire*.
- **Un groupe :** ses membres.
- **L'espace du document** (automatisations) : les personnes de l'espace où se trouve le document.
- Vide : la personne qui l'a créé. Les automatisations fournies avec Docs vont, comme avant, à tous ceux qui peuvent écrire dans l'espace.

Docs détermine les destinataires au moment de l'envoi : qui a quitté un groupe ou un espace entre-temps ne reçoit rien, qui l'a rejoint le reçoit. Une personne nommée deux fois (directement et par un groupe) le reçoit une seule fois. Seules les personnes qui peuvent lire le document en sont informées ; une personne sans droit de lecture est refusée dès l'enregistrement. Pour rappeler d'autres personnes, il faut le droit d'écriture dans l'espace du document ; pour se rappeler soi-même, le droit de lecture suffit. Les agents ne font que proposer des rappels.

## Délais et rendez-vous tirés du texte

En plus de l’échéance, Docs lit dans le texte d’un document les **délais de résiliation**, les **délais de recours**, les **dates d’expiration** (pièce d’identité, garantie, fin de contrat) et les **rendez-vous** avec leur heure, par des règles (« valable jusqu’au », « délai de résiliation : avant le », « rendez-vous le … à 10h30 », « dans un délai d’un mois » compté depuis la date du courrier). Ils apparaissent sur la page du document et dans les détails de la pile avec ✓ trouvé ou ? à vérifier.

- **Créer un rappel** crée un rappel quelques jours avant (deux semaines avant un délai de résiliation, un mois avant une expiration, une semaine avant un délai de recours, un jour avant un rendez-vous) pour les personnes de **À** ; il figure alors aussi dans l’abonnement au calendrier. × écarte une entrée ; elle ne revient pas à la relecture du document.
- **Rechercher à nouveau** relit le texte ; **avec l’IA** interroge aussi le modèle de langage (ses trouvailles sont marquées ✦ et le plus souvent à vérifier).
- Documents existants : **Rechercher maintenant** dans [Paramètres › Rappels](/settings/reminders) les parcourt tous en arrière-plan, par règles, et sur demande aussi avec l’IA (une requête par document).
