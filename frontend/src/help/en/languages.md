# Languages

Docs speaks English, German, French, Spanish, Italian, Chinese and Japanese. Change the language under [Settings › General](/settings); without a choice Docs follows the browser.

**Colour scheme** (Settings › General, per browser): *Automatic* (the Werkbank look, light or dark like the system) or Werkbank, Solarized and SolidCraft, each light or dark – the same schemes as in the other apps of the Werkbank suite. **Look** *Contrast* darkens text and lines for sunlight and weak screens. **Icons**: *Automatic* (*Fine* with the Werkbank scheme, *Colour* with the others) or one of the suite's five styles: Fine, Accent, Grey, Colour, Solid.

**Colour** (per browser): *Subtle* (default) or *Colourful* – document types, tags, menu icons, tiles and headings in the colours of the chosen scheme, text keeps the text colour (more under [Statistics › More colour](/help/stats)).

## Text recognition languages

Tesseract, the built-in text recognition, reads **German and English**. More languages are optional: an administrator installs them under [Administration › Text recognition languages](/admin/ocr-languages) – French, Spanish, Italian, Chinese, Japanese and about 25 more, each 1–8 MB, downloaded from the official `tesseract-ocr/tessdata_fast` (version 4.1.0, checksum checked) – or names them in `.env` as `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`, then they are loaded at the start. German and English always stay.

Each document is read in **its** language: the language of its text layer if it has one, else the language of the person who brings it (for mail and folders: the country of the installation), plus English – only installed languages. If the first page turns out to be in another installed language, Docs reads it again with that one. Chinese and Japanese scans are recognised best when the person bringing them uses Docs in Chinese or Japanese. The status (ⓘ in the sidebar) shows the installed languages. `DOCS_OCR_LANGUAGES=deu+fra` fixes one list for every page instead.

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
