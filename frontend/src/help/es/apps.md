# Aplicaciones

Otras aplicaciones de la suite guardan sus archivos en Docs – sobre todo MiniERP (facturas, albaranes, los documentos de artículos y proyectos), y también Vereinsheim o una aplicación de alquileres. La aplicación guarda una referencia y una vista previa, Docs guarda el archivo (versiones, control de seguridad, texto, conservación). Todas las aplicaciones se conectan igual y siguen siendo dueñas de sus registros.

## Tokens de servicio

- Una aplicación accede a Docs con un **token de servicio** propio. Actúa como la aplicación, no como una persona: solo alcanza los documentos de esa aplicación y ninguno suyo, y no puede cambiar personas, ajustes ni permisos.
- Los administradores crean uno en [Administración › Aplicaciones](/admin/apps): aplicación (por ejemplo `erp` o `vereinsheim`) y una etiqueta. El token se muestra **una sola vez**; déselo a la aplicación (por ejemplo en su `.env`). Docs solo guarda una huella.
- **Revocar** lo anula de inmediato. Un token también puede venir del entorno del servidor (`DOCS_APP_TOKENS`); la página muestra qué aplicaciones tienen uno, nunca el token. Los nombres `docs` y `system` están reservados.

## Conectar una aplicación

- Quién puede leer los documentos de una aplicación lo decide la aplicación. Docs le pregunta a través de su **enlace**: la dirección de la aplicación y un token de permiso de lectura que la aplicación da para Docs. Docs envía a cada aplicación solo su propio token y solo le pregunta por sus propios documentos.
- **La aplicación registra su enlace ella misma**, con su token de servicio: envía a Docs su dirección y el token (`POST /api/v1/apps/links`), y se avisa a los administradores. Así ningún administrador de Docs puede dirigir el enlace de una aplicación a un servidor propio. El token se guarda cifrado y no se vuelve a mostrar; una dirección nueva requiere de nuevo el token. Solo si el servidor define `DOCS_APP_LINKS_ADMIN=1` pueden los administradores definir enlaces ellos mismos en [Administración › Aplicaciones](/admin/apps).
- El servidor también puede definirlo en su entorno: `DOCS_APP_ERP_URL` y `DOCS_APP_ERP_CAN_READ_TOKEN` para la aplicación `erp`, y lo mismo con el nombre de la aplicación en mayúsculas para cualquier otra (`DOCS_APP_VEREINSHEIM_URL` …). Ese enlace se muestra en la página, pero solo se cambia en el servidor.
- **Probar** en la tarjeta de una aplicación le pregunta por un registro inventado e indica si respondió como se acordó, rechazó el token o no es accesible.
- **Quitar enlace** deja de preguntar a la aplicación al instante: nadie ve sus documentos en Docs hasta que se vuelva a definir el enlace.
- Con un enlace al ERP, Docs es el servicio de archivos del ERP: el correo llega a través del ERP y Docs deja de recoger sus propios buzones. Definir ese enlace en la página pide confirmación antes e indica el número de buzones; al quitarlo se vuelven a recoger. Los enlaces de otras aplicaciones no afectan al correo de Docs.
- Personas, grupos e inicio de sesión no se comparten a través de Docs: un servicio de inicio de sesión común (como Authentik) da a cada uno una cuenta para todas las aplicaciones, y cada aplicación conserva sus propios permisos.

## Quién ve los documentos de una aplicación

- La aplicación es dueña de sus registros, así que Docs no guarda permisos sobre ellos. Cuando abre un documento de una aplicación en Docs, **Docs pregunta a la aplicación** si puede leer ese registro; sin respuesta en tres segundos, la respuesta es no. Si la aplicación no responde, Docs no vuelve a preguntarle durante cinco segundos – a las demás aplicaciones se les pregunta como siempre. Por lo demás, nadie puede compartir el espacio de una aplicación con personas o grupos, tampoco los administradores; la única excepción es el punto siguiente.
- Una aplicación puede permitir que Docs conceda **la lectura mediante grupos** (Vereinsheim lo hace, el ERP no). Entonces un administrador abre los documentos de esa aplicación a un grupo en [Administración › Personas](/admin/people): sus miembros leen **todos** los documentos de la aplicación directamente en Docs, sin preguntar a la aplicación, y los encuentran a la izquierda en «Documentos: …». Nadie tiene este derecho de entrada, tampoco los administradores; no permite modificar ni borrar. Si se retira, termina al instante.
- Un documento de una aplicación es **de solo lectura** en Docs: se modifica y se borra en la aplicación. Los flujos de trabajo, los cambios en muchos documentos y los agentes de IA no lo tocan.
- Los documentos de las aplicaciones no están en su pila ni en sus listas; los abre desde la aplicación. Los agentes y clientes de la API los encuentran con el filtro de lista `owner_app` (por ejemplo `owner_app=erp`) – con sus permisos, y solo los que la aplicación le deja leer.
- Sin enlace (dirección y token) nadie ve los documentos de una aplicación en Docs, tampoco los administradores, salvo mediante un grupo como se indica arriba.
- Sin inicio de sesión (`DOCS_AUTH=none`) Docs nunca pregunta a una aplicación: los permisos de una cuenta de la aplicación no deben ir a cualquiera que llegue a Docs. Entonces solo la propia aplicación lee sus documentos; [Administración › Aplicaciones](/admin/apps) lo indica.
- Un documento que la aplicación ha borrado también desaparece para usted en Docs, incluida la papelera; solo la aplicación puede recuperarlo.
- Las etiquetas, corresponsales y tipos que pone una aplicación son datos maestros compartidos: todos ven sus nombres, aunque solo estén en documentos de la aplicación (los números solo cuentan lo que usted puede leer). Los términos confidenciales no deben ir en las etiquetas de una aplicación.

## Primero el archivo, después la referencia

- La aplicación guarda primero el archivo en Docs y después su registro. Cuando su propio paso ha funcionado, **confirma** el archivo en Docs.
- Un archivo que la aplicación no confirma en 24 horas (`DOCS_APP_BIND_HOURS`, igual para todas las aplicaciones) va a la papelera, para que no quede nada a medias. Una confirmación tardía lo recupera; un archivo que la propia aplicación borró se queda en la papelera.
- Las nuevas versiones de un archivo se añaden al mismo documento; las versiones anteriores no cambian.
- Los archivos que retiene el control van a la [cuarentena](/admin/quarantine). Los administradores solo ven allí los archivos de una aplicación como «archivo de la aplicación» (por ejemplo «archivo del ERP»), sin nombre ni referencia, y pueden descartarlos pero nunca liberarlos: lo decide la aplicación con su token, con un motivo que queda en el historial.
- Cuando la comprobación de integridad encuentra que falta o ha cambiado el archivo de un documento de una aplicación, su informe solo nombra el documento de la aplicación (por ejemplo «documento ERP») con el id y el tipo de registro (por ejemplo `purchase_doc`), nunca el título. Lo mismo vale al comprobar una copia de seguridad.
