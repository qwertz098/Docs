# Numériser avec le téléphone et le PC

Sous [Numériser](/scan), vous photographiez le papier ; Docs trouve les coins, redresse et recadre. Vous pouvez ajuster le cadre avec la loupe et choisir un filtre (couleur, niveaux de gris, noir et blanc). Plusieurs pages forment un seul PDF. Docs retire les ombres et aplatit les feuilles pliées ou ondulées. Si le bord de la feuille n’est pas net, la page indique **Vérifier les coins** : touchez et déplacez les coins si besoin. Votre photo est toujours conservée. Avec plusieurs pages, **Redresser, suivante** mène à la prochaine page douteuse ; ‹ › les parcourt toutes. Toutes les pages reçoivent le même blanc. Si la feuille est coupée au bord de la photo, ou si la photo est floue ou trop sombre, Docs en demande une autre : **Reprendre la photo** ne remplace que cette page. Vous pouvez aussi la laisser ; ce qui manque reste blanc. **Série** convient à de nombreuses feuilles : tenez l’appareil au-dessus ; Docs déclenche dès qu’une feuille est immobile et nette à l’image et continue en arrière-plan. Toutes les pages forment un document jusqu’à ce que vous touchiez **Document suivant**, qui le classe. Seule une page avec un problème se signale. Pour une feuille pliée, le cadre montre le pli ; les petits points blancs des côtés se déplacent aussi, un double appui en retire un.

- **Prendre une photo** ouvre l’appareil photo du téléphone (dans les vues intégrées, parfois la galerie).
- **Caméra en direct** (sur PC) affiche l’image de la caméra directement dans la page et reste ouverte pour plusieurs pages.
- **Sur le PC :** faites glisser des photos dans la zone ou utilisez la webcam.
- Sans connexion, les numérisations attendent sur l’appareil et sont envoyées plus tard. Si Docs en refuse une (trop grande, lien plus valable …), elle reste avec son motif sous **Numérisations en attente** sur cette page : réessayer, enregistrer en PDF ou supprimer.
- Les photos d’origine sont conservées à côté du PDF ; leurs métadonnées (EXIF) seulement si vous le choisissez.

## Code QR d'un ticket de caisse

**Scanner un code QR** sous [Scanner](/scan) lit le code QR d'un ticket de caisse – avec la caméra quand le navigateur le permet, sinon à partir d'une image que vous choisissez.

- **Un lien vers un ticket numérique :** Docs affiche l'adresse (l'hôte) et **Récupérer le ticket**. Seul ce clic récupère le ticket – une requête vers l'extérieur, uniquement en https, jamais vers une adresse de votre propre réseau (pas non plus après une redirection), 20 Mo au plus. Un PDF ou une image arrive sur votre pile comme un envoi (avec le lien comme source) ; une page web devient un PDF si l’administrateur a configuré la conversion PDF (la page elle-même est gardée comme original), sinon elle attend en quarantaine comme tout fichier HTML.
- **Le code TSE d'un ticket allemand** (KassenSichV, imprimé sur les tickets papier) : Docs le lit sans aucune requête : date et heure, montants TTC par taux de TVA, total, espèces ou carte, et les numéros de la TSE. Un ticket scanné ou envoyé avec ce code reçoit la date, le total et le type *Ticket de caisse* comme suggestions trouvées ; une valeur que vous avez saisie reste. La signature du code n'est pas vérifiée.

## Partager depuis le téléphone

### Android

Docs installé (et l’app de dépôt installée) apparaissent dans le menu de partage des autres apps : galerie, gestionnaire de fichiers, app de mail, lecteur PDF. Cela fonctionne dans **Chrome**, **Edge** et **Samsung Internet** : installez l’app dans ce navigateur (*Installer l’application* ou *Ajouter à l’écran d’accueil*) et ouvrez-la une fois avec une connexion. **Firefox pour Android ne le peut pas** – il ne prend pas en charge les applications web comme cible de partage (Web Share Target) ; installez Docs pour cela avec un des autres navigateurs, même si vous utilisez Firefox par ailleurs.

Docs accepte tous les types de fichiers qu’il range : PDF, images (aussi HEIC), fichiers Office et OpenDocument, texte, CSV, mails (`.eml`, `.msg`), ZIP et fichiers CAO. Les programmes et scripts ne sont pas proposés. Chaque fichier devient un document à part et passe les mêmes contrôles qu’un envoi de fichier (antivirus, bac à sable, quarantaine). Docs lit lui-même le texte des PDF, des images, des courriels et des fichiers Office ; un PDF avec mot de passe attend que vous l’ouvriez une fois (voir [Rechercher, filtrer, demander](/help/documents)).

