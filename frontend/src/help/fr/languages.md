# Langues

Docs parle anglais, allemand, français, espagnol, italien, chinois et japonais. Changez la langue sous [Paramètres › Général](/settings) ; sans choix, Docs suit le navigateur.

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
