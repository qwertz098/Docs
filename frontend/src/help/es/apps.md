# Aplicaciones y el ERP

Otras aplicaciones de la suite guardan sus archivos en Docs – sobre todo el ERP: facturas, albaranes, los documentos de artículos y proyectos. El ERP guarda una referencia y una vista previa, Docs guarda el archivo (versiones, control de seguridad, texto, conservación).

## Tokens de servicio

- Una aplicación accede a Docs con un **token de servicio** propio. Actúa como la aplicación, no como una persona: solo alcanza los documentos de esa aplicación y ninguno de los suyos, y no puede cambiar personas, ajustes ni derechos.
- Los administradores crean uno en [Administración › Aplicaciones](/admin/apps): aplicación (por ejemplo `erp`) y una etiqueta. El token se muestra **una sola vez**; déselo a la aplicación (por ejemplo en el `.env` del ERP). Docs solo guarda una huella.
- **Revocar** lo anula de inmediato. Un token también puede venir del entorno del servidor (`DOCS_APP_TOKENS`); la página muestra qué aplicaciones tienen uno, nunca el token. Los nombres `docs` y `system` están reservados.

## Quién ve los documentos del ERP

- El ERP es dueño de sus registros, así que Docs no guarda derechos sobre ellos. Cuando abre un documento del ERP en Docs, Docs **pregunta al ERP** si puede leer ese registro; sin respuesta en tres segundos, la respuesta es no. Si el ERP no responde, Docs no vuelve a preguntarle durante cinco segundos. El espacio del ERP no se puede compartir con personas ni con grupos, tampoco los administradores.
- Un documento del ERP es **de solo lectura** en Docs: se modifica y se borra en el ERP. Los flujos de trabajo, los cambios en lote y los agentes de IA no lo tocan.
- Los documentos del ERP no están en su pila ni en sus listas; se abren desde el ERP. Los agentes y los programas de la API los encuentran con el filtro de lista `owner_app=erp`, con sus derechos y solo los que el ERP le deja leer.
- Sin la dirección del ERP (`DOCS_ERP_URL`) y su clave (`DOCS_ERP_TOKEN`) nadie los ve en Docs, tampoco los administradores.
- Sin inicio de sesión (`DOCS_AUTH=none`) Docs nunca pregunta al ERP: los derechos de una cuenta del ERP no deben pasar a cualquiera que llegue a Docs. Entonces solo el propio ERP lee sus documentos; [Administración › Aplicaciones](/admin/apps) lo indica.
- Un documento que el ERP ha borrado también desaparece para usted en Docs, incluso en la papelera; solo el ERP puede recuperarlo.
- Las etiquetas, los corresponsales y los tipos que pone el ERP son datos maestros comunes: todos ven sus nombres, aunque solo estén en documentos del ERP (los números cuentan solo lo que usted puede leer). Los términos confidenciales no deben ser etiquetas en el ERP.

## Primero el archivo, después la referencia

- El ERP guarda primero el archivo en Docs y después su registro. Cuando su propio paso ha funcionado, **confirma** el archivo en Docs.
- Un archivo que el ERP no confirma en 24 horas (`DOCS_ERP_BIND_HOURS`) va a la papelera, para que no quede nada a medias. Una confirmación tardía lo recupera; un archivo que el propio ERP borró se queda en la papelera.
- Las versiones nuevas de un archivo se añaden al mismo documento; las anteriores no cambian.
- Los archivos que el control retiene van a la [cuarentena](/admin/quarantine). Los administradores ven allí los archivos del ERP solo como «archivo del ERP», sin nombre ni referencia, y pueden descartarlos, pero nunca liberarlos: eso lo decide el ERP con su token, con un motivo que queda en el historial.
- Si la comprobación de integridad encuentra que falta o ha cambiado el archivo de un documento del ERP, su informe solo dice «documento del ERP» con el id y el tipo de registro (por ejemplo `purchase_doc`), nunca el título. Lo mismo vale al comprobar una copia de seguridad.
