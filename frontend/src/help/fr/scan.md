# Numériser avec le téléphone et le PC

Sous [Numériser](/scan), vous photographiez le papier ; Docs trouve les coins, redresse et recadre. Vous pouvez ajuster le cadre avec la loupe et choisir un filtre (couleur, niveaux de gris, noir et blanc). Plusieurs pages forment un seul PDF.

- **Prendre une photo** ouvre l’appareil photo du téléphone (dans les vues intégrées, parfois la galerie).
- **Caméra en direct** affiche l’image de la caméra directement dans la page et reste ouverte pour plusieurs pages.
- **Sur le PC :** faites glisser des photos dans la zone ou utilisez la webcam.
- Sans connexion, les numérisations attendent sur l’appareil et sont envoyées plus tard. Si Docs en refuse une (trop grande, lien plus valable …), elle reste avec son motif sous **Numérisations en attente** sur cette page : réessayer, enregistrer en PDF ou supprimer.
- Les photos d’origine sont conservées à côté du PDF ; leurs métadonnées (EXIF) seulement si vous le choisissez.

## Scanner central : boîte commune

Un administrateur marque un dossier source comme **boîte commune** dans [Paramètres › Sources](/settings/sources) (par exemple le dossier où écrit le scanner du bureau). Docs lit le **destinataire** dans le bloc d'adresse de chaque lettre et le compare aux personnes et entités connues, ainsi qu'aux graphies apprises auparavant.

- **Sûr** (un seul nom correspond clairement) : le document va directement dans l'espace de cette personne ou entité ; personne d'autre ne le voit.
- **Incertain :** il attend dans la **[boîte commune](/shared-inbox)**. Un clic sur *À …* l'attribue (avec annulation) ; Docs apprend comment ce destinataire est écrit dans le bloc d'adresse (par exemple « Familie S. ») – jamais les lignes de l'expéditeur – et, après deux attributions identiques, y envoie ces lettres de lui-même.
- **Mauvais destinataire :** sur le document, *Mauvais destinataire* le renvoie dans la boîte commune ; de telles lettres y attendent ensuite toujours.
- Qui voit la boîte commune se règle : **administrateurs seulement** (par défaut) ou **tous les membres**. Personne d'autre ne voit jamais ses documents.

## Dossier de dépôt personnel

Avec **Dossiers de dépôt personnels** activé (administrateurs, [Paramètres › Sources](/settings/sources)), Docs crée `/consume/personal/<login>/` pour chaque personne active. Ce qui y arrive – par exemple depuis un profil de scanner « Scan pour Anna » – va dans l'espace personnel de cette personne ; les sous-dossiers deviennent des étiquettes (`Steuer/2026/beleg.pdf` reçoit *Steuer* et *2026*). Votre dossier est indiqué dans [Paramètres › Général](/settings). Les liens dans le dossier sont refusés, le chemin ne peut pas être choisi et le dossier d'une personne désactivée est ignoré.

## Comment Docs lit le destinataire

- Seul le **bloc d'adresse du destinataire** compte : les lignes juste au-dessus de sa ligne de code postal (la fenêtre d'adresse). L'en-tête de l'expéditeur, sa ligne d'adresse de retour et le texte de la lettre ne décident jamais.
- Un nom dans le texte (« votre médecin Bob Meier sera informé ») fait au plus de cette personne une candidate.
- Une façon d'écrire apprise ne décide seule qu'après **deux attributions identiques** ; avant, elle est la première suggestion. *Mauvais destinataire* la désapprend.
- Tout ce qui a été appris figure sous [Paramètres › Appris](/settings/learned) et peut y être supprimé.
- Si **tous les membres** voient la boîte commune, chacun peut y attribuer chaque document à n'importe qui, y compris à soi-même – ne choisissez cela que là où c'est acceptable.
- `DOCS_CONSUME_DISPLAY` (par exemple `\\nas\scan`) affiche les dossiers de dépôt personnels tels qu'on les connaît sur le réseau.
