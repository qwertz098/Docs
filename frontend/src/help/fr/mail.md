# E-mail vers Docs, lien de dépôt

**Adresses de réception :** envoyez des documents à `tag1+tag2+name@docs.example.com`. Les parties deviennent des étiquettes (les fautes de frappe sont reconnues), la dernière partie peut être une personne, une partie peut aussi être un espace (par exemple foyer). Les mots inconnus sont seulement suggérés.

- Seuls les expéditeurs enregistrés pour vous sont acceptés.
- **Le contrôle de l’expéditeur est simple :** Docs compare uniquement l’adresse d’expédition écrite dans l’e-mail (From), sans SPF ni DKIM. Cette adresse se falsifie facilement – quiconque connaît votre adresse Docs et l’un de vos expéditeurs autorisés peut déposer des documents sur votre pile. Ils arrivent comme documents non vérifiés et ne modifient jamais les documents existants, mais vérifiez un courrier inattendu avant d’agir (payer une facture, par exemple) et gardez l’adresse pour vous. Une boîte fourre-tout via IMAP apporte les filtres anti-spam et anti-usurpation de votre fournisseur de messagerie.
- **Personne inconnue** dans l’adresse (même en tenant compte des fautes de frappe) : si l’expéditeur appartient à exactement une personne, l’e-mail va à celle-ci ; dans un Docs à une seule personne, à cette personne ; sinon il est refusé et consigné – il n’arrive jamais chez quelqu’un d’autre.
- Deux possibilités : une boîte mail fourre-tout via IMAP – aucun port ouvert – ou le propre serveur de réception de Docs (profil Compose *mx*, port 25).

**Lien de dépôt :** votre lien personnel ouvre l’**app de dépôt** – numériser avec redressement et envoyer, rien d’autre. Idéal en déplacement quand seul le port de dépôt est ouvert ; il ne demande pas de connexion, le code personnel du lien est la clé – ne transmettez donc pas le lien. Sur le téléphone, choisissez « Sur l’écran d’accueil ». Une fois ouvert avec une connexion, le lien s’ouvre aussi sans réseau ; les numérisations attendent alors sur le téléphone. **Nouveau lien** sous [Paramètres › Sources](/settings/sources) en crée un nouveau – l’ancien cesse aussitôt de fonctionner.

## Boîtes mail et dossiers

- **Boîtes mail** (IMAP) : chaque personne ajoute les siennes sous [Paramètres › Sources](/settings/sources). Chiffrement SSL/TLS (port 993) ou STARTTLS (143) ; *Aucun* uniquement dans le réseau local, car le mot de passe circule alors en clair. Docs n’ouvre que le dossier indiqué et, si vous le souhaitez, marque d’une étiquette les e-mails relevés.
- **Une boîte mail par dossier, avec ses propres étiquettes :** pour le courrier envoyé, ajoutez une deuxième boîte avec le dossier `Sent` (`Envoyés`, `Sent Items` – selon le fournisseur). *Étiquettes* donne à chaque document d’une boîte des étiquettes fixes, par exemple `sortant` pour Envoyés et `entrant` pour la réception ; les automatisations peuvent aussi tester la boîte (*Boîte mail est Envoyés*).
- **Dossiers** (administrateurs) : un partage de scanner monté dans le conteneur (par exemple `/consume`) ou un dossier cloud via WebDAV. Les nouveaux fichiers arrivent sur la pile ; ensuite Docs les garde, les déplace ou les supprime, selon le réglage.
- Si l’adresse ou l’utilisateur d’une boîte mail ou d’un dossier change, saisissez à nouveau le mot de passe – il ne part jamais vers un autre serveur sans qu’on le demande.

## Microsoft 365 (OneDrive, SharePoint)

Les administrateurs peuvent prendre des documents dans un dossier OneDrive (personnel, professionnel ou scolaire) ou une bibliothèque de documents SharePoint, comme dans un partage de scanner. Docs dialogue avec Microsoft Graph via **votre propre inscription d’application** – il n’y a pas d’application Docs chez Microsoft ni de secret :

1. Dans le centre d’administration Microsoft Entra (ou sur portal.azure.com) › **Inscriptions d’applications** › **Nouvelle inscription** : un nom comme *Docs*, types de comptes « tout annuaire organisationnel et comptes Microsoft personnels » (ou seulement votre organisation). Aucune adresse de redirection n’est nécessaire.
2. **Authentification** › **Autoriser les flux de clients publics** : *Oui*.
3. **Autorisations d’API** › Microsoft Graph › déléguées : `Files.ReadWrite.All` (ou `Files.Read.All` si Docs doit seulement laisser les fichiers), `User.Read`, `offline_access`. Pour un compte professionnel, votre administrateur doit parfois donner son consentement.
4. Copiez l’**ID d’application (client)** et, pour les comptes professionnels, l’**ID de l’annuaire (locataire)** ou votre domaine.

