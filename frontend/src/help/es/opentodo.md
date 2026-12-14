# OpenTodo

Si usa [OpenTodo](https://open-todo.app/) (un gestor de tareas que aloja usted mismo), un documento puede convertirse allí en tarea o nota, o vincularse a una existente. La tarea pertenece a OpenTodo y el documento a Docs: Docs solo guarda una referencia y muestra su título, vencimiento y estado.

## Conectar

- En [Ajustes › OpenTodo](/settings/opentodo) introduzca la dirección de su OpenTodo y su propio **token de API** (en OpenTodo: Ajustes → Integraciones → Tokens de API, acceso *completo*). Docs lo comprueba antes de guardarlo; el token se guarda cifrado y solo se envía a esa dirección.
- **Comprobar conexión** muestra la cuenta y la versión del servidor y carga sus proyectos; elija uno para las tareas nuevas, o la bandeja de entrada.
- *Hecha en OpenTodo: la etiqueta «pendiente» pasa a «hecho»* cambia la etiqueta de estado de un documento cuando su última tarea abierta está hecha.
- Su conexión y sus vínculos son solo suyos: nadie más los ve ni los usa. **Desconectar** elimina el token; los vínculos se conservan para una conexión posterior.

## Tareas y notas a partir de un documento

- En un documento, el recuadro **Tareas en OpenTodo** ofrece **Crear tarea**, **Crear nota** y **Vincular…**. Una tarea viene rellenada: una factura con importe y vencimiento pasa a «Pagar: interlocutor importe», con vencimiento en su fecha; el texto indica interlocutor, importe, fecha y ASN y lleva un enlace al documento.
- En la pila, **Tarea** está en los detalles (en el teléfono, en la hoja *Detalles*).
- En la lista de documentos, marque documentos y elija **Tarea** en la barra: una tarea por documento, o una para todos (como máximo 50).
- **Recordar** en un documento puede crear una tarea en su lugar, con vencimiento el día elegido.
- En los flujos de trabajo, el paso **crear tarea en OpenTodo** crea una con la conexión de la persona que actuó, si no con la del autor del flujo; se omite si ninguno está conectado o ya hay una tarea abierta vinculada.

## Vincular una tarea existente

**Vincular…** busca sus tareas y notas por palabras, o toma un enlace copiado en OpenTodo (o su id). **×** solo quita el vínculo en Docs (con Deshacer); la tarea sigue en OpenTodo.

## Hecha, eliminada, cifrada

- Hecha o eliminada vuelve por **webhook**. Docs lo configura en OpenTodo cuando puede; OpenTodo solo envía a la red doméstica si su propietario lo permite (*Permitir destinos de red privada*). Si no, los ajustes muestran la dirección para introducir en OpenTodo y aceptan su secreto. Sin webhook, el estado se consulta al abrir un documento.
- Con una cuenta de OpenTodo **cifrada de extremo a extremo**, crear y el estado funcionan, pero Docs no puede leer los títulos ni buscar: pegue el enlace de la tarea.
- Los agentes (MCP) actúan con sus derechos: pueden crear y vincular, pero solo usted conecta o desconecta.

## Para administradores: OpenTodo junto a Docs

Con el perfil de Compose `opentodo`, la imagen oficial de OpenTodo funciona en su propio contenedor junto a Docs (README › OpenTodo › In the Compose file). Defina `DOCS_OPENTODO_URL=http://opentodo:8080` y `DOCS_OPENTODO_PUBLIC_URL` (la dirección que abren las personas, a través de Caddy con `DOCS_TODO_SITE=on` o su propio puerto en la red doméstica): la dirección en Ajustes › OpenTodo queda fija, cada persona introduce solo su token y el webhook de vuelta a Docs se configura solo. La primera cuenta necesita el código de configuración de `docker compose logs opentodo`. Las copias de seguridad incluyen los datos de OpenTodo; restáurelos con `opentodo restore` con OpenTodo detenido (`opentodo/README.txt` en la copia).
