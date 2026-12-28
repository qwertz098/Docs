# Langues

Docs parle anglais, allemand, français, espagnol, italien, chinois et japonais. Changez la langue sous [Paramètres › Général](/settings) ; sans choix, Docs suit le navigateur.

**Jeu de couleurs** (Paramètres › Général, par navigateur) : *Automatique* (l’apparence Werkbank, claire ou sombre comme le système) ou Werkbank, Solarized et SolidCraft, chacun clair ou sombre – les mêmes jeux que dans les autres applications de la suite Werkbank. **Apparence** *Contraste* fonce le texte et les lignes pour le plein soleil et les écrans faibles. **Icônes** : *Automatique* (*Fin* avec le jeu Werkbank, *Couleur* avec les autres) ou l’un des cinq styles de la suite : Fin, Accent, Gris, Couleur, Plein.

**Couleur** (par navigateur) : *Discret* (par défaut) ou *Coloré* – types de documents, étiquettes, icônes du menu, tuiles et titres aux couleurs du jeu choisi, le texte garde sa couleur (plus sous [Statistiques › Plus de couleur](/help/stats)).

## Langues de la reconnaissance de texte

Tesseract, la reconnaissance de texte intégrée, lit **l’allemand et l’anglais**. D’autres langues sont facultatives : un administrateur les installe dans [Administration › Langues de la reconnaissance de texte](/admin/ocr-languages) – français, espagnol, italien, chinois, japonais et environ 25 autres, de 1 à 8 Mo chacune, téléchargées depuis le dépôt officiel `tesseract-ocr/tessdata_fast` (version 4.1.0, somme de contrôle vérifiée) – ou les indique dans `.env` sous la forme `DOCS_OCR_LANGS=fra spa ita chi_sim jpn` ; elles sont alors chargées au démarrage. L’allemand et l’anglais restent toujours.

Chaque document est lu dans **sa** langue : celle de sa couche texte s’il en a une, sinon celle de la personne qui l’apporte (pour les e-mails et les dossiers : le pays de l’installation), plus l’anglais – uniquement des langues installées. Si la première page s’avère être dans une autre langue installée, Docs la relit avec celle-ci. Les numérisations chinoises et japonaises sont le mieux reconnues lorsque la personne qui les apporte utilise Docs en chinois ou en japonais. L’état (ⓘ dans la barre latérale) affiche les langues installées. `DOCS_OCR_LANGUAGES=deu+fra` fixe à la place une liste pour chaque page.

## Ajouter une langue

Chaque langue est un fichier avec tous les textes et un dossier avec l’aide :

- `frontend/src/locales/<code>.json` – copiez `en.json`, traduisez les valeurs, gardez les clés. Les textes manquants s’affichent en anglais.
- `frontend/src/help/<code>/<topic>.md` – un fichier par sujet d’aide, la première ligne `# Title` est le titre. Les sujets manquants s’affichent en anglais.
- `npm run check-i18n` vérifie les clés, les variables et les formes du pluriel ; `--strict` échoue aussi sur les textes manquants.

La nouvelle langue apparaît d’elle-même dans le menu et n’est chargée que lorsque quelqu’un la choisit.

## Variables et pluriels

- `{0}`, `{1}` sont remplis par le programme et doivent rester.
- Les pluriels suivent les règles de la langue : `{0, plural, one {# page} other {# pages}}`. Les langues qui ont plus de formes ajoutent `few`, `many` … ; les langues sans pluriel (chinois, japonais) n’ont besoin que de `other`. `#` est le nombre.
- Les dates, montants et tailles sont mis en forme par le navigateur selon la langue – rien à traduire.
