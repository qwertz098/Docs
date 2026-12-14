# Seguridad

## Archivos que llegan de fuera

- **Comprobación al llegar:** el contenido debe corresponder al nombre del archivo; los PDF con JavaScript, acciones al abrirse, archivos incrustados o formularios que envían datos, los archivos de Office con macros y los archivos comprimidos con programas van a la cuarentena en lugar de a la bandeja.
- **Sandbox (opcional):** comprueba y lee cada archivo que llega de fuera en su propio contenedor, sin internet, base de datos ni almacenamiento. Si no responde, el archivo va a cuarentena.
- **Páginas web (conversión a PDF opcional):** Docs nunca abre un archivo HTML en un navegador por sí mismo. Con la conversión (Gotenberg, su propio contenedor sin internet) la página se convierte en PDF sin JavaScript y sin cargar nada del exterior; el PDF se comprueba como un archivo nuevo. Sin ella, o si falla, la página va a cuarentena.
- **Sin sandbox:** Docs lee cada archivo en un proceso hijo propio con los límites de memoria y tiempo de la sandbox; un archivo que alcanza un límite se guarda sin texto y con una nota. Solo en Windows Docs lee en su propio proceso.
- **Cuarentena:** los archivos que parecen peligrosos o no se pudieron comprobar se apartan en lugar de archivarse. Los administradores los ven en [Administración › Cuarentena](/admin/quarantine) con motivo y origen, y los **liberan** (pasan a ser un documento en la bandeja) o los **descartan**. Un agente de IA solo puede proponer una liberación; una persona la confirma en [Tareas](/tasks). Los archivos del ERP aparecen allí solo como «archivo del ERP»: los administradores pueden descartarlos, solo el ERP los libera.
- **Antivirus (opcional):** ClamAV junto al sandbox, sin internet; un ayudante aparte obtiene las firmas.
- **Correo:** los remitentes permitidos se reconocen solo por la dirección del remitente (From), sin SPF ni DKIM; ver [Correo](/help/mail).

## Inicio de sesión y sesiones

- Las contraseñas se guardan como hash scrypt; el inicio de sesión solo funciona por https; la cookie de sesión es HttpOnly y SameSite=Strict.
- Del servicio de inicio de sesión que va delante (Authelia, Authentik), Docs toma a la persona solo en las peticiones que llegan a través de Caddy o Nginx Proxy Manager de este stack (o de una dirección de `DOCS_TRUSTED_PROXIES`); las mismas cabeceras desde cualquier otro sitio se ignoran.
- Docs solo acepta a esa persona junto con el secreto compartido `DOCS_PROXY_SECRET`, que solo envía el paso de inicio de sesión de Caddy o NPM; un host de proxy sin él recibe la tarjeta de inicio de sesión. Tras restablecer una contraseña, desactivar a alguien o «Cerrar sesión en todas partes», Docs también rechaza las sesiones del servicio de inicio de sesión que vio antes.
- Las contraseñas incorrectas se cuentan por usuario **y** dirección, así que nadie más puede bloquear una cuenta; como mucho se comprueban dos contraseñas a la vez.
- Las sesiones se guardan en el servidor: cerrar sesión (o cerrar sesión en todas partes) las termina al instante, un cambio de contraseña termina todas las demás sesiones y desactivar a una persona termina las suyas.
- Las contraseñas erróneas frenan: tras unas cuantas, cada nuevo intento espera más, hasta 15 minutos.
- Compartir con Docs (`/share`) y la documentación de la API (`/docs`) requieren una persona con sesión iniciada.
- Con varias personas, solo los administradores cambian las etiquetas, remitentes, tipos de documento y flujos de trabajo compartidos; el registro muestra a cada persona solo lo que puede leer.
- Desde internet, Authelia pide contraseña y segundo factor antes de llegar a Docs ([Accesible desde fuera](/help/reach)).

## Alcance

- Cada puerto se publica solo en su propia dirección; Docker pasa por alto el cortafuegos de la máquina, así que esa dirección es el límite real.
- **Red doméstica:** el puerto propio de Caddy en la dirección local. **Fuera de casa:** una VPN, o la app detrás de Authelia. **Solo la entrada:** escaneos con código personal, nada que ver.

## En los contenedores

- Docs, sandbox, puerto de entrada y receptor de correo: sistema de archivos de solo lectura, sin privilegios adicionales, usuario 10001, un `/tmp` de tamaño limitado, límites de memoria y procesos.
- Caddy, Authelia, los modelos de lenguaje y el lector de IA también funcionan en solo lectura y sin privilegios; el lector de IA y el antivirus no tienen internet.
- Nginx Proxy Manager necesita root; su primer inicio de sesión es de conocimiento público: cámbialo enseguida.

Los originales nunca se modifican; cada cambio queda en el registro (con una cadena de sumas de comprobación).
