# Aplicación de escritorio

La aplicación de escritorio para **Windows, Linux y macOS** muestra Docs en su propia ventana y añade lo que un navegador no puede: una **carpeta vigilada**, **Enviar a › Docs**, el **escáner** y un icono en el **área de notificación**. Funciona en uno de dos modos, elegido en el primer inicio:

- **Conectar con un servidor Docs:** Docs funciona en un servidor, un NAS o en tu empresa; la aplicación es un cliente. Elígelo si Docs ya está instalado en algún sitio o lo usan varias personas.
- **Solo este equipo:** la aplicación inicia su propio Docs en segundo plano: sin servidor, sin Docker, sin inicio de sesión. Los documentos se quedan en tu carpeta de usuario. Elígelo para probar Docs o si solo tú lo usas en este PC. Ver [Pasar a un servidor](/help/desktop#pasar-a-un-servidor).

![Los dos modos de la aplicación de escritorio: conectada a un servidor Docs o solo este equipo](/help/desktop-modes.png)

## Perfiles

Cada cuenta del equipo tiene sus propios ajustes. Si varias personas comparten una cuenta, añadid un **perfil** por persona: cada uno con su dirección de Docs, su propia conexión y su propia carpeta vigilada. Los perfiles se cambian en la ventana y en el área de notificación; un archivo de la carpeta de un perfil solo va al Docs de esa persona.

## Conectar

En un perfil de servidor, la aplicación abre Docs; inicia sesión como siempre. Docs pregunta entonces **¿Conectar la aplicación de escritorio?** y muestra un código; la aplicación muestra el mismo. Tras **Conectar**, la aplicación recibe su propia clave: **solo puede dejar archivos en tu espacio personal**, nada más (ni leer ni buscar). En [Ajustes](/settings) › *Aplicación de escritorio* ves tus aplicaciones conectadas y quitas una con **Desconectar**; *Cerrar sesión en todas partes* y el restablecimiento de la contraseña también las terminan. La clave se guarda en el llavero del sistema.

Con un servicio de inicio de sesión delante (Authelia), solo las rutas de subida de la aplicación lo atraviesan; Docs comprueba la clave por sí mismo. Con Authentik, añade `^/api/v1/device/(claim|me|upload|disconnect)$` como rutas sin autenticación.

## Carpeta vigilada

Cada perfil propone `Documentos/Docs/<nombre>`; puedes elegir otra. Los archivos nuevos van a Docs, **las subcarpetas se convierten en etiquetas**. Después un archivo pasa a la subcarpeta **Enviado** (en el idioma del momento de crearla); los rechazados a **Docs-abgelehnt**. Un archivo que aún se está escribiendo solo se toma cuando deja de cambiar. **Sin conexión**, los archivos simplemente esperan y se suben más tarde. El área de notificación pausa las carpetas vigiladas.

## Enviar a y Abrir con

- **Windows:** clic derecho en archivos › **Enviar a › Docs**, o *Abrir con › Docs*.
- **Linux:** *Abrir con › Docs* en el gestor de archivos.
- **Línea de comandos:** `docs-desktop --send archivo1.pdf archivo2.jpg`.

Los archivos van al perfil marcado *usado para «Enviar a» y el escáner*; los originales se quedan donde están.

## Escáner

- **Windows:** WIA, los escáneres de casi todos los fabricantes. Elige el escáner y escanea una o varias páginas (también desde el alimentador); se convierten en **un solo PDF**. No se ofrece TWAIN: WIA cubre los mismos aparatos.
- **Linux, macOS:** con el programa `scanimage` (paquete *sane-utils*, en macOS *sane-backends* de Homebrew), una página por clic. Sin él, el escaneo está desactivado.

Los PDF existentes nunca se modifican; un escaneo se convierte en un PDF nuevo sin volver a comprimir las imágenes.

## Solo este equipo

Docs funciona en `http://127.0.0.1:<puerto>` y solo responde a este equipo. Las demás cuentas y programas del equipo no obtienen nada sin la clave que la aplicación guarda en tu llavero.

- **Puerto local:** 8765 por defecto (o el siguiente libre). Se cambia en la aplicación en *Este equipo*; si el puerto está ocupado al iniciar, la aplicación lo dice y ofrece uno libre.
- **Reconocimiento de texto:** alemán e inglés vienen con la aplicación en Windows; otros idiomas en [Ajustes](/settings/ocr-languages) › Administración › *Idiomas del reconocimiento de texto*. En Linux y macOS instala Tesseract (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **IA:** la aplicación no trae modelos de IA. Sugerencias, preguntas, reconocimiento de texto con IA de escaneos difíciles y búsqueda semántica usan un proveedor que eliges en [Ajustes › IA](/settings/ai) (Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio, por ejemplo un Ollama o LM Studio que ejecutas tú) o los agentes de tu suscripción. El contenido de los documentos solo va a un servicio externo cuando lo confirmas. Sin IA todo funciona con reglas y aprendizaje.
- **Herramientas de IA** en este equipo (Claude Code, Claude Desktop, otros clientes MCP): ver [IA](/help/ai).
- Registros: *Este equipo › Abrir registros*. Si Docs se detiene de forma inesperada, la aplicación lo vuelve a iniciar.

## Pasar a un servidor

No hay sincronización entre los dos modos. Para mudarte:

1. En el Docs de la aplicación: [Ajustes › Copia de seguridad](/settings/backup): crea un juego de copia.
2. Instala Docs en el servidor y restaura allí el juego de copia ([Copia de seguridad](/help/backup)).
3. En la aplicación: añade un perfil **Conectar con un servidor Docs** y después quita el perfil *Este equipo* (sus datos se quedan en tu carpeta de usuario hasta que los borres).

## Instalar

Los instaladores para Windows (`.exe`), Linux (`.deb`, `.rpm`, AppImage) y macOS (`.dmg`, Apple silicon e Intel) están en la página de versiones. Aún no están firmados: Windows SmartScreen pregunta una vez (*Más información › Ejecutar de todas formas*); en macOS abre la aplicación la primera vez con clic derecho › **Abrir** (o *Ajustes del Sistema › Privacidad y seguridad › Abrir igualmente*).
