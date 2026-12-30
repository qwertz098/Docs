# Escanear con el móvil y el PC

En [Escanear](/scan) fotografías papel; Docs encuentra las esquinas, endereza y recorta. Puedes ajustar el marco con la lupa y elegir un filtro (color, grises, blanco y negro). Varias páginas forman un solo PDF. Docs elimina las sombras y alisa hojas dobladas u onduladas. Si el borde de la hoja no está claro, la página muestra **Revisar esquinas**: tócalo y mueve las esquinas si hace falta. Tu foto siempre se conserva. Con varias páginas, **Enderezar y seguir** lleva a la siguiente dudosa; con ‹ › las recorres todas. Todas las páginas reciben el mismo blanco. Si la hoja está cortada en el borde de la foto, o la foto está borrosa o demasiado oscura, Docs pide otra: **Repetir foto** sustituye solo esa página. También puedes dejarla; lo que falta queda en blanco. **Serie** es para muchas hojas: sostén la cámara encima; Docs dispara en cuanto una hoja está quieta y clara en la imagen y sigue trabajando en segundo plano. Todas las páginas forman un documento hasta que tocas **Documento siguiente**, que lo archiva. Solo avisa una página con un problema. En hojas dobladas el marco muestra el pliegue; los pequeños puntos blancos de los lados también se mueven, y un doble toque quita uno.

- **Hacer foto** abre la cámara del móvil (en vistas incrustadas, a veces la galería).
- **Cámara en directo** (en el PC) muestra la imagen de la cámara en la propia página y sigue abierta para varias páginas.
- **En el PC:** arrastra fotos al recuadro o usa la webcam.
- Sin conexión, los escaneos esperan en el dispositivo y se suben después. Si Docs rechaza alguno (demasiado grande, enlace ya no válido…), se queda con su motivo en **Escaneos en espera** en esta página: reintentar, guardar como PDF o eliminar.
- Las fotos originales se guardan junto al PDF; sus metadatos (EXIF), solo si así lo eliges.

## Código QR de un tique de caja

**Escanear código QR** en [Escanear](/scan) lee el código QR de un tique de caja: con la cámara si el navegador puede, si no, desde una imagen que elijas.

- **Un enlace a un tique digital:** Docs muestra la dirección (el host) y **Obtener tique**. Solo ese clic obtiene el tique: una solicitud al exterior, solo por https, nunca a una dirección de tu propia red (tampoco tras una redirección), 20 MB como máximo. Un PDF o una imagen llega a tu pila como una subida (con el enlace como origen); una página web se convierte en PDF si el administrador configuró la conversión a PDF (la página misma se guarda como original); si no, espera en cuarentena como cualquier archivo HTML.
- **El código TSE de un tique alemán** (KassenSichV, impreso en los tiques de papel): Docs lo lee sin ninguna solicitud: fecha y hora, importes brutos por tipo de IVA, total, efectivo o tarjeta y los números de la TSE. Un tique escaneado o subido con este código recibe fecha, total y el tipo *Tique de caja* como sugerencias encontradas; un valor que hayas puesto se mantiene. La firma del código no se comprueba.

## Compartir desde el móvil

### Android

Docs instalado (y la app de entrada instalada) aparecen en el menú de compartir de otras apps: galería, gestor de archivos, app de correo, visor de PDF. Funciona en **Chrome**, **Edge** y **Samsung Internet**: instala la app en ese navegador (*Instalar aplicación* o *Añadir a pantalla de inicio*) y ábrela una vez con conexión. **Firefox para Android no puede**: no admite aplicaciones web como destino de compartir (Web Share Target); para esto instala Docs con uno de los otros navegadores, aunque uses Firefox para lo demás.

Docs acepta todos los tipos de archivo que guarda: PDF, imágenes (también HEIC), archivos de Office y OpenDocument, texto, CSV, correos (`.eml`, `.msg`), ZIP y archivos CAD. Los programas y scripts no se ofrecen. Cada archivo se convierte en un documento propio y pasa las mismas comprobaciones que una subida (antivirus, sandbox, cuarentena). Docs lee por sí mismo el texto de PDF, imágenes, correos y archivos de Office; un PDF con contraseña espera a que lo abras una vez (ver [Buscar, filtrar, preguntar](/help/documents)).

