# Correo a Docs, enlace de entrada

**Direcciones de entrada de correo:** envía documentos a `tag1+tag2+name@docs.example.com`. Las partes se convierten en etiquetas (se reconocen errores de escritura), la última parte puede ser una persona y una parte también puede ser un espacio (por ejemplo hogar). Las palabras desconocidas solo se sugieren.

- Solo se aceptan los remitentes registrados para ti.
- **La comprobación del remitente es sencilla:** Docs compara solo la dirección del remitente escrita en el correo (From), sin SPF ni DKIM. Esa dirección es fácil de falsificar: quien conozca tu dirección de Docs y uno de tus remitentes permitidos puede dejar documentos en tu bandeja. Llegan como documentos sin comprobar y nunca cambian los existentes, pero revisa el correo inesperado antes de actuar (pagar una factura, por ejemplo) y no compartas la dirección. Un buzón general por IMAP añade los filtros de spam y suplantación de tu proveedor de correo.
- **Persona desconocida** en la dirección (incluso teniendo en cuenta las erratas): si el remitente pertenece a una sola persona, el correo va a ella; en un Docs de una sola persona, a esa persona; si no, se rechaza y se registra: nunca acaba en manos de otra persona.
- Dos formas: un buzón general (catch-all) por IMAP, sin puerto abierto, o el receptor de correo propio de Docs (perfil de Compose *mx*, puerto 25).

**Enlace de entrada:** tu enlace personal abre la **app de entrada**: escanear con enderezado y subir, nada más. Ideal fuera de casa cuando solo está abierto el puerto de entrada; no necesita inicio de sesión, el código personal del enlace es la llave, así que no compartas el enlace. En el móvil elige «Añadir a pantalla de inicio». Una vez abierto con conexión, el enlace también se abre sin red; los escaneos esperan entonces en el móvil. **Nuevo enlace** en [Ajustes › Fuentes](/settings/sources) crea otro: el anterior deja de funcionar al instante.

## Buzones y carpetas

- **Buzones** (IMAP): cada persona añade los suyos en [Ajustes › Fuentes](/settings/sources). Cifrado SSL/TLS (puerto 993) o STARTTLS (143); *Ninguno* solo en la red de casa, porque la contraseña viaja entonces legible. Docs abre solo la carpeta indicada y, si quieres, marca con una etiqueta los correos recogidos.
- **Un buzón por carpeta de correo, con sus propias etiquetas:** para el correo enviado añade un segundo buzón con la carpeta `Sent` (`Enviados`, `Sent Items` – según el proveedor). *Etiquetas* da a cada documento de un buzón etiquetas fijas, por ejemplo `saliente` para Enviados y `entrante` para la bandeja de entrada; los flujos de trabajo también pueden preguntar por el buzón (*Buzón es Enviados*).
- **Carpetas** (administradores): una carpeta compartida del escáner montada en el contenedor (por ejemplo `/consume`) o una carpeta en la nube por WebDAV. Los archivos nuevos llegan a la bandeja; después Docs los conserva, los mueve o los borra, según lo configurado.
- Si cambian la dirección o el usuario de un buzón o una carpeta, vuelve a introducir la contraseña: nunca va a otro servidor sin preguntar.

## Microsoft 365 (OneDrive, SharePoint)

Los administradores pueden tomar documentos de una carpeta de OneDrive (personal, del trabajo o del centro educativo) o de una biblioteca de documentos de SharePoint, como de una carpeta compartida del escáner. Docs habla con Microsoft Graph mediante **tu propio registro de aplicación**: no hay ninguna aplicación de Docs en Microsoft ni secreto:

1. En el centro de administración de Microsoft Entra (o en portal.azure.com) › **Registros de aplicaciones** › **Nuevo registro**: un nombre como *Docs*, tipos de cuenta «cualquier directorio organizativo y cuentas personales de Microsoft» (o solo tu organización). No hace falta dirección de redirección.
2. **Autenticación** › **Permitir flujos de clientes públicos**: *Sí*.
3. **Permisos de API** › Microsoft Graph › delegados: `Files.ReadWrite.All` (o `Files.Read.All` si Docs solo debe dejar los archivos), `User.Read`, `offline_access`. Con una cuenta del trabajo puede que tu administrador tenga que dar su consentimiento.
4. Copia el **Id. de aplicación (cliente)** y, en cuentas del trabajo, el **Id. de directorio (inquilino)** o tu dominio.

