# Idiomas

Docs habla inglés, alemán, francés, español, italiano, chino y japonés. Cambia el idioma en [Ajustes › General](/settings); si no eliges ninguno, Docs sigue el del navegador.

**Esquema de colores** (Ajustes › General, por navegador): *Automático* (el aspecto Werkbank, claro u oscuro como el sistema) o Werkbank, Solarized y SolidCraft, cada uno claro u oscuro – los mismos esquemas que en las demás aplicaciones de la suite Werkbank. **Aspecto** *Contraste* oscurece el texto y las líneas para la luz del sol y las pantallas débiles. **Iconos**: *Automático* (*Fino* con el esquema Werkbank, *Color* con los demás) o uno de los cinco estilos de la suite: Fino, Acento, Gris, Color, Relleno.

**Color** (por navegador): *Discreto* (predeterminado) o *Colorido*: tipos de documento, etiquetas, iconos del menú, mosaicos y títulos en los colores del esquema elegido; el texto mantiene su color (más en [Estadísticas › Más color](/help/stats)).

## Idiomas del reconocimiento de texto

Tesseract, el reconocimiento de texto integrado, lee **alemán e inglés**. Los demás idiomas son opcionales: un administrador los instala en [Administración › Idiomas del reconocimiento de texto](/admin/ocr-languages) –francés, español, italiano, chino, japonés y unos 25 más, de 1 a 8 MB cada uno, descargados del repositorio oficial `tesseract-ocr/tessdata_fast` (versión 4.1.0, suma de comprobación verificada)– o los indica en `.env` como `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; entonces se cargan al arrancar. El alemán y el inglés siempre se quedan.

Cada documento se lee en **su** idioma: el de su capa de texto si la tiene; si no, el de la persona que lo trae (para correo y carpetas: el país de la instalación), más inglés, siempre que estén instalados. Si la primera página resulta estar en otro idioma instalado, Docs la vuelve a leer con ese. Los escaneos en chino y japonés se reconocen mejor cuando la persona que los trae usa Docs en chino o japonés. El estado (ⓘ en la barra lateral) muestra los idiomas instalados. `DOCS_OCR_LANGUAGES=deu+fra` fija en su lugar una lista para todas las páginas.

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