**App completa (*Compartir › Docs*):**

- Los archivos compartidos se guardan primero en el móvil y luego Docs se abre con un breve diálogo: **título** (para un solo archivo), **etiquetas**, **espacio** (por defecto: la bandeja de tu espacio personal). *Enviar* envía con estos datos; *Enviar tal cual*, sin ellos. **Cerrar el diálogo (o *Más tarde*) no envía nada:** lo compartido se queda en **Escaneos en espera** como «Compartido – aún no enviado», con *Enviar* y *Eliminar*.
- **Sin conexión** (VPN apagada, sin red): lo compartido espera en **Escaneos en espera** en la página [Escanear](/scan) y se sube en cuanto Docs vuelve a estar accesible. No se pierde nada.
- **Sesión cerrada o caducada:** lo compartido también espera y se sube tras iniciar sesión, solo con la cuenta de la última persona que inició sesión en este móvil, nunca con otra. Si nadie había iniciado sesión, a la siguiente persona que lo haga se le pregunta si los archivos son suyos: *Sí, mío*, *No, no es mío* (se quedan para la siguiente persona) o *Eliminar*.
- **Un texto o un enlace compartido** sin archivo (por ejemplo con *Compartir* del navegador) se convierte en una **nota**: un pequeño documento de texto con el texto y el enlace, que se puede buscar como cualquier documento. El texto que acompaña a archivos (por ejemplo el asunto de un correo) no se guarda; pon un título al documento en el diálogo.

**App de entrada (*Compartir › Docs intake*):** el enlace de entrada personal instalado es un destino propio de compartir, útil fuera de casa cuando solo está abierto el puerto de entrada. Un breve diálogo nombra los archivos: *Enviar* los sube a tu espacio personal (en cuanto hay conexión; sin etiquetas ni espacio), *Eliminar* los quita del móvil; cerrar no envía nada: se quedan en **Escaneos en espera**, aún sin enviar, con *Enviar* y *Eliminar*. El texto compartido también se convierte en una nota.

**Seguridad:** solo se acepta lo que llega por el menú de compartir (no el formulario de otro sitio web), y el diálogo dice de qué aplicación vienen los archivos – o que una aplicación o página no lo dice; envía solo lo que acabas de compartir tú. Los archivos que Docs no aceptaría (un tipo que no guarda, o más grandes que su límite) se marcan en el diálogo y nunca se envían; para ellos solo se ofrece *Eliminar*. Lo que compartes tras cerrar sesión sigue siendo tuyo: nunca se ofrece a la siguiente persona que inicia sesión en este teléfono.

### iPhone y iPad: tu propio atajo

Apple no deja entrar a las aplicaciones web en el menú de compartir (las apps web de Safari no pueden ser destino de compartir). En su lugar, cada persona crea una vez un **atajo** en la app *Atajos* de Apple, con su propio enlace de entrada dentro; por eso no hay un atajo ya hecho para descargar. El enlace es la llave de tu bandeja: no compartas nunca el atajo ni el enlace.

Los nombres de las acciones van en español cuando se conocen y, si no, en inglés entre comillas; también se encuentran en la búsqueda de acciones de *Atajos*.

**Qué envía el atajo:** `POST` a tu enlace de entrada `https://<dirección de entrada>/i/<tu código>` (exactamente el enlace, sin añadidos), cuerpo de la solicitud *Formulario* (multipart), campo `files` de tipo *Archivo*. Docs responde `{"accepted": 1, "errors": []}`; un archivo no aceptado aparece en `errors` con `status` y `message` (`202` = retenido en cuarentena, `409` = ya guardado, `422` = rechazado, por ejemplo un programa). Por solicitud como máximo 20 archivos y 100 MB por archivo (lo ajusta el administrador: `DOCS_INTAKE_MAX_FILES`, `DOCS_MAX_UPLOAD_MB`), unas 30 solicitudes por minuto (`DOCS_INTAKE_PER_MINUTE`).

