# Aplicación de escritorio

La aplicación de escritorio para **Windows, Linux y macOS** muestra Docs en su propia ventana y añade lo que un navegador no puede: **carpetas vigiladas**, **Enviar a › Docs**, el **escáner** y un icono en el **área de notificación**. Funciona en uno de dos modos, elegido en el primer inicio:

- **Conectar con un servidor Docs:** Docs funciona en un servidor, un NAS o en tu empresa; la aplicación es un cliente. Elígelo si Docs ya está instalado en algún sitio o lo usan varias personas.
- **Solo este equipo:** la aplicación inicia su propio Docs en segundo plano: sin servidor, sin Docker, sin inicio de sesión. Los documentos se quedan en tu carpeta de usuario. Elígelo para probar Docs o si solo tú lo usas en este PC. Ver [Pasar a un servidor](/help/desktop#pasar-a-un-servidor).

![Los dos modos de la aplicación de escritorio: conectada a un servidor Docs o solo este equipo](/help/desktop-modes.png)

## Perfiles

Cada cuenta del equipo tiene sus propios ajustes. Si varias personas comparten una cuenta, añadid un **perfil** por persona: cada uno con su dirección de Docs, su propia conexión y sus propias carpetas vigiladas. Los perfiles se cambian en la ventana y en el área de notificación; un archivo de la carpeta de un perfil solo va al Docs de esa persona.

Los perfiles separan sesiones y carpetas, pero **no son una barrera de seguridad**: quien use esta cuenta del ordenador puede abrir todos los perfiles; donde importe, da a cada persona su propia cuenta. En macOS 14 y posteriores cada perfil tiene su propio almacén del navegador; en macOS anteriores todos comparten uno, así que cambiar de perfil cierra la sesión del otro en su ventana. **Quitar un perfil** borra sus archivos que aún esperan en la aplicación (Enviar a, escaneos aún no enviados) y su sesión en la ventana, y termina su clave en Docs – más tarde, en cuanto Docs esté accesible, si ahora no se puede.

## Conectar

En un perfil de servidor, la aplicación abre Docs; inicia sesión como siempre. Docs pregunta entonces **¿Conectar la aplicación de escritorio?** y muestra un código; la aplicación muestra el mismo. Tras **Conectar**, la aplicación recibe su propia clave: **solo puede dejar archivos en tu espacio personal** y preguntar cuáles de sus archivos tiene ya Docs, nada más (no busca; lee solo si permites *Archivo como unidad*, ver abajo). En [Ajustes](/settings) › *Aplicación de escritorio* ves tus aplicaciones conectadas y quitas una con **Desconectar**; *Cerrar sesión en todas partes* y el restablecimiento de la contraseña también las terminan. La clave se guarda en el llavero del sistema.

Con un servicio de inicio de sesión delante (Authelia), solo las rutas de subida de la aplicación lo atraviesan; Docs comprueba la clave por sí mismo. Con Authentik, añade `^/api/v1/device/(claim|me|upload|has-files|disconnect)$` y `^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$` como rutas sin autenticación.

Una clave que no se usa durante un año termina sola; cada subida la renueva. Los administradores ven allí las aplicaciones de escritorio de todas las personas y pueden desconectar cualquiera. Volver a conectar un perfil termina su clave antigua. Una dirección con `http://` fuera de este ordenador y de tu red doméstica solo se acepta tras una advertencia clara: documentos y clave cruzarían la red sin cifrar – usa `https://`.

## Carpetas vigiladas

Un perfil vigila tantas carpetas como quieras; propone `Documentos/Docs/<nombre>`, **Añadir carpeta…** añade más. Los archivos nuevos que contienen van a Docs. Cada carpeta tiene sus propios **ajustes**: etiquetas para cada archivo, un corresponsal, un tipo de documento, campos propios (`Nombre=Valor`) y los **niveles de subcarpetas**: vacío, cada nombre de subcarpeta se convierte en etiqueta; si no, como en el script de carpetas, p. ej. `korrespondent,feld:Jahr` convierte `Stadtwerke/2026/factura.pdf` en un documento del corresponsal *Stadtwerke* con el campo *Jahr* = 2026.

- **Dejar los archivos donde están** (lo predeterminado para una carpeta nueva): la aplicación recuerda la suma de comprobación (SHA-256) de cada archivo. Un archivo renombrado o copiado no se envía de nuevo; uno modificado en su sitio se convierte en una **nueva versión** de su documento (sus etiquetas y valores se mantienen).
- **Mover a una subcarpeta:** un archivo enviado pasa a **Gesendet** (o *Enviado*, en el idioma de ese momento), con sus subcarpetas; los rechazados pasan a **Docs-abgelehnt**. Una carpeta de una versión anterior de la aplicación sigue así.
- **Eliminar:** un archivo enviado se elimina; los rechazados pasan a **Docs-abgelehnt**.

**Excluir** admite patrones, uno por línea: `*` y `?` dentro de un nombre, `**` a través de carpetas; sin `/`, un patrón se aplica a nombres de archivos y carpetas (`Thumbs.db`, `Borradores`), con `/` a la ruta dentro de la carpeta (`Archivo/*.pdf`). Una carpeta nueva empieza con `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak` y `*.lnk`; las descargas parciales y los nombres que empiezan por un punto se omiten siempre.

Un archivo que aún se está escribiendo solo se toma cuando deja de cambiar. **Sin conexión**, los archivos simplemente esperan y se suben más tarde. El área de notificación pausa todas las carpetas vigiladas; los ajustes de una carpeta la desactivan sola. Cada carpeta muestra cuándo se comprobó por última vez, el último archivo enviado y qué falló; **Comprobar ahora** mira enseguida, también durante la pausa tras no responder Docs.

Antes de enviar, la aplicación pregunta a Docs cuáles de los archivos nuevos ya tiene –solo entre los documentos que puedes ver, solo por suma de comprobación– y los omite. Solo Docs mueve un archivo a **Docs-abgelehnt** (un tipo que no acepta, demasiado grande); un error de un proxy delante o una dirección equivocada deja el archivo esperando. Un archivo que no se puede leer (abierto por otro programa) se omite y se muestra; los demás siguen. Un archivo que cambió mientras se enviaba se queda y se vuelve a subir cuando está estable; un archivo que Docs ya tiene nunca se envía dos veces.

## Enviar a y Abrir con

- **Windows:** clic derecho en archivos › **Enviar a › Docs**, o *Abrir con › Docs*.
- **Linux:** *Abrir con › Docs* en el gestor de archivos.
- **Línea de comandos:** `docs-desktop --send archivo1.pdf archivo2.jpg`.

Los archivos van al perfil marcado *usado para «Enviar a» y el escáner*; los originales se quedan donde están.

## Escáner

- **Windows:** WIA, los escáneres de casi todos los fabricantes. Elige el escáner y escanea una o varias páginas (también desde el alimentador); se convierten en **un solo PDF**. No se ofrece TWAIN: WIA cubre los mismos aparatos.
- **Linux, macOS:** con el programa `scanimage` (paquete *sane-utils*, en macOS *sane-backends* de Homebrew), una página por clic. Sin él, el escaneo está desactivado.

Los PDF existentes nunca se modifican; un escaneo se convierte en un PDF nuevo sin volver a comprimir las imágenes.

## Archivo como unidad

En *Perfiles*, **Mostrar el archivo como unidad** muestra lo que puedes leer en Docs como carpetas en el Explorador (Windows) o el gestor de archivos (Linux): **Etiquetas**, **Corresponsales**, **Tipos**, **Años**. Una carpeta de etiqueta contiene sus documentos y, como subcarpetas, las etiquetas que tiene debajo y las que sus documentos llevan además: *Etiquetas › A › B* contiene los documentos con A y B, y así hasta el documento suelto. Un archivo se llama `<fecha> <título>.<extensión>`; las páginas web y los archivos de Office llegan como su PDF, todo lo demás como original.

- **Primero permitirlo:** la aplicación solo lee cuando lo permites en Docs en [Ajustes](/settings) › *Aplicación de escritorio* › **Archivo como unidad** (la aplicación abre esa página con **Permitir en Docs**). Puedes retirarlo allí en cualquier momento; la subida sigue funcionando. La unidad muestra exactamente lo que puedes leer en Docs.
- **Windows:** la unidad aparece como **Docs (<perfil>)** en el panel de navegación del Explorador, como OneDrive. Un archivo solo se carga al abrirlo (*solo en línea*); *Mantener siempre en este dispositivo* y *Liberar espacio* funcionan como siempre.
- **Linux:** la unidad se monta con FUSE en `~/Docs (<perfil>)` (se puede cambiar); un usuario normal necesita `fusermount3` (paquete *fuse3*).
- **Solo lectura:** borrar, renombrar y mover se rechazan; hazlo en Docs y la aplicación dice por qué. Los archivos que dejes en la carpeta **Eingang** de arriba se suben como los de la carpeta vigilada y luego salen de ella; en Windows, un archivo dejado en otro sitio se mueve a *Eingang*.
- Los cambios en Docs aparecen tras unos segundos (*Buscar cambios cada … segundos*, 30 por defecto, y cuando una ventana de la aplicación recibe el foco). macOS aún no es compatible: necesita un File Provider y una cuenta de desarrollador de Apple.

## Solo este equipo

Docs funciona en `http://127.0.0.1:<puerto>` y solo responde a este equipo. Las demás cuentas y programas del equipo no obtienen nada sin la clave que la aplicación guarda en tu llavero.

- **Puerto local:** 8765 por defecto (o el siguiente libre). Se cambia en la aplicación en *Este equipo*; si el puerto está ocupado al iniciar, la aplicación lo dice y ofrece uno libre.
- **Reconocimiento de texto:** alemán e inglés vienen con la aplicación en Windows; otros idiomas en [Administración](/admin/ocr-languages) › *Idiomas del reconocimiento de texto*. En Linux y macOS instala Tesseract (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **IA:** la aplicación no trae modelos de IA. Sugerencias, preguntas, reconocimiento de texto con IA de escaneos difíciles y búsqueda semántica usan un proveedor que eliges en [Administración › IA](/admin/ai) (Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio, por ejemplo un Ollama o LM Studio que ejecutas tú) o los agentes de tu suscripción. El contenido de los documentos solo va a un servicio externo cuando lo confirmas. Sin IA todo funciona con reglas y aprendizaje.
- **Herramientas de IA** en este equipo (Claude Code, Claude Desktop, otros clientes MCP): ver [IA](/help/ai).
- Registros: *Este equipo › Abrir registros*. Si Docs se detiene de forma inesperada, la aplicación lo vuelve a iniciar.
- **Archivos HTML** (por ejemplo correos o facturas guardados): la aplicación los convierte en PDF con la vista web del sistema – WebView2 en Windows, WebKit en macOS y Linux –, como Gotenberg en un servidor. De forma invisible, sin JavaScript y sin cargar nada de internet: las imágenes y fuentes externas faltan entonces en el PDF. *Este equipo* muestra **Vista HTML: activada**. Los archivos de Office se quedan aquí en el texto.

- **Seguridad:** la aplicación solo habla con su propio Docs – comprueba una prueba antes de entregar su clave o un archivo – y mantiene la carpeta de datos legible solo para tu cuenta. Un Docs que siguió en marcha tras un cierre inesperado de la aplicación se termina en el siguiente inicio; nunca trabajan dos con los mismos datos.

## Pasar a un servidor

No hay sincronización entre los dos modos. Para mudarte:

1. En el Docs de la aplicación: [Administración › Copia de seguridad](/admin/backup): crea un juego de copia.
2. Instala Docs en el servidor y restaura allí el juego de copia ([Copia de seguridad](/help/backup)).
3. En la aplicación: añade un perfil **Conectar con un servidor Docs** y después quita el perfil *Este equipo* (sus datos se quedan en tu carpeta de usuario hasta que los borres).

## Instalar

Los instaladores para Windows (`.exe`), Linux (`.deb`, `.rpm`; usan WebKitGTK y GTK del sistema, sin AppImage; Ubuntu 26.04 o una distribución con al menos glibc 2.43 y WebKitGTK 2.52: Debian 12/13 y Ubuntu 22.04/24.04 son demasiado antiguos) y macOS (`.dmg`, solo Apple silicon, no los Mac con Intel) están en la página de versiones. Aún no están firmados: Windows SmartScreen pregunta una vez (*Más información › Ejecutar de todas formas*); en macOS abre la aplicación la primera vez con clic derecho › **Abrir** (o *Ajustes del Sistema › Privacidad y seguridad › Abrir igualmente*).

## Actualizaciones

La aplicación busca una nueva versión al iniciar y una vez al día (*Acerca de › Buscar actualizaciones*, activado por defecto; **Buscar ahora** busca de inmediato). Solo la consulta del número de versión más reciente va a GitHub: ni documentos, ni ajustes, ni identificadores. Si hay una, el área de notificación y la ventana muestran **Actualización a <versión> disponible**.

En Windows y macOS, **Instalar y reiniciar** la instala con un clic: la aplicación descarga la actualización, comprueba su firma, detiene *Solo este equipo* de forma ordenada, instala y se reinicia. Nunca se instala nada sin tu clic. Antes de cambiar la base de datos, Docs crea por sí mismo un conjunto de copia de seguridad en el siguiente inicio. En Linux y en una compilación sin firma, la aplicación solo muestra **Nueva versión <versión>** con un enlace a la página de la versión; descarga allí el nuevo paquete o instalador.

Si tu servidor Docs espera una aplicación más reciente, el perfil muestra **El servidor espera al menos la versión <versión>** con la misma acción.

## Para administradores: predefinir un servidor

Para una distribución se puede predefinir la dirección de Docs, con `docs-desktop --server https://docs.example.com` o un archivo `docs-desktop.json`:

```json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
```

- **Windows:** coloca el archivo junto al `.exe` de instalación; el instalador lo copia a la carpeta de instalación, junto a `docs-desktop.exe`.
- **macOS:** junto a `Docs.app` o como `/Library/Application Support/Docs/docs-desktop.json`.
- **Linux:** `/etc/docs-desktop.json` (o junto al programa).

En el primer inicio sin perfil, la aplicación crea entonces el perfil de servidor y pasa directamente al código para conectar; nunca cambia los perfiles existentes. `label` da nombre al perfil (vacío: nombre del equipo y de la cuenta), `local_allowed: false` oculta *Solo este equipo*. Una dirección `http://` en internet pregunta primero, como al escribirla.