**App complète (*Partager › Docs*) :**

- Les fichiers partagés sont d’abord gardés sur le téléphone, puis Docs s’ouvre avec une courte boîte de dialogue : **titre** (pour un seul fichier), **étiquettes**, **espace** (par défaut : la pile de votre espace personnel). *Envoyer* envoie avec ces indications, *Envoyer tel quel* sans elles. **Fermer la boîte de dialogue (ou *Plus tard*) n’envoie rien :** le partage reste sous **Numérisations en attente** comme « Partagé – pas encore envoyé », avec *Envoyer* et *Supprimer*.
- **Sans connexion** (VPN coupé, pas de réseau) : le partage attend sous **Numérisations en attente** sur la page [Numériser](/scan) et part dès que Docs est de nouveau joignable. Rien n’est perdu.
- **Déconnecté ou connexion expirée :** le partage attend aussi et part après la connexion – uniquement sous le compte de la dernière personne connectée sur ce téléphone, jamais sous un autre. Si personne n’était connecté, la prochaine personne qui se connecte est interrogée : *Oui, à moi*, *Non, pas à moi* (ils restent pour la personne suivante) ou *Supprimer*.
- **Un texte ou un lien partagé** sans fichier (par exemple via *Partager* du navigateur) devient une **note** : un petit document texte avec le texte et le lien, consultable dans la recherche comme tout document. Le texte qui accompagne des fichiers (par exemple l’objet d’un mail) n’est pas rangé ; donnez plutôt un titre au document dans la boîte de dialogue.

**App de dépôt (*Partager › Docs intake*) :** le lien de dépôt personnel installé est une cible de partage à part – pratique en déplacement quand seul le port de dépôt est ouvert. Une courte boîte de dialogue nomme les fichiers : *Envoyer* les envoie dans votre espace personnel (dès qu’il y a une connexion ; ni étiquettes, ni espace), *Supprimer* les retire du téléphone ; fermer n’envoie rien – ils restent sous **Numérisations en attente**, pas encore envoyés, avec *Envoyer* et *Supprimer*. Un texte partagé y devient aussi une note.

**Sécurité :** seul un partage venant du menu de partage est accepté (pas le formulaire d’un autre site web), et la boîte de dialogue indique l’application d’où viennent les fichiers – ou qu’une application ou une page ne l’a pas dit ; n’envoyez que ce que vous venez de partager vous-même. Les fichiers que Docs n’accepterait pas (un type qu’il ne conserve pas, ou plus gros que sa limite) sont signalés dans la boîte de dialogue et jamais envoyés ; seul *Supprimer* est proposé pour eux. Un partage fait après votre déconnexion reste le vôtre : il n’est jamais proposé à la personne suivante qui se connecte sur ce téléphone.

### iPhone et iPad : votre propre raccourci

Apple n’admet pas les applications web dans le menu de partage (les applications web de Safari ne peuvent pas être une cible de partage). À la place, chaque personne crée une fois un **raccourci** dans l’app *Raccourcis* d’Apple – avec son propre lien de dépôt dedans ; c’est pourquoi il n’existe pas de raccourci tout fait à télécharger. Le lien est la clé de votre pile : ne partagez jamais le raccourci ni le lien.

Les noms des actions sont indiqués en français quand ils sont connus, sinon en anglais entre guillemets ; ils figurent aussi dans la recherche d’actions des *Raccourcis*.

**Ce que le raccourci envoie :** `POST` vers votre lien de dépôt `https://<adresse de dépôt>/i/<votre code>` (exactement le lien, sans ajout), corps de la requête *Formulaire* (multipart), champ `files` de type *Fichier*. Docs répond `{"accepted": 1, "errors": []}` ; un fichier non pris figure sous `errors` avec `status` et `message` (`202` = retenu en quarantaine, `409` = déjà rangé, `422` = refusé, par exemple un programme). Par requête au plus 20 fichiers et 100 Mo par fichier (réglable par l’administrateur : `DOCS_INTAKE_MAX_FILES`, `DOCS_MAX_UPLOAD_MB`), environ 30 requêtes par minute (`DOCS_INTAKE_PER_MINUTE`).