1. En Docs abre [Ajustes › Fuentes](/settings/sources) y copia tu **enlace de entrada**. Si no hay enlace, el administrador no ha hecho público el puerto de entrada (`DOCS_INTAKE_URL`, ver [Accesible desde fuera](/help/reach)).
2. Abre la app *Atajos*, pestaña *Atajos*, toca **+** (nuevo atajo) y llámalo «Enviar a Docs».
3. Toca la **ⓘ** (detalles) abajo y activa **«Mostrar en la hoja de compartir»** ("Show in Share Sheet"). Arriba el atajo empieza ahora con el bloque de entrada ("Receive … input from Share Sheet"): toca los tipos y deja activados solo **Imágenes**, **PDF** y **Archivos**. Para el caso sin entrada ("If there's no input") elige "Stop and Respond" (detener).
4. Añade la acción **"Text"** y pega tu enlace de entrada, por ejemplo `https://in.example.com/i/AbCdEf…`.
5. Añade la acción **"Repeat with Each"** (repetir con cada elemento) y elige **"Shortcut Input"** (la entrada del atajo). Así cada archivo compartido va en su propia solicitud: uno o muchos funcionan igual.
6. Dentro de la repetición añade **«Obtener contenido de URL»** ("Get Contents of URL"): como URL, la variable **Text** (del paso 4). Toca la flecha (mostrar más): **método** *POST*, **cuerpo de la solicitud** ("Request Body") *Formulario* ("Form"), añadir campo › **Archivo** ("File"), clave `files`, valor la variable **"Repeat Item"** (el elemento de la repetición).
7. Opcional, tras la repetición: **"Show Notification"** (mostrar notificación) con la variable **"Repeat Results"** (resultados de la repetición): muestra la respuesta de Docs para cada archivo (`"accepted":1` = llegó).
8. **Prueba:** en la app *Archivos* comparte un PDF pequeño › *Enviar a Docs*. La notificación muestra `"accepted":1` y el documento está en tu [bandeja](/). La primera vez iOS pregunta si el atajo puede conectarse a tu dirección de entrada: permítelo.

- **Varios archivos a la vez:** selecciónalos y comparte una vez; la repetición los envía uno tras otro. Más de unos 30 archivos en un minuto: algunos se rechazan con «Too many requests»; compártelos de nuevo un minuto después.
- **Sin conexión** el atajo falla («Obtener contenido de URL» da un error) y **nada queda en espera**: a diferencia de las apps, un atajo no tiene cola. Comparte más tarde o abre el enlace de entrada en Safari: la app de entrada guarda escaneos y archivos sin red y los envía después.
- **Nuevo enlace de entrada** (en [Ajustes › Fuentes](/settings/sources), por ejemplo porque el anterior se filtró): el enlace anterior deja de funcionar al instante; cámbialo en la acción *Text* del atajo.
- **Fotos:** iOS comparte las fotos HEIC tal cual; Docs las guarda. Una carta captada con la cámara se comparte mejor como PDF (en la app *Archivos*: *Escanear documentos*).

## Escáner central: bandeja común

Un administrador marca una carpeta de origen como **bandeja común** en [Ajustes › Fuentes](/settings/sources) (por ejemplo la carpeta donde escribe el escáner de la oficina). Docs lee el **destinatario** en el bloque de dirección de cada carta y lo compara con las personas y entidades que conoce y con las formas de escribirlo que ya aprendió.

- **Seguro** (un nombre encaja claramente y ningún otro): el documento va directamente al espacio de esa persona o entidad; nadie más lo ve.
- **Dudoso:** espera en la **[bandeja común](/shared-inbox)**. Un clic en *A …* lo asigna (con deshacer); Docs aprende cómo se escribe ese destinatario en el bloque de dirección (por ejemplo «Familie S.») –nunca las líneas del remitente– y, tras dos asignaciones iguales, envía esas cartas allí por sí mismo.
- **Destinatario equivocado:** en el documento, *Destinatario equivocado* lo devuelve a la bandeja común; después, esas cartas siempre esperan allí.
- Quién ve la bandeja común se ajusta: **solo administradores** (por defecto) o **todos los miembros**. Nadie más ve nunca sus documentos.

## Escaneos por lotes: hojas separadoras

Imprime la **hoja separadora** en [Ajustes › Clasificación › Papel](/settings/filing) (siete idiomas; ambas caras llevan el código) y colócala entre los documentos en el alimentador del escáner. Con **Dividir en hojas separadoras** en una fuente ([Ajustes › Fuentes](/settings/sources); desactivado por defecto, también en las fuentes existentes), cada serie de páginas entre dos hojas se convierte en un documento; con la bandeja compartida, cada uno encuentra su propio destinatario. Las hojas se quitan; el escaneo por lotes queda como documento fuente (archivado) y enlazado con los documentos nuevos. Una etiqueta ASN en la primera página de un documento se lee de su código QR.