Después, en [Ajustes › Fuentes](/settings/sources) › **Nueva carpeta de origen** › *Microsoft 365*: introduce el id. de cliente y el inquilino (`common` para ambos tipos de cuenta, `consumers` para un OneDrive personal, `organizations` o tu inquilino para el trabajo), guarda, **Iniciar sesión**: Docs muestra un código y la página de Microsoft; inicia sesión allí con la cuenta cuyos archivos debe tomar Docs, y Docs lo nota por sí solo. **Elegir carpeta**: elige la unidad y la carpeta, o pega la dirección de una biblioteca o carpeta de SharePoint.

- Docs solo pide a Microsoft los **cambios** (consultas delta), con el intervalo que fijes; la primera ejecución toma lo que ya está en la carpeta.
- Después, cada archivo se **conserva** (se recuerda), se **mueve** a la subcarpeta `Docs-abgelegt` o se **borra** (papelera de OneDrive), como con las carpetas. Los archivos rechazados van a `Docs-abgelehnt`. Los nombres de las subcarpetas se convierten en etiquetas.
- Cada archivo pasa por las mismas comprobaciones, sandbox y cuarentena que una subida; los archivos por encima del límite de subida se rechazan sin descargarlos.
- **Solo tus propios archivos:** Docs trae tus archivos de tu propia nube a Docs. Ningún contenido de documentos ni dato de contacto va a Microsoft; Docs solo llega a las direcciones de inicio de sesión, Graph y descarga de Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).
- El inicio de sesión se guarda como token cifrado, como una contraseña. Un nuevo id. de cliente o inquilino, o pasar de *conservar* a *mover*/*borrar* (requiere más derechos), pide iniciar sesión de nuevo; **Cerrar sesión** lo olvida.
- Valores por defecto para orígenes nuevos en `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` para las nubes del gobierno de EE. UU. o de China.

## Correo de Outlook (Microsoft 365)

Cada persona puede añadir su **propio buzón de Outlook** (Microsoft 365, Outlook.com) en [Ajustes › Fuentes](/settings/sources) › **Outlook (Microsoft 365)**, como un buzón IMAP pero con un código en lugar de una contraseña. Usa el mismo registro de aplicación que arriba; añade el permiso delegado `Mail.Read` (solo conservar) o `Mail.ReadWrite` (mover, marcar como leído o asignar una categoría).

- **Iniciar sesión** y luego **Elegir carpeta**: la carpeta de correo que lee Docs (por ejemplo la bandeja de entrada o una carpeta *Rechnungen*). Tras la primera ejecución, Docs solo pide los correos nuevos y modificados.
- Cada correo sigue las mismas reglas que el correo a Docs: remitentes permitidos, `@nombre` y `#etiqueta` en el asunto o las primeras líneas cuando reenvías desde tu propia dirección, la bandeja común y una nota en el correo cuando se rechazó un adjunto.
- **Las categorías se convierten en etiquetas**; en *Categorías → etiquetas* las renombras (`Rechnung = Factura`) o las ignoras (`Privat =`). Un correo marcado recibe *pendiente*. *Solo correos con la categoría* toma solo los que marques, por ejemplo con `Docs`.
- **Después:** conservar, mover a una subcarpeta (`Docs-abgelegt`), marcar como leído o asignar una categoría (`Docs`). Un correo que Docs ya tiene se reconoce y no se vuelve a descargar.
- **Solo tu propio correo:** Docs trae tu correo de tu propia cuenta de Microsoft a Docs; nada de Docs va a Microsoft.

## Direcciones de la red de casa

Los buzones, carpetas en la nube, webhooks, ntfy e importaciones llegan a direcciones de internet. Las direcciones de la red de casa (NAS, servidor de correo propio) siguen cerradas hasta que un administrador las añade en [Ajustes › Fuentes](/settings/sources) › **Direcciones de la red de casa**: nombres de host, direcciones o redes enteras, separados por comas (por ejemplo `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` en `.env` completa la lista.

## Direcciones propias y remitentes permitidos

En [Ajustes › Fuentes](/settings/sources) cada persona mantiene dos listas (los administradores pueden editar las de todos):

- **Direcciones de correo propias**: las direcciones desde las que escribe (por ejemplo `anna@example.net`, `anna.schmidt@example.org`). Cada una pertenece a una sola persona. Una nueva solo cuenta cuando está confirmada: Docs le envía un enlace (si el envío de correo está configurado; ábralo con la sesión iniciada); si no, la confirma un administrador. El correo de su cuenta siempre es suyo. Hasta entonces aparece como *aún sin confirmar*; Docs nunca dice de quién es una dirección. Indican a Docs quién reenvía un correo.
- **Remitentes permitidos**: otros cuyos correos pueden llegar para usted, como `rechnung@stadtwerke.de` o un dominio entero `@stadtwerke.de`. Varias personas pueden indicar el mismo remitente.

## Dirección de la bandeja común

Los correos a `eingang@docs.example.com` (o `inbox@…`; los administradores fijan los nombres) van a la [bandeja común](/help/scan): la carta adjunta decide el destinatario, como con el escáner central; lo seguro va directo al destinatario, lo dudoso espera. Solo se aceptan remitentes registrados.

## Reenviar con @nombre y #etiqueta

Cuando reenvía un correo desde una de **sus direcciones propias**, escriba `@nombre` y `#etiqueta` en el **asunto** o en las **primeras líneas** del correo (encima de la parte reenviada):

- Asunto `Fwd: Stromrechnung @kristian #steuer`: va al espacio de Kristian con la etiqueta *Steuer*.
- `@haushalt`: a la entidad Hogar; `#auto #versicherung`: dos etiquetas.

`@nombre` es un usuario, un nombre o una entidad (se perdonan pequeñas erratas) y solo vale para un espacio en el que pueda **escribir** (el suyo, una entidad en la que escribe o un espacio personal que alguien le abrió a usted o a su grupo). Dudoso, desconocido o no permitido: el `@nombre` no decide nada; el correo va a la persona de la dirección, con una nota en el documento; solo un correo enviado a la dirección de la bandeja común espera allí. Nunca llega a la persona equivocada. Las marcas de otros remitentes se ignoran. Docs quita las marcas del título y de la nota. Funcionan en cualquier dirección, también en un buzón normal leído por IMAP o desde Outlook (allí `#etiqueta` sola etiqueta el correo en el espacio del buzón, y un `@nombre` rechazado lo deja allí).

- **GMX / WEB.DE:** *Weiterleiten*, añada `@nombre #etiqueta` al final del asunto y envíelo a su dirección de Docs.
- **Gmail:** *Reenviar*, escriba `@nombre #etiqueta` en la primera línea encima de «---------- Forwarded message ---------».
- **Outlook / Apple Mail / Thunderbird:** igual, en el asunto o en la primera línea.

**Rellenar campos:** `#Nombre=Valor` rellena un campo propio del espacio (sin importar mayúsculas), p. ej. `#Proyecto="Norte nuevo"` (un valor con espacios entre comillas, también “…”), `#Año=2026`, `#Vence=31.12.2026`; `#correspondent=…` y `#type=…` (o `#korrespondent`, `#dokumentart`) fijan el remitente y el tipo de documento. Como `#etiqueta`, vale para el correo y sus adjuntos. Lo que no encaja (no existe el campo, un valor que el campo no admite) no se aplica, y una nota en el documento lo indica. Una opción nueva de un campo de selección solo se añade para administradores (o la única persona). La dirección `etiqueta+nombre@…` solo pone etiquetas.

## Guardar el correo en sí (#mail)

Un buzón guarda por defecto solo los **adjuntos**; el texto del correo pasa a ser una nota en ellos. Con *Guardar cada correo también* en [Ajustes › Fuentes](/settings/sources) cada correo se guarda además como documento. Los buzones configurados antes mantienen su ajuste.

- **`#mail`** en el asunto o en las primeras líneas – desde una de tus propias direcciones, como `@nombre` y `#etiqueta` – guarda además este correo como documento, en tu dirección de Docs y en un buzón. Docs quita la marca; nunca se convierte en etiqueta, aunque exista una etiqueta *mail* (esa se pone a mano o en la dirección).
- **Sin adjuntos:** en tu dirección de Docs se guarda el correo en sí. En un buzón solo si iba dirigido a Docs (una dirección de entrada de correo o un `@nombre`) o lleva `#mail`; si no, no se guarda nada de él.
- **Correo y adjuntos van juntos:** un adjunto muestra *Del correo* con un enlace al correo (o *el correo en sí no se guardó*), el correo muestra sus adjuntos. En la lista de documentos **Con correo y adjuntos** los selecciona junto con los documentos marcados.
- **Reenviar como adjunto** (Outlook: *Más › Reenviar como datos adjuntos*, Ctrl+Alt+F; Thunderbird: *Mensaje › Reenviar como › Adjunto*): Docs guarda el **correo original** con su propio remitente, fecha y encabezados en lugar de tu reenvío, y sus adjuntos como documentos propios. Tus `@nombre`, `#etiqueta` y `#mail` en el reenvío siguen contando.
- **Un correo que no se puede descomponer** (una cabecera de adjunto rota, correos anidados a mucha profundidad) se guarda tal como llegó, con una nota que dice qué no se pudo sacar. Un correo de un buzón que falla en tres pasadas se omite: se queda en el buzón, y el último error del buzón y el historial lo indican.
- **Arrastrar y soltar:** un correo guardado como `.eml` o `.msg` (arrástralo desde Thunderbird u Outlook al escritorio, o *Guardar como*) se puede subir o dejar en la carpeta vigilada de la app de escritorio como cualquier archivo; Docs lo muestra como correo, sus adjuntos quedan dentro.

## Dirección personal secreta

Las direcciones de remitente se pueden falsificar: un correo no demuestra quién lo envió. En [Ajustes › Fuentes](/settings/sources) puede crear una **dirección personal secreta** como `anna.k7x2m9q4@docs.example.com` que solo usted conoce, y reenviar a ella como a su dirección normal. Con **Tener en cuenta @nombre y #etiqueta solo en correos a esta dirección**, sus marcas solo cuentan allí; un correo falsificado a su dirección normal no puede asignar nada. **Renovar** crea una nueva; la anterior deja de funcionar.

## Script de carpeta

En [Ajustes › Fuentes](/settings/sources), junto al enlace de entrada, **Script de carpeta** descarga `docs-send.bat` (Windows) o `docs-send.sh` (Linux, macOS) con su enlace ya puesto. Póngalo en una carpeta y ejecútelo (Windows: doble clic; Linux/macOS: `sh docs-send.sh`): envía cada archivo de la carpeta y sus subcarpetas a Docs, uno tras otro, y dice de cada uno si llegó. Solo necesita `curl` (incluido en Windows 10 y 11).

- **Las subcarpetas pasan a ser etiquetas** de su contenido: `Facturas\Luz\a.pdf` recibe *Facturas* y *Luz*. `-t "Impuestos,2026"` da más etiquetas a todos los archivos.
- **Asignar niveles de carpeta:** `--levels` dice por nivel, desde arriba, qué es el nombre de la carpeta: `tag`, `correspondent`, `type`, `field:Nombre` (un campo propio) o `skip`; los niveles más profundos son etiquetas. `--levels "correspondent,field:Año"` convierte `Compañía\2026\factura.pdf` en el remitente *Compañía* y Año = 2026. Un valor que no encaja (un campo desconocido, no es una fecha) no se aplica y se muestra como aviso; el archivo llega igualmente. Una opción nueva de un campo de selección solo se añade para administradores.
- Los archivos se quedan donde están: Docs reconoce los envíos repetidos; con `--move` los enviados pasan a la subcarpeta `gesendet`. `--dry-run` solo muestra lo que se enviaría. Se omiten archivos ocultos, `Thumbs.db`, `desktop.ini` y descargas a medias.
- Si Docs funciona sin inicio de sesión (`DOCS_AUTH=none`), en lugar del enlace sirve también la dirección de Docs, p. ej. `docs-send.bat http://localhost:8080`.
- Los certificados se comprueban. Con una autoridad de certificación propia (Caddy en la red local), añada antes su certificado raíz al sistema.