Ensuite, dans [Paramètres › Sources](/settings/sources) › **Nouvelle source dossier** › *Microsoft 365* : saisissez l’ID client et le locataire (`common` pour les deux types de compte, `consumers` pour un OneDrive personnel, `organizations` ou votre locataire pour le travail), enregistrez, **Se connecter** : Docs affiche un code et la page de Microsoft – connectez-vous-y avec le compte dont Docs doit prendre les fichiers ; Docs s’en aperçoit tout seul. **Choisir le dossier** : choisissez le lecteur et le dossier, ou collez l’adresse d’une bibliothèque ou d’un dossier SharePoint.

- Docs ne demande à Microsoft que les **modifications** (requêtes delta), à l’intervalle choisi ; la première exécution prend ce qui se trouve déjà dans le dossier.
- Ensuite, chaque fichier est **conservé** (mémorisé), **déplacé** dans le sous-dossier `Docs-abgelegt` ou **supprimé** (corbeille de OneDrive) – comme pour les dossiers. Les fichiers refusés vont dans `Docs-abgelehnt`. Les noms des sous-dossiers deviennent des étiquettes.
- Chaque fichier passe par les mêmes contrôles, le bac à sable et la quarantaine qu’un envoi ; les fichiers au-dessus de la limite d’envoi sont refusés sans être téléchargés.
- **Uniquement vos propres fichiers :** Docs récupère vos fichiers depuis votre propre cloud vers Docs. Aucun contenu de document ni aucune donnée de contact ne part chez Microsoft ; Docs n’atteint que les adresses de connexion, de Graph et de téléchargement de Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).
- La connexion est conservée sous forme de jeton chiffré, comme un mot de passe. Un nouvel ID client ou locataire, ou le passage de *conserver* à *déplacer*/*supprimer* (plus de droits), demande une nouvelle connexion ; **Se déconnecter** l’oublie.
- Préréglages pour les nouvelles sources dans `.env` : `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT` ; `DOCS_M365_CLOUD` pour les clouds du gouvernement américain ou de la Chine.

## E-mails Outlook (Microsoft 365)

Chaque personne peut ajouter sa **propre boîte Outlook** (Microsoft 365, Outlook.com) dans [Paramètres › Sources](/settings/sources) › **Outlook (Microsoft 365)** – comme une boîte IMAP, mais connectée avec un code au lieu d’un mot de passe. Elle utilise la même inscription d’application que ci-dessus ; ajoutez l’autorisation déléguée `Mail.Read` (conserver seulement) ou `Mail.ReadWrite` (déplacer, marquer comme lu ou attribuer une catégorie).

- **Se connecter**, puis **Choisir le dossier** : le dossier de messagerie que Docs lit (par exemple la boîte de réception ou un dossier *Rechnungen*). Après la première exécution, Docs ne demande que les e-mails nouveaux et modifiés.
- Chaque e-mail suit les mêmes règles que les e-mails vers Docs : expéditeurs autorisés, `@nom` et `#étiquette` dans l’objet ou les premières lignes quand vous transférez depuis votre propre adresse, la boîte commune, et une note sur l’e-mail lorsqu’une pièce jointe a été refusée.
- **Les catégories deviennent des étiquettes** ; dans *Catégories → étiquettes*, vous les renommez (`Rechnung = Facture`) ou les ignorez (`Privat =`). Un e-mail avec indicateur reçoit *à faire*. *Uniquement les e-mails avec la catégorie* ne prend que ceux que vous marquez, par exemple avec `Docs`.
- **Ensuite :** conserver, déplacer dans un sous-dossier (`Docs-abgelegt`), marquer comme lu ou attribuer une catégorie (`Docs`). Un e-mail que Docs possède déjà est reconnu et n’est pas récupéré à nouveau.
- **Uniquement vos propres e-mails :** Docs récupère vos e-mails depuis votre propre compte Microsoft vers Docs ; rien de Docs ne part chez Microsoft.

## Adresses du réseau local

Les boîtes mail, dossiers cloud, webhooks, ntfy et imports joignent les adresses sur Internet. Les adresses du réseau local (NAS, votre propre serveur mail) restent fermées jusqu’à ce qu’un administrateur les inscrive sous [Paramètres › Sources](/settings/sources) › **Adresses du réseau local** : noms d’hôte, adresses ou réseaux entiers, séparés par des virgules (par exemple `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` dans `.env` complète la liste.

## Adresses personnelles et expéditeurs autorisés

Dans [Paramètres › Sources](/settings/sources), chaque personne tient deux listes (les administrateurs peuvent modifier celles de tous) :

- **Adresses mail personnelles** – les adresses depuis lesquelles vous écrivez (par exemple `anna@example.net`, `anna.schmidt@example.org`). Chacune n'appartient qu'à une personne. Une nouvelle adresse ne compte qu'une fois confirmée : Docs y envoie un lien (si l'envoi de mails est configuré – à ouvrir en étant connecté), sinon un administrateur la confirme. L'adresse mail de votre compte est toujours la vôtre. D'ici là, elle apparaît comme *pas encore confirmée* ; Docs ne dit jamais à qui appartient une adresse. Elles indiquent à Docs qui transfère un mail.
- **Expéditeurs autorisés** – d'autres dont les mails peuvent arriver pour vous, comme `rechnung@stadtwerke.de` ou un domaine entier `@stadtwerke.de`. Plusieurs personnes peuvent indiquer le même expéditeur.

## Adresse de la boîte commune

Les mails à `eingang@docs.example.com` (ou `inbox@…` ; les administrateurs fixent les noms) vont dans la [boîte commune](/help/scan) : la lettre en pièce jointe décide du destinataire, comme pour le scanner central – sûr va directement au destinataire, incertain attend. Seuls les expéditeurs inscrits sont acceptés.

## Transférer avec @nom et #étiquette

Quand vous transférez un mail depuis une de **vos adresses personnelles**, écrivez `@nom` et `#étiquette` dans l'**objet** ou les **premières lignes** du mail (au-dessus de la partie transférée) :

- Objet `Fwd: Stromrechnung @kristian #steuer` – va dans l'espace de Kristian avec l'étiquette *Steuer*.
- `@haushalt` – dans l'entité Foyer ; `#auto #versicherung` – deux étiquettes.

`@nom` est un identifiant, un nom ou une entité (les petites fautes de frappe sont tolérées) et ne vaut que pour un espace où vous pouvez **écrire** (le vôtre, une entité où vous écrivez, ou un espace personnel qu'on vous a ouvert, à vous ou à votre groupe). Ambigu, inconnu ou non autorisé : le `@nom` ne décide rien – le mail va à la personne de l'adresse, avec une note sur le document ; seul un mail envoyé à l'adresse de la boîte commune y attend. Il n'arrive jamais chez la mauvaise personne. Les marques d'autres expéditeurs sont ignorées. Docs retire les marques du titre et de la note. Elles fonctionnent à toutes les adresses, y compris dans une simple boîte relevée par IMAP ou depuis Outlook (là, `#étiquette` seule étiquette le mail dans l'espace de la boîte, et un `@nom` refusé l'y laisse).

- **GMX / WEB.DE :** *Weiterleiten*, ajoutez `@nom #étiquette` à la fin de l'objet, envoyez à votre adresse Docs.
- **Gmail :** *Transférer*, écrivez `@nom #étiquette` sur la première ligne au-dessus de « ---------- Forwarded message --------- ».
- **Outlook / Apple Mail / Thunderbird :** pareil – dans l'objet ou la première ligne.

**Remplir des champs :** `#Nom=Valeur` remplit un champ personnalisé de l'espace (majuscules indifférentes), par ex. `#Projet="Nord neuf"` (une valeur avec espaces entre guillemets, aussi “…”), `#Année=2026`, `#Échéance=31.12.2026` ; `#correspondent=…` et `#type=…` (ou `#korrespondent`, `#dokumentart`) fixent le correspondant et le type de document. Comme `#étiquette`, cela vaut pour le courriel et ses pièces jointes. Ce qui ne convient pas (champ inconnu, valeur refusée par le champ) n'est pas repris, et une note sur le document le dit. Un nouveau choix d'un champ à choix n'est ajouté que pour les administrateurs (ou l'unique utilisateur). L'adresse `étiquette+nom@…` ne met que des étiquettes.

## Conserver l’e-mail lui-même (#mail)

Une boîte aux lettres ne conserve par défaut que les **pièces jointes** ; le texte de l’e-mail devient une note sur elles. Avec *Conserver chaque e-mail lui-même* sous [Paramètres › Sources](/settings/sources), chaque e-mail est aussi conservé comme document. Les boîtes configurées auparavant gardent leur réglage.

- **`#mail`** dans l’objet ou les premières lignes – depuis une de vos propres adresses, comme `@nom` et `#étiquette` – conserve aussi cet e-mail comme document, à votre adresse Docs et dans une boîte aux lettres. Docs retire le marqueur ; il ne devient jamais une étiquette, même si une étiquette *mail* existe (celle-ci se pose à la main ou dans l’adresse).
- **Sans pièce jointe :** à votre adresse Docs, l’e-mail lui-même est conservé. Dans une boîte aux lettres seulement s’il était adressé à Docs (une adresse de réception Docs ou un `@nom`) ou porte `#mail` ; sinon rien n’en est enregistré.
- **E-mail et pièces jointes vont ensemble :** une pièce jointe affiche *De l’e-mail* avec un lien vers l’e-mail (ou *l’e-mail lui-même n’a pas été conservé*), l’e-mail affiche ses pièces jointes. Dans la liste des documents, **Avec e-mail et pièces jointes** les sélectionne avec les documents cochés.
- **Transférer en pièce jointe** (Outlook : *Plus › Transférer en tant que pièce jointe*, Ctrl+Alt+F ; Thunderbird : *Message › Transférer en tant que › Pièce jointe*) : Docs conserve l’**e-mail d’origine** avec son propre expéditeur, sa date et ses en-têtes au lieu de votre transfert, et ses pièces jointes comme documents à part. Vos `@nom`, `#étiquette` et `#mail` dans le transfert comptent toujours.
- **Un e-mail qui ne peut pas être décomposé** (un en-tête de pièce jointe cassé, des e-mails imbriqués très profondément) est conservé tel qu’il est arrivé, avec une remarque indiquant ce qui n’a pas pu en être extrait. Un e-mail d’une boîte qui échoue lors de trois passages est ignoré : il reste dans la boîte, et la dernière erreur de la boîte ainsi que l’historique l’indiquent.
- **Glisser-déposer :** un e-mail enregistré en `.eml` ou `.msg` (glissez-le de Thunderbird ou Outlook sur le bureau, ou *Enregistrer sous*) peut être téléversé ou déposé dans le dossier surveillé de l’application de bureau comme tout fichier ; Docs l’affiche comme e-mail, ses pièces jointes restent dedans.

## Adresse personnelle secrète

Les adresses d'expéditeur peuvent être falsifiées : un mail ne prouve pas qui l'a envoyé. Sous [Paramètres › Sources](/settings/sources), vous pouvez créer une **adresse personnelle secrète** comme `anna.k7x2m9q4@docs.example.com` que vous seul connaissez, et y transférer comme à votre adresse habituelle. Avec **Ne tenir compte de @nom et #tag que pour les mails à cette adresse**, vos marques ne comptent que là ; un mail falsifié envoyé à votre adresse habituelle ne peut alors rien attribuer. **Renouveler** en crée une nouvelle ; l'ancienne ne fonctionne plus.

## Script de dossier

Dans [Paramètres › Sources](/settings/sources), à côté du lien de dépôt, **Script de dossier** télécharge `docs-send.bat` (Windows) ou `docs-send.sh` (Linux, macOS) avec votre lien déjà inscrit. Placez-le dans un dossier et lancez-le (Windows : double-clic ; Linux/macOS : `sh docs-send.sh`) : il envoie chaque fichier du dossier et de ses sous-dossiers à Docs, l'un après l'autre, et dit pour chacun s'il est arrivé. Il ne lui faut que `curl` (fourni avec Windows 10 et 11).

- **Les sous-dossiers deviennent des étiquettes** de leur contenu : `Factures\Électricité\a.pdf` reçoit *Factures* et *Électricité*. `-t "Impôts,2026"` donne d'autres étiquettes à tous les fichiers.
- **Attribuer les niveaux :** `--levels` indique pour chaque niveau, depuis le haut, ce qu'est le nom du dossier : `tag`, `correspondent`, `type`, `field:Nom` (un champ personnalisé) ou `skip` ; les niveaux plus profonds deviennent des étiquettes. `--levels "correspondent,field:Année"` fait de `Fournisseur\2026\facture.pdf` le correspondant *Fournisseur* et Année = 2026. Une valeur qui ne convient pas (champ inconnu, pas une date) n'est pas reprise et s'affiche comme remarque ; le fichier arrive quand même. Un nouveau choix d'un champ à choix n'est ajouté que pour les administrateurs.
- Les fichiers restent en place – Docs reconnaît les envois en double ; avec `--move`, ceux envoyés vont dans le sous-dossier `gesendet`. `--dry-run` montre seulement ce qui serait envoyé. Les fichiers cachés, `Thumbs.db`, `desktop.ini` et les téléchargements partiels sont ignorés.
- Si Docs fonctionne sans connexion (`DOCS_AUTH=none`), l'adresse de Docs lui-même fonctionne à la place du lien, par ex. `docs-send.bat http://localhost:8080`.
- Les certificats sont vérifiés. Avec votre propre autorité de certification (Caddy dans le réseau local), ajoutez d'abord son certificat racine au système.