- **Hojas ASN** ([Ajustes › Clasificación › Papel](/settings/filing)): hojas separadoras que además llevan un número; coloca una delante de un documento y una fuente con *Dividir en hojas separadoras* activado (o **En las hojas separadoras** en el diálogo Páginas) lo separa ahí y le da ese ASN, sin etiqueta que pegar. Sin dividir, el documento recibe el número y la hoja queda dentro como primera(s) página(s). Cada hoja lleva su número en ambas caras; imprime a una o a dos caras: el reverso vacío de una hoja impresa a una cara se omite.
- **Omitir páginas vacías** en una fuente quita las páginas sin texto y con la imagen vacía (los reversos de un escaneo dúplex); el escaneo en sí queda sin cambios como documento fuente. Una página vacía en medio de una carta también se puede omitir a mano en **Páginas**.

## Carpeta de entrega personal

Con **Carpetas de entrega personales** activado (administradores, [Ajustes › Fuentes](/settings/sources)) Docs crea `/consume/personal/<login>/` para cada persona activa. Lo que llega allí –por ejemplo desde un perfil del escáner «Escanear para Anna»– va al espacio personal de esa persona; las subcarpetas se convierten en etiquetas (`Steuer/2026/beleg.pdf` recibe *Steuer* y *2026*). Su carpeta se muestra en [Ajustes › General](/settings). Los enlaces en la carpeta se rechazan, la ruta no se puede elegir y la carpeta de una persona desactivada se ignora.

## Cómo lee Docs el destinatario

- Solo cuenta el **bloque de dirección del destinatario**: las líneas justo encima de su línea de código postal (la ventana de dirección). El membrete del remitente, su línea de remite y el texto de la carta nunca deciden.
- Un nombre en el texto («su médico Bob Meier será informado») convierte a esa persona como mucho en candidata.
- Una forma de escribir aprendida solo decide sola tras **dos asignaciones iguales**; antes es la primera sugerencia. *Destinatario equivocado* la desaprende.
- Todo lo aprendido aparece en [Ajustes › Aprendido](/settings/learned) y se puede eliminar allí.
- Si **todos los miembros** ven la bandeja común, cualquiera puede asignar allí cada documento a cualquiera, también a sí mismo; elíjalo solo donde eso esté bien.
- `DOCS_CONSUME_DISPLAY` (por ejemplo `\\nas\scan`) muestra las carpetas de entrega personales como se conocen en la red.

## Entrada por WebDAV

Una carpeta para escáneres que solo saben WebDAV, apps de teléfono y gestores de archivos: actívala en [Ajustes › Fuentes](/settings/sources) (*Crear una contraseña de aplicación*); allí están la dirección, tu usuario y la contraseña de aplicación.

- **Windows:** Explorador › Este equipo › *Conectar unidad de red* › la dirección (`https://…/dav/`, solo https). Windows copia archivos de hasta 50 MB salvo que se suba el límite de su servicio WebClient; Microsoft ya no desarrolla este cliente.
- **macOS:** Finder › Ir › *Conectarse al servidor* (⌘K) › la dirección. **Linux:** Archivos › *Otras ubicaciones* › `davs://…/dav/`. **Escáneres y apps:** WebDAV con la dirección, el usuario y la contraseña de aplicación.
- Cada archivo copiado pasa por la entrada normal a tu espacio personal: revisado, la cuarentena para los sospechosos, leído; las subcarpetas se convierten en etiquetas, o en lo que digan los *Niveles de carpeta* (como el script de carpetas: `korrespondent,feld:Jahr`).
- La carpeta nunca muestra tu archivo: solo las carpetas que creaste y lo que copiaste en los últimos 10 minutos y sigue en la pila. Borrar allí ese archivo lleva el documento a la papelera; no se puede abrir ni copiar nada hacia fuera.
- **Nueva contraseña** anula la anterior enseguida; *Desactivar* cierra la carpeta. Tras 10 contraseñas erróneas, una dirección espera 10 minutos.
