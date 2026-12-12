# E-mail vers Docs, lien de dépôt

**Adresses de réception :** envoyez des documents à `tag1+tag2+name@docs.example.com`. Les parties deviennent des étiquettes (les fautes de frappe sont reconnues), la dernière partie peut être une personne, une partie peut aussi être un espace (par exemple foyer). Les mots inconnus sont seulement suggérés.

- Seuls les expéditeurs enregistrés pour vous sont acceptés.
- **Le contrôle de l’expéditeur est simple :** Docs compare uniquement l’adresse d’expédition écrite dans l’e-mail (From), sans SPF ni DKIM. Cette adresse se falsifie facilement – quiconque connaît votre adresse Docs et l’un de vos expéditeurs autorisés peut déposer des documents sur votre pile. Ils arrivent comme documents non vérifiés et ne modifient jamais les documents existants, mais vérifiez un courrier inattendu avant d’agir (payer une facture, par exemple) et gardez l’adresse pour vous. Une boîte fourre-tout via IMAP apporte les filtres anti-spam et anti-usurpation de votre fournisseur de messagerie.
- **Personne inconnue** dans l’adresse (même en tenant compte des fautes de frappe) : si l’expéditeur appartient à exactement une personne, l’e-mail va à celle-ci ; dans un Docs à une seule personne, à cette personne ; sinon il est refusé et consigné – il n’arrive jamais chez quelqu’un d’autre.
- Deux possibilités : une boîte mail fourre-tout via IMAP – aucun port ouvert – ou le propre serveur de réception de Docs (profil Compose *mx*, port 25).

**Lien de dépôt :** votre lien personnel ouvre l’**app de dépôt** – numériser avec redressement et envoyer, rien d’autre. Idéal en déplacement quand seul le port de dépôt est ouvert ; il ne demande pas de connexion, le code personnel du lien est la clé – ne transmettez donc pas le lien. Sur le téléphone, choisissez « Sur l’écran d’accueil ». Une fois ouvert avec une connexion, le lien s’ouvre aussi sans réseau ; les numérisations attendent alors sur le téléphone. **Nouveau lien** sous [Paramètres › Sources](/settings/sources) en crée un nouveau – l’ancien cesse aussitôt de fonctionner.

## Boîtes mail et dossiers

- **Boîtes mail** (IMAP) : chaque personne ajoute les siennes sous [Paramètres › Sources](/settings/sources). Chiffrement SSL/TLS (port 993) ou STARTTLS (143) ; *Aucun* uniquement dans le réseau local, car le mot de passe circule alors en clair. Docs n’ouvre que le dossier indiqué et, si vous le souhaitez, marque d’une étiquette les e-mails relevés.
- **Dossiers** (administrateurs) : un partage de scanner monté dans le conteneur (par exemple `/consume`) ou un dossier cloud via WebDAV. Les nouveaux fichiers arrivent sur la pile ; ensuite Docs les garde, les déplace ou les supprime, selon le réglage.
- Si l’adresse ou l’utilisateur d’une boîte mail ou d’un dossier change, saisissez à nouveau le mot de passe – il ne part jamais vers un autre serveur sans qu’on le demande.

## Adresses du réseau local

Les boîtes mail, dossiers cloud, webhooks, ntfy et imports joignent les adresses sur Internet. Les adresses du réseau local (NAS, votre propre serveur mail) restent fermées jusqu’à ce qu’un administrateur les inscrive sous [Paramètres › Sources](/settings/sources) › **Adresses du réseau local** : noms d’hôte, adresses ou réseaux entiers, séparés par des virgules (par exemple `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` dans `.env` complète la liste.

## Adresses personnelles et expéditeurs autorisés

Dans [Paramètres › Sources](/settings/sources), chaque personne tient deux listes (les administrateurs peuvent modifier celles de tous) :

- **Adresses mail personnelles** – les adresses depuis lesquelles vous écrivez (par exemple `anna@gmx.de`, `anna.schmidt@gmail.com`). Chacune n'appartient qu'à une personne. Une nouvelle adresse ne compte qu'une fois confirmée : Docs y envoie un lien (si l'envoi de mails est configuré – à ouvrir en étant connecté), sinon un administrateur la confirme. L'adresse mail de votre compte est toujours la vôtre. D'ici là, elle apparaît comme *pas encore confirmée* ; Docs ne dit jamais à qui appartient une adresse. Elles indiquent à Docs qui transfère un mail.
- **Expéditeurs autorisés** – d'autres dont les mails peuvent arriver pour vous, comme `rechnung@stadtwerke.de` ou un domaine entier `@stadtwerke.de`. Plusieurs personnes peuvent indiquer le même expéditeur.

## Adresse de la boîte commune

Les mails à `eingang@docs.example.com` (ou `inbox@…` ; les administrateurs fixent les noms) vont dans la [boîte commune](/help/scan) : la lettre en pièce jointe décide du destinataire, comme pour le scanner central – sûr va directement au destinataire, incertain attend. Seuls les expéditeurs inscrits sont acceptés.

## Transférer avec @nom et #étiquette

Quand vous transférez un mail depuis une de **vos adresses personnelles**, écrivez `@nom` et `#étiquette` dans l'**objet** ou les **premières lignes** du mail (au-dessus de la partie transférée) :

- Objet `Fwd: Stromrechnung @kristian #steuer` – va dans l'espace de Kristian avec l'étiquette *Steuer*.
- `@haushalt` – dans l'entité Foyer ; `#auto #versicherung` – deux étiquettes.

`@nom` est un identifiant, un nom ou une entité (les petites fautes de frappe sont tolérées) et ne vaut que pour un espace où vous pouvez **écrire** (le vôtre, une entité où vous écrivez, ou un espace personnel qu'on vous a ouvert, à vous ou à votre groupe). Ambigu, inconnu ou non autorisé : le `@nom` ne décide rien – le mail va à la personne de l'adresse, avec une note sur le document ; seul un mail envoyé à l'adresse de la boîte commune y attend. Il n'arrive jamais chez la mauvaise personne. Les marques d'autres expéditeurs sont ignorées. Docs retire les marques du titre et de la note. Elles fonctionnent à toutes les adresses, y compris dans une simple boîte relevée par IMAP (là, un `@nom` refusé laisse le mail dans l'espace de la boîte).

- **GMX / WEB.DE :** *Weiterleiten*, ajoutez `@nom #étiquette` à la fin de l'objet, envoyez à votre adresse Docs.
- **Gmail :** *Transférer*, écrivez `@nom #étiquette` sur la première ligne au-dessus de « ---------- Forwarded message --------- ».
- **Outlook / Apple Mail / Thunderbird :** pareil – dans l'objet ou la première ligne.

## Adresse personnelle secrète

Les adresses d'expéditeur peuvent être falsifiées : un mail ne prouve pas qui l'a envoyé. Sous [Paramètres › Sources](/settings/sources), vous pouvez créer une **adresse personnelle secrète** comme `anna.k7x2m9q4@docs.example.com` que vous seul connaissez, et y transférer comme à votre adresse habituelle. Avec **Ne tenir compte de @nom et #tag que pour les mails à cette adresse**, vos marques ne comptent que là ; un mail falsifié envoyé à votre adresse habituelle ne peut alors rien attribuer. **Renouveler** en crée une nouvelle ; l'ancienne ne fonctionne plus.