1. Dans Docs, ouvrez [Paramètres › Sources](/settings/sources) et copiez votre **lien de dépôt**. S’il n’y a pas de lien, l’administrateur n’a pas rendu public le port de dépôt (`DOCS_INTAKE_URL`, voir [Accessible de l’extérieur](/help/reach)).
2. Ouvrez l’app *Raccourcis*, onglet *Raccourcis*, touchez **+** (nouveau raccourci) et nommez-le « Envoyer à Docs ».
3. Touchez le **ⓘ** (détails) en bas et activez **« Afficher dans la feuille de partage »** ("Show in Share Sheet"). En haut, le raccourci commence alors par le bloc d’entrée ("Receive … input from Share Sheet") : touchez les types et ne laissez activés que **Images**, **PDF** et **Fichiers**. Pour le cas sans entrée ("If there's no input"), choisissez "Stop and Respond" (arrêter).
4. Ajoutez l’action **"Text"** et collez-y votre lien de dépôt, par exemple `https://in.example.com/i/AbCdEf…`.
5. Ajoutez l’action **"Repeat with Each"** (répéter avec chaque élément) et choisissez **"Shortcut Input"** (l’entrée du raccourci). Chaque fichier partagé part ainsi dans sa propre requête – un fichier ou plusieurs, cela marche pareil.
6. Dans la répétition, ajoutez **« Obtenir le contenu de l’URL »** ("Get Contents of URL") : comme URL, la variable **Text** (de l’étape 4). Touchez la flèche (afficher plus) : **méthode** *POST*, **corps de la requête** ("Request Body") *Formulaire* ("Form"), ajouter un champ › **Fichier** ("File"), clé `files`, valeur la variable **"Repeat Item"** (l’élément de la répétition).
7. Facultatif, après la répétition : **"Show Notification"** (afficher une notification) avec la variable **"Repeat Results"** (résultats de la répétition) – elle montre la réponse de Docs pour chaque fichier (`"accepted":1` = arrivé).
8. **Essai :** dans l’app *Fichiers*, partagez un petit PDF › *Envoyer à Docs*. La notification montre `"accepted":1`, et le document est sur votre [pile](/). La première fois, iOS demande si le raccourci peut joindre votre adresse de dépôt : autorisez-le.

- **Plusieurs fichiers à la fois :** sélectionnez-les, partagez une fois ; la répétition les envoie l’un après l’autre. Plus d’environ 30 fichiers en une minute : certains sont refusés avec « Too many requests » – partagez-les de nouveau une minute plus tard.
- **Sans connexion**, le raccourci échoue (« Obtenir le contenu de l’URL » signale une erreur) et **rien n’attend** – contrairement aux apps, un raccourci n’a pas de file d’attente. Partagez plus tard, ou ouvrez le lien de dépôt dans Safari : l’app de dépôt garde numérisations et fichiers sans réseau et les envoie plus tard.
- **Nouveau lien de dépôt** (sous [Paramètres › Sources](/settings/sources), par exemple parce que l’ancien a été divulgué) : l’ancien lien cesse aussitôt de fonctionner ; remplacez-le dans l’action *Text* du raccourci.
- **Photos :** iOS partage les photos HEIC telles quelles ; Docs les range. Un courrier pris avec l’appareil photo se partage au mieux en PDF (dans l’app *Fichiers* : *Scanner des documents*).

## Scanner central : boîte commune

Un administrateur marque un dossier source comme **boîte commune** dans [Paramètres › Sources](/settings/sources) (par exemple le dossier où écrit le scanner du bureau). Docs lit le **destinataire** dans le bloc d'adresse de chaque lettre et le compare aux personnes et entités connues, ainsi qu'aux graphies apprises auparavant.

- **Sûr** (un seul nom correspond clairement) : le document va directement dans l'espace de cette personne ou entité ; personne d'autre ne le voit.
- **Incertain :** il attend dans la **[boîte commune](/shared-inbox)**. Un clic sur *À …* l'attribue (avec annulation) ; Docs apprend comment ce destinataire est écrit dans le bloc d'adresse (par exemple « Familie S. ») – jamais les lignes de l'expéditeur – et, après deux attributions identiques, y envoie ces lettres de lui-même.
- **Mauvais destinataire :** sur le document, *Mauvais destinataire* le renvoie dans la boîte commune ; de telles lettres y attendent ensuite toujours.
- Qui voit la boîte commune se règle : **administrateurs seulement** (par défaut) ou **tous les membres**. Personne d'autre ne voit jamais ses documents.

## Numérisations par lots : feuilles de séparation

Imprimez la **feuille de séparation** sous [Paramètres › Classement › Papier](/settings/filing) (sept langues ; le code figure des deux côtés) et placez-la entre les documents dans le chargeur du scanner. Avec **Diviser aux feuilles de séparation** sur une source ([Paramètres › Sources](/settings/sources) ; désactivé par défaut, aussi pour les sources existantes), chaque suite de pages entre deux feuilles devient un document – avec l'entrée commune, chacun trouve son propre destinataire. Les feuilles sont retirées ; la numérisation par lots reste comme document source (classé) et est liée aux nouveaux documents. Une étiquette ASN sur la première page d'un document est lue dans son code QR.

