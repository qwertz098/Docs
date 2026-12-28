# Application de bureau

L’application de bureau pour **Windows, Linux et macOS** affiche Docs dans sa propre fenêtre et ajoute ce qu’un navigateur ne sait pas faire : des **dossiers surveillés**, **Envoyer vers › Docs**, le **scanner** et une icône dans la **zone de notification**. Elle fonctionne selon l’un de deux modes, choisi au premier démarrage :

- **Se connecter à un serveur Docs :** Docs tourne sur un serveur, un NAS ou dans votre entreprise ; l’application est un client. Choisissez-le si Docs est déjà installé quelque part ou si plusieurs personnes l’utilisent.
- **Seulement cet ordinateur :** l’application démarre son propre Docs en arrière-plan – pas de serveur, pas de Docker, pas de connexion. Les documents restent dans votre dossier utilisateur. Choisissez-le pour essayer Docs ou si vous êtes seul à l’utiliser sur ce PC. Voir [Passer à un serveur](/help/desktop#passer-a-un-serveur).

![Les deux modes de l’application de bureau : connectée à un serveur Docs, ou seulement cet ordinateur](/help/desktop-modes.png)

## Profils

Chaque compte de l’ordinateur a ses propres réglages. Si plusieurs personnes partagent un compte, ajoutez un **profil** par personne : chacun a sa propre adresse Docs, sa propre connexion et ses propres dossiers surveillés. Les profils se changent dans la fenêtre et dans la zone de notification ; un fichier du dossier d’un profil ne va jamais que dans le Docs de cette personne.

Les profils séparent connexions et dossiers, mais ne sont **pas une frontière de sécurité** : quiconque utilise ce compte de l’ordinateur peut ouvrir chaque profil ; là où c’est important, donnez à chaque personne son propre compte. Sous macOS 14 et plus récent, chaque profil a son propre stockage du navigateur ; sur un macOS plus ancien, tous en partagent un, donc changer de profil déconnecte l’autre dans sa fenêtre. **Supprimer un profil** efface ses fichiers qui attendent encore dans l’application (Envoyer vers, numérisations pas encore envoyées) et sa connexion dans la fenêtre, et met fin à sa clé dans Docs – plus tard, dès que Docs est joignable, si ce n’est pas possible tout de suite.

## Connexion

Pour un profil serveur, l’application ouvre Docs ; connectez-vous comme d’habitude. Docs demande alors **Connecter l’application de bureau ?** et affiche un code – l’application affiche le même. Après **Connecter**, l’application reçoit sa propre clé : elle peut **seulement déposer des fichiers dans votre espace personnel** et demander lesquels de ses fichiers Docs a déjà, rien d’autre (pas de recherche ; la lecture seulement si vous autorisez *Archive comme lecteur*, voir plus bas). Sous [Réglages](/settings) › *Application de bureau* vous voyez vos applications connectées et en retirez une avec **Déconnecter** ; *Se déconnecter partout* et la réinitialisation du mot de passe y mettent fin aussi. La clé est conservée dans le trousseau du système.

Avec un service de connexion en amont (Authelia), seuls les chemins d’envoi de l’application le traversent ; Docs vérifie lui-même la clé. Avec Authentik, ajoutez `^/api/v1/device/(claim|me|upload|has-files|disconnect)$` et `^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$` aux chemins sans authentification.

Une clé inutilisée pendant un an prend fin d’elle-même ; chaque envoi la prolonge. Les administrateurs y voient les applications de bureau de chaque personne et peuvent déconnecter n’importe laquelle. Reconnecter un profil met fin à son ancienne clé. Une adresse en `http://` hors de cet ordinateur et de votre réseau domestique n’est acceptée qu’après un avertissement clair : documents et clé passeraient en clair sur le réseau – utilisez `https://`.

## Dossiers surveillés

Un profil surveille autant de dossiers que vous voulez ; il propose `Documents/Docs/<nom>`, **Ajouter un dossier…** en ajoute d’autres. Les nouveaux fichiers qu’ils contiennent vont dans Docs. Chaque dossier a ses propres **réglages** : des étiquettes pour chaque fichier, un correspondant, un type de document, des champs personnalisés (`Nom=Valeur`) et les **niveaux de sous-dossiers** – vide, chaque nom de sous-dossier devient une étiquette ; sinon comme pour le script de dossier, par ex. `korrespondent,feld:Jahr` fait de `Stadtwerke/2026/facture.pdf` un document du correspondant *Stadtwerke* avec le champ *Jahr* = 2026.

- **Laisser les fichiers en place** (par défaut pour un nouveau dossier) : l’application mémorise la somme de contrôle (SHA-256) de chaque fichier. Un fichier renommé ou copié n’est pas renvoyé ; un fichier modifié sur place devient une **nouvelle version** de son document (ses étiquettes et valeurs restent).
- **Déplacer dans un sous-dossier :** un fichier envoyé va dans **Gesendet** (ou *Envoyé*, dans la langue de ce moment), avec ses sous-dossiers ; les fichiers refusés vont dans **Docs-abgelehnt**. Un dossier d’une version plus ancienne de l’application continue ainsi.
- **Supprimer :** un fichier envoyé est supprimé ; les fichiers refusés vont dans **Docs-abgelehnt**.

**Exclure** accepte des motifs, un par ligne : `*` et `?` dans un nom, `**` à travers les dossiers ; sans `/`, un motif s’applique aux noms de fichiers et de dossiers (`Thumbs.db`, `Brouillons`), avec `/` au chemin dans le dossier (`Archives/*.pdf`). Un nouveau dossier commence avec `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak` et `*.lnk` ; les téléchargements partiels et les noms commençant par un point sont toujours ignorés.

Un fichier encore en cours d’écriture n’est pris que lorsqu’il ne change plus. **Hors connexion**, les fichiers attendent simplement et partent plus tard. La zone de notification met en pause tous les dossiers surveillés, les réglages d’un dossier le désactivent seul. Chaque dossier indique sa dernière vérification, le dernier fichier envoyé et ce qui a échoué ; **Vérifier maintenant** regarde tout de suite, même pendant la pause après une absence de réponse de Docs.

Avant l’envoi, l’application demande à Docs lesquels des nouveaux fichiers il a déjà – seulement parmi les documents que vous pouvez voir, seulement par somme de contrôle – et les saute. Seul Docs lui-même place un fichier dans **Docs-abgelehnt** (un type qu’il n’accepte pas, trop volumineux) ; une erreur d’un proxy en amont ou une mauvaise adresse laisse le fichier en attente. Un fichier illisible (ouvert par un autre programme) est ignoré et signalé, les autres continuent. Un fichier modifié pendant son envoi reste et repart dès qu’il est stable ; un fichier que Docs a déjà n’est jamais envoyé deux fois.

## Envoyer vers et Ouvrir avec

- **Windows :** clic droit sur des fichiers › **Envoyer vers › Docs**, ou *Ouvrir avec › Docs*.
- **Linux :** *Ouvrir avec › Docs* dans le gestionnaire de fichiers.
- **Ligne de commande :** `docs-desktop --send fichier1.pdf fichier2.jpg`.

Les fichiers vont au profil marqué *utilisé pour « Envoyer vers » et le scanner* ; les originaux restent à leur place.

## Scanner

- **Windows :** WIA – les scanners de presque tous les fabricants. Choisissez le scanner, numérisez une ou plusieurs pages (aussi depuis le chargeur) ; elles deviennent **un seul PDF**. TWAIN n’est pas proposé : WIA couvre les mêmes appareils.
- **Linux, macOS :** avec le programme `scanimage` (paquet *sane-utils*, sur macOS *sane-backends* via Homebrew), une page par clic. Sans lui, la numérisation est désactivée.

Les PDF existants ne sont jamais modifiés ; une numérisation devient un nouveau PDF sans recompresser les images.

## Archive comme lecteur

Sous *Profils*, **Afficher l’archive comme lecteur** affiche ce que vous pouvez lire dans Docs sous forme de dossiers dans l’Explorateur (Windows) ou le gestionnaire de fichiers (Linux) : **Étiquettes**, **Correspondants**, **Types**, **Années**. Un dossier d’étiquette contient ses documents et, en sous-dossiers, les étiquettes en dessous et celles que ses documents portent aussi – *Étiquettes › A › B* contient les documents avec A et B, et ainsi de suite jusqu’au document seul. Un fichier s’appelle `<date> <titre>.<extension>` ; les pages web et fichiers Office viennent en PDF, tout le reste en original.

- **D’abord autoriser :** l’application ne lit qu’une fois que vous l’autorisez dans Docs sous [Réglages](/settings) › *Application de bureau* › **Archive comme lecteur** (l’application ouvre cette page avec **Autoriser dans Docs**). Vous pouvez le retirer là à tout moment ; l’envoi continue. Le lecteur montre exactement ce que vous pouvez lire dans Docs.
- **Windows :** le lecteur apparaît comme **Docs (<profil>)** dans le volet de navigation de l’Explorateur, comme OneDrive. Un fichier n’est chargé qu’à l’ouverture (*en ligne uniquement*) ; *Toujours conserver sur cet appareil* et *Libérer de l’espace* fonctionnent comme d’habitude.
- **Linux :** le lecteur est monté avec FUSE sur `~/Docs (<profil>)` (modifiable) ; un utilisateur normal a besoin de `fusermount3` (paquet *fuse3*).
- **Lecture seule :** supprimer, renommer et déplacer sont refusés – faites-le dans Docs ; l’application dit pourquoi. Les fichiers déposés dans le dossier **Eingang** tout en haut sont envoyés comme ceux du dossier surveillé, puis le quittent ; sous Windows, un fichier déposé ailleurs est déplacé dans *Eingang*.
- Les changements dans Docs apparaissent après quelques secondes (*Chercher des changements toutes les … secondes*, 30 par défaut, et dès qu’une fenêtre de l’application reçoit le focus). macOS n’est pas encore pris en charge : il faut un File Provider et un compte développeur Apple.

## Seulement cet ordinateur

Docs tourne sur `http://127.0.0.1:<port>` et ne répond qu’à cet ordinateur. Les autres comptes et programmes de l’ordinateur n’obtiennent rien sans la clé que l’application garde dans votre trousseau.

- **Port local :** 8765 par défaut (ou le suivant libre). À modifier dans l’application sous *Cet ordinateur* ; si le port est occupé au démarrage, l’application le dit et en propose un libre.
- **Reconnaissance de texte :** l’allemand et l’anglais sont fournis avec l’application sous Windows ; d’autres langues sous [Administration](/admin/ocr-languages) › *Langues de la reconnaissance de texte*. Sous Linux et macOS, installez Tesseract (`tesseract-ocr`, `tesseract-ocr-deu` ; macOS : `brew install tesseract tesseract-lang`).
- **IA :** l’application n’apporte aucun modèle d’IA. Suggestions, questions, reconnaissance de texte par IA des numérisations difficiles et recherche sémantique utilisent un fournisseur choisi sous [Administration › IA](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service (par exemple un Ollama ou LM Studio que vous faites tourner vous-même) – ou les agents de votre abonnement. Le contenu des documents ne part vers un service extérieur qu’après votre confirmation. Sans IA, tout fonctionne avec des règles et l’apprentissage.
- **Outils d’IA** sur cet ordinateur (Claude Code, Claude Desktop, autres clients MCP) : voir [IA](/help/ai).
- Journaux : *Cet ordinateur › Ouvrir les journaux*. Si Docs s’arrête de façon inattendue, l’application le redémarre.
- **Fichiers HTML** (par exemple des e-mails ou factures enregistrés) : l’application les transforme en PDF avec l’affichage web du système – WebView2 sous Windows, WebKit sous macOS et Linux –, comme Gotenberg sur un serveur. De façon invisible, sans JavaScript et sans rien charger depuis Internet : les images et polices externes manquent alors dans le PDF. *Cet ordinateur* affiche **Affichage HTML : activé**. Les fichiers Office restent ici au texte.

- **Sécurité :** l’application ne parle qu’à son propre Docs – elle vérifie une preuve avant de remettre sa clé ou un fichier – et garde le dossier des données lisible uniquement par votre compte. Un Docs resté actif après un plantage de l’application est arrêté au démarrage suivant ; deux ne travaillent jamais sur les mêmes données.

## Passer à un serveur

Il n’y a aucune synchronisation entre les deux modes. Pour déménager :

1. Dans le Docs de l’application : [Administration › Sauvegarde](/admin/backup) – créez un jeu de sauvegarde.
2. Installez Docs sur le serveur et restaurez-y le jeu de sauvegarde ([Sauvegarde](/help/backup)).
3. Dans l’application : ajoutez un profil **Se connecter à un serveur Docs**, puis supprimez le profil *Cet ordinateur* (ses données restent dans votre dossier utilisateur jusqu’à ce que vous les supprimiez).

## Installation

Les programmes d’installation pour Windows (`.exe`), Linux (`.deb`, `.rpm` ; ils utilisent WebKitGTK et GTK du système, pas d’AppImage ; Ubuntu 26.04 ou une distribution avec au moins glibc 2.43 et WebKitGTK 2.52 – Debian 12/13 et Ubuntu 22.04/24.04 sont trop anciens) et macOS (`.dmg`, Apple silicon uniquement, pas les Mac Intel) se trouvent sur la page des versions. Ils ne sont pas encore signés : Windows SmartScreen demande une fois (*Informations complémentaires › Exécuter quand même*) ; sur macOS, ouvrez l’application la première fois par clic droit › **Ouvrir** (ou *Réglages Système › Confidentialité et sécurité › Ouvrir quand même*).

## Mises à jour

L’application cherche une nouvelle version au démarrage et une fois par jour (*À propos › Rechercher des mises à jour*, activé par défaut ; **Rechercher maintenant** cherche tout de suite). Seule la demande du dernier numéro de version part vers GitHub – aucun document, aucun réglage, aucun identifiant. S’il y en a une, la zone de notification et la fenêtre affichent **Mise à jour vers <version> disponible**.

Sous Windows et macOS, **Installer et redémarrer** l’installe en un clic : l’application télécharge la mise à jour, vérifie sa signature, arrête proprement *Seulement cet ordinateur*, installe et redémarre. Rien n’est jamais installé sans ton clic. Avant toute modification de la base de données, Docs crée lui-même un jeu de sauvegarde au démarrage suivant. Sous Linux et dans une version sans signature, l’application affiche seulement **Nouvelle version <version>** avec un lien vers la page de la version ; y récupérer le nouveau paquet ou programme d’installation.

Si ton serveur Docs attend une application plus récente, le profil affiche **Le serveur attend au moins la version <version>** avec la même action.

## Pour les administrateurs : prédéfinir un serveur

Pour un déploiement, l’adresse de Docs peut être prédéfinie, avec `docs-desktop --server https://docs.example.com` ou un fichier `docs-desktop.json` :

```json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
```

- **Windows :** placer le fichier à côté du `.exe` d’installation ; l’installateur le copie dans le dossier d’installation, à côté de `docs-desktop.exe`.
- **macOS :** à côté de `Docs.app` ou en `/Library/Application Support/Docs/docs-desktop.json`.
- **Linux :** `/etc/docs-desktop.json` (ou à côté du programme).

Au premier démarrage sans profil, l’application crée alors le profil serveur et affiche directement le code de connexion ; elle ne modifie jamais les profils existants. `label` nomme le profil (vide : nom de l’ordinateur et du compte), `local_allowed: false` masque *Seulement cet ordinateur*. Une adresse `http://` sur Internet demande d’abord confirmation, comme à la saisie.
