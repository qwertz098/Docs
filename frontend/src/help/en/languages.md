# Languages

Docs speaks English, German, French, Spanish, Italian, Chinese and Japanese. Change the language under [Settings › General](/settings); without a choice Docs follows the browser.

## Adding a language

Every language is one file with all texts and one folder with the help:

- `frontend/src/locales/<code>.json` – copy `en.json`, translate the values, keep the keys. Missing texts are shown in English.
- `frontend/src/help/<code>/<topic>.md` – one file per help topic, the first line `# Title` is the title. Missing topics are shown in English.
- `npm run check-i18n` checks keys, placeholders and plural forms; `--strict` also fails on missing texts.

The new language appears in the menu by itself and is loaded only when someone chooses it.

## Placeholders and plurals

- `{0}`, `{1}` are filled in by the program and must stay.
- Plurals follow the rules of the language: `{0, plural, one {# page} other {# pages}}`. Languages with more forms add `few`, `many` …; languages without plural (Chinese, Japanese) only need `other`. `#` is the number.
- Dates, amounts and sizes are formatted by the browser for the language – nothing to translate.