- **Feuilles ASN** ([Paramètres › Classement › Papier](/settings/filing)) : des feuilles de séparation qui portent aussi un numéro – placée devant un document, une source avec *Diviser aux feuilles de séparation* activé (ou **Aux feuilles de séparation** dans la boîte de dialogue Pages) le sépare à cet endroit et lui donne cet ASN, sans étiquette à coller. Sans division, le document reçoit le numéro et la feuille y reste comme première(s) page(s). Chaque feuille porte son numéro des deux côtés ; imprimez en recto seul ou en recto verso, le verso vide d’une feuille imprimée d’un seul côté est retiré.
- **Retirer les pages vides** sur une source retire les pages sans texte et à l’image vide (les versos d’une numérisation recto verso) ; la numérisation elle-même reste inchangée comme document source. Une page vide au milieu d’une lettre peut aussi être retirée à la main sous **Pages**.

## Dossier de dépôt personnel

Avec **Dossiers de dépôt personnels** activé (administrateurs, [Paramètres › Sources](/settings/sources)), Docs crée `/consume/personal/<login>/` pour chaque personne active. Ce qui y arrive – par exemple depuis un profil de scanner « Scan pour Anna » – va dans l'espace personnel de cette personne ; les sous-dossiers deviennent des étiquettes (`Steuer/2026/beleg.pdf` reçoit *Steuer* et *2026*). Votre dossier est indiqué dans [Paramètres › Général](/settings). Les liens dans le dossier sont refusés, le chemin ne peut pas être choisi et le dossier d'une personne désactivée est ignoré.

## Comment Docs lit le destinataire

- Seul le **bloc d'adresse du destinataire** compte : les lignes juste au-dessus de sa ligne de code postal (la fenêtre d'adresse). L'en-tête de l'expéditeur, sa ligne d'adresse de retour et le texte de la lettre ne décident jamais.
- Un nom dans le texte (« votre médecin Bob Meier sera informé ») fait au plus de cette personne une candidate.
- Une façon d'écrire apprise ne décide seule qu'après **deux attributions identiques** ; avant, elle est la première suggestion. *Mauvais destinataire* la désapprend.
- Tout ce qui a été appris figure sous [Paramètres › Appris](/settings/learned) et peut y être supprimé.
- Si **tous les membres** voient la boîte commune, chacun peut y attribuer chaque document à n'importe qui, y compris à soi-même – ne choisissez cela que là où c'est acceptable.
- `DOCS_CONSUME_DISPLAY` (par exemple `\\nas\scan`) affiche les dossiers de dépôt personnels tels qu'on les connaît sur le réseau.

## Dépôt WebDAV

Un dossier pour les scanners qui ne connaissent que WebDAV, les applications de téléphone et les gestionnaires de fichiers : activez-le sous [Paramètres › Sources](/settings/sources) (*Créer un mot de passe d'application*) ; vous y trouvez l'adresse, votre nom d'utilisateur et le mot de passe d'application.

- **Windows :** Explorateur › Ce PC › *Connecter un lecteur réseau* › l'adresse (`https://…/dav/`, https uniquement). Windows copie des fichiers jusqu'à 50 Mo sauf si la limite de son service WebClient est relevée ; Microsoft ne développe plus ce client.
- **macOS :** Finder › Aller › *Se connecter au serveur* (⌘K) › l'adresse. **Linux :** Fichiers › *Autres emplacements* › `davs://…/dav/`. **Scanners et applications :** WebDAV avec l'adresse, le nom d'utilisateur et le mot de passe d'application.
- Chaque fichier copié passe par le dépôt normal vers votre espace personnel : vérifié, la quarantaine pour les fichiers suspects, lu ; les sous-dossiers deviennent des étiquettes, ou ce que disent les *Niveaux de dossier* (comme le script de dossier : `korrespondent,feld:Jahr`).
- Le dossier ne montre jamais votre archive : seulement les dossiers que vous avez créés et ce que vous avez copié dans les 10 dernières minutes et qui est encore sur la pile. Supprimer un tel fichier envoie le document à la corbeille ; rien ne peut être ouvert ni copié vers l'extérieur.
- **Nouveau mot de passe** met fin à l'ancien aussitôt ; *Désactiver* met fin au dossier. Après 10 mots de passe erronés, une adresse attend 10 minutes.
