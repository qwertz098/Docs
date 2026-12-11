# Idiomas

Docs habla inglés, alemán, francés, español, italiano, chino y japonés. Cambia el idioma en [Ajustes › General](/settings); si no eliges ninguno, Docs sigue el del navegador.

## Añadir un idioma

Cada idioma es un archivo con todos los textos y una carpeta con la ayuda:

- `frontend/src/locales/<code>.json`: copia `en.json`, traduce los valores y deja las claves. Los textos que falten se muestran en inglés.
- `frontend/src/help/<code>/<topic>.md`: un archivo por tema de ayuda; la primera línea `# Title` es el título. Los temas que falten se muestran en inglés.
- `npm run check-i18n` comprueba claves, marcadores y formas de plural; `--strict` también falla si faltan textos.

El nuevo idioma aparece solo en el menú y únicamente se carga cuando alguien lo elige.

## Marcadores y plurales

- `{0}`, `{1}` los rellena el programa y deben mantenerse.
- Los plurales siguen las reglas del idioma: `{0, plural, one {# page} other {# pages}}`. Los idiomas con más formas añaden `few`, `many`…; los idiomas sin plural (chino, japonés) solo necesitan `other`. `#` es el número.
- El navegador da formato a fechas, importes y tamaños según el idioma: no hay nada que traducir.
