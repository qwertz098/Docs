# Personas, espacios, administración

Cada persona tiene un **espacio personal**; las **entidades** (hogar, empresa) tienen miembros. Cada espacio se puede compartir para leer o para escribir, y cada documento pertenece a un espacio. Ajustes: [General](/settings).

## Inicio de sesión

- **Sin inicio de sesión** (`DOCS_AUTH=none`, configuración `examples/single.env`): Docs funciona para una sola persona, solo en esta máquina.
- **Con inicio de sesión** (`DOCS_AUTH=local`): cada persona tiene un usuario y una contraseña (al menos 10 caracteres) e inicia sesión en la tarjeta de inicio de sesión de Docs. `DOCS_ADMIN_LOGIN` y `DOCS_ADMIN_PASSWORD` en `.env` crean el primer administrador (una sola vez; después cambia la contraseña en Docs). El inicio de sesión solo funciona por **https** ([Accesible desde fuera](/help/reach)).
- **Desde internet** (`DOCS_AUTH_PROXY=authelia`): las mismas cuentas inician sesión en la página de Authelia, con un segundo factor. Con `external` (por ejemplo Authentik), las personas vienen de ese servicio.
- **Con una cuenta de un servicio de inicio de sesión** (OpenID Connect, `DOCS_OIDC_ISSUER`): si está activado en el servidor, la tarjeta de inicio muestra también *Iniciar sesión con …* (Pocket ID, Authentik, una cuenta de empresa). Conecta tu cuenta una vez en [Ajustes › General](/settings) › Inicio de sesión con *Conectar* y tu contraseña de Docs; la contraseña sigue siendo válida. Este inicio de sesión dura 12 horas si no se configura otra cosa.
- Tras unas cuantas contraseñas erróneas para un usuario desde una dirección (o muchas desde una dirección), cada nuevo intento desde allí espera más, hasta 15 minutos; desde otra dirección la cuenta sigue funcionando, así que nadie puede bloquearla. Esto sobrevive a un reinicio.
- **Aplicaciones y herramientas de IA:** la aplicación de escritorio (modo servidor) recibe una **clave de dispositivo** cuando la confirmas – solo puede subir archivos a tu espacio personal. Las herramientas de IA llegan a Docs por MCP con una clave que tiene tus permisos; borrar, mover, compartir, cambiar derechos y las demás herramientas marcadas como propuestas se convierten en propuestas que confirmas, los demás cambios se hacen directamente, las herramientas solo para personas se rechazan. El Docs propio de la aplicación de escritorio (*Solo este equipo*) exige su clave de instalación en cada petición. Consulta [Aplicación de escritorio](/help/desktop) e [IA](/help/ai).

![Formas de iniciar sesión: tarjeta de inicio, servicio de inicio de sesión, clave de dispositivo, clave de instalación, clave MCP](/help/signin-paths.png)

## Contraseña y sesiones

- **Persona nueva:** un administrador la crea en [Administración › Personas](/admin/people) con nombre, usuario y correo. Una contraseña puesta allí es de un solo uso: la persona elige la suya al iniciar sesión por primera vez. Sin contraseña, elige **Restablecer contraseña** para obtener una de un solo uso.
- **Fijar una contraseña** a otra persona requiere tu propia contraseña. Con Authelia cada persona necesita una dirección de correo.
- **Cambiar tu contraseña:** [Ajustes › General](/settings) › Cambiar contraseña. Tus otros dispositivos cierran sesión.
- **Cerrar sesión** termina esta sesión; **Cerrar sesión en todas partes** termina las sesiones en todos tus dispositivos (por ejemplo, tras perder un móvil). Si iniciaste sesión a través de Authelia, también cierra la sesión allí.
- **Cerrar sesión con escaneos en espera:** Docs pregunta antes: enviarlos ahora, guardarlos para ti (solo se envían cuando vuelvas a iniciar sesión, nunca con otra cuenta) o eliminarlos. Además, el dispositivo olvida tu enlace de entrada y el escaneo empezado.
- **Olvidada:** un administrador elige **Restablecer contraseña** en la persona, en [Administración › Personas](/admin/people), y confirma con su propia contraseña. Docs muestra una sola vez una **contraseña de un solo uso**: entrégala en persona. Las sesiones de esa persona terminan; en el siguiente inicio de sesión primero define una contraseña nueva.
- **Ningún administrador puede entrar:** en el servidor `docker compose exec docs python -m app.auth set-password <login>`.
- No hay restablecimiento por correo.

## Administración

Los administradores tienen su propia entrada de menú **Administración** (junto a los ajustes; en el teléfono, en *Más*): [Personas](/admin/people) (crear, administrador, activa, restablecer contraseña), [IA](/admin/ai), [Copias de seguridad](/admin/backup), [Importar](/admin/import), [Cuarentena](/admin/quarantine), [Aplicaciones](/admin/apps), [Códigos bancarios](/admin/bank-codes) e [Idiomas del reconocimiento de texto](/admin/ocr-languages). Reciben los avisos sobre copias de seguridad e integridad. Siempre queda al menos un administrador activo.

Con más de una persona, solo los administradores crean, cambian y eliminan las **etiquetas, remitentes, tipos de documento y flujos de trabajo** compartidos; todos los usan. El registro muestra a cada persona solo las entradas de documentos y espacios que puede leer.

## Grupos

Los grupos facilitan organizar los accesos cuando hay muchas personas: en [Administración › Personas](/admin/people) › **Grupos** un administrador crea un grupo (nombre, descripción), añade o quita personas y da al grupo derecho de **lectura** o **escritura** sobre entidades. Cada miembro recibe ese acceso; si alguien tiene además un derecho propio, cuenta el más alto. Sacar a una persona de un grupo (o eliminar el grupo) le quita el acceso al instante: listas, búsqueda, Preguntar, contadores, exportación y el agente lo siguen de inmediato.

- Un **espacio personal** solo lo abre a un grupo su propietario: [Ajustes › General](/settings) › el espacio › *Compartir con un grupo*.
- **Servicio de inicio de sesión delante:** con `DOCS_AUTH_PROXY=external` (por ejemplo Authentik) un grupo puede *tomar sus miembros del servicio de inicio de sesión*: quien esté allí en el grupo del mismo nombre es miembro en Docs, comprobado en cada inicio de sesión. Con `authelia`, Docs manda y escribe los nombres de los grupos en el archivo de usuarios de Authelia (utilizables en sus reglas de acceso).
- **OpenID Connect:** con `DOCS_OIDC_ISSUER` los grupos también pueden tomar sus miembros de ese servicio; quien esté en el grupo de administradores (`docs-admins`) pasa a ser administrador. Ambas cosas se comprueban en cada inicio de sesión.
- **Los derechos terminan al instante:** quitar a una persona de un grupo, un grupo de un espacio o un miembro de un espacio surte efecto de inmediato; *Deshacer* devuelve el derecho.
- **Límite con un servicio de inicio de sesión delante:** tras *Cerrar sesión en todas partes* o un restablecimiento de contraseña, Docs rechaza las sesiones del servicio que ya vio. Una sesión que Docs nunca vio (iniciada en el servicio, Docs aún no abierto) sigue siendo válida hasta que caduca en el servicio (Authelia: `session.expiration` e `inactivity`).
