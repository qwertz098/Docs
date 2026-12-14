# Buscar, filtrar, preguntar

[Documentos](/documents) muestra primero tus **vistas** como mosaicos: de serie *Pendientes, Sin pagar, Archivados recientemente, Impuestos de este año, Contratos y seguros, Extractos bancarios, Originales en papel, Papelera*, además de las tuyas.

- **Búsqueda** arriba: palabras, significado o ambos. Si lo que escribes parece una pregunta, la IA responde encima de los resultados con fuentes [1], [2]. El símbolo **✦ IA** a la derecha del campo de búsqueda indica que la IA puede responder preguntas; al pulsarlo, el texto se envía como pregunta, aunque no lo parezca.
- **Palabras:** cada palabra debe aparecer, la última también como comienzo de palabra (*fact* encuentra *factura*), las "palabras entre comillas" exactamente en ese orden; mayúsculas y acentos dan igual. Los mejores resultados salen primero y las coincidencias se resaltan en títulos y fragmentos. Un documento abierto desde los resultados las muestra resaltadas en su texto: **Siguiente coincidencia** avanza, ✕ quita el resaltado.
- **Filtros** a la izquierda (en el móvil: el botón «Filtros»): estado, grupos de etiquetas, remitentes, tipos, cajas. Se pueden combinar varios filtros.
- **Más filtros** (al final de los filtros): fecha del documento y fecha de alta desde/hasta, un rango de importes en una moneda, etiquetas que un documento no lleva, *alguna* en lugar de *todas* las etiquetas elegidas, condiciones sobre campos propios (es, no es, antes/menor, después/mayor, contiene, vacío, rellenado) y el orden – también por un campo propio. Se pueden elegir varios interlocutores o tipos. Las vistas guardadas, la exportación y *Seleccionar los N resultados* usan los mismos filtros.
- **Guardar como vista** convierte la búsqueda y los filtros en un mosaico nuevo. Los mosaicos se pueden ordenar y ocultar («Editar vistas»).
- **Exportar ZIP** descarga los originales de todos los resultados de la búsqueda, los filtros o la vista actual como ZIP con una lista (CSV). Por encima de 5000 documentos (`DOCS_EXPORT_MAX`) el archivo contiene los primeros y Docs lo indica.
- Las listas largas se cargan por partes: **Cargar más** al final.

## Responder a una carta

En una carta, **Responder** redacta un borrador de respuesta.

1. Docs lee la carta: quién la envió (su dirección), las referencias (número de cliente, número de factura, número de contrato, su referencia, fecha de la carta), lo que pide la carta, un plazo y el idioma. Todo se puede corregir.
2. Pregunta lo que no puede saber: de acuerdo u oposición (y por qué), qué fecha propone, algo más, si pedir confirmación de recepción.
3. **Redactar borrador** escribe la respuesta en el idioma de la carta (inglés, alemán, francés, español, italiano, chino, japonés): su dirección, lugar y fecha, asunto con las referencias, saludo, texto, despedida, su nombre. Cada parte se puede editar.
4. **PDF** descarga la carta como PDF nuevo (las cartas en chino o japonés con la fuente libre Noto Sans: un administrador la carga una vez desde la carta – 8 MB para chino, 4,5 MB para japonés, solo se descarga el archivo de la fuente; en el Docs propio de la aplicación de escritorio se carga sola; solo se incrustan los caracteres usados; sin ella, un archivo de texto); **Copiar para un correo** y **Abrir en el correo** dan el asunto y el texto de un correo electrónico.
5. **Archivar respuesta** la guarda como documento nuevo en el espacio de la carta, vinculada a ella («Respuesta a» / «Respuestas» en ambas), con la etiqueta de estado *respuesta* y, si quiere, un recordatorio del plazo con un campo **Para**.

Su dirección para cartas se indica por espacio en [Ajustes › General](/settings): su espacio personal o una entidad en la que puede escribir. Nunca se envía a una IA.

- **IA:** Docs usa la IA de la tarea *Respuestas a cartas* (Administración › IA; sin ajustes propios, la de las sugerencias). Sin IA, el borrador sale de plantillas con los datos encontrados.
- Una IA **fuera de su red** solo se usa si un administrador la confirmó en Administración › IA, y entonces Docs vuelve a preguntar en cada carta antes de enviar su texto.
- Solo pueden responder quienes pueden leer la carta **y** escribir en su espacio. Los agentes pueden preparar y redactar respuestas; archivarlas es una propuesta que confirma una persona.

## Espacios

Cada documento está en un espacio. La página del documento lo muestra; si puede escribir en más de un espacio, elija otro allí para mover el documento. **Guardar documentos nuevos en** (Documentos y Escanear) fija adónde van las subidas, los escaneos y lo compartido; cada botón de subida, la zona para soltar y el mensaje posterior lo nombran; la elección vale solo para esta sesión y vuelve a su propio espacio al cerrar sesión. **Filtros › Espacios** muestra los documentos de un espacio. Con acceso de solo lectura, la página muestra el documento sin formulario y sin los botones que lo cambian.

## Muchos documentos a la vez

Marca documentos en la lista (la casilla en la esquina de una tarjeta; **Mayús** marca todo hasta la última marca, también con Mayús+Espacio; Esc quita la selección). Con todo lo mostrado marcado, **Seleccionar los N resultados** toma cada resultado de la búsqueda o del filtro, también los aún no cargados.

- La barra de abajo los cambia juntos: **Etiquetas** (añadir o quitar), **Tipo**, **Remitente**, **Objeto** (solo los documentos del espacio del objeto reciben su etiqueta), **Mover**, **Conservar más tiempo** (solo más tarde), **Leer de nuevo**, **Eliminar** (a la papelera).
- **Campo** en la barra rellena un campo propio en todos los documentos marcados (o lo vacía); por nombre es el campo con ese nombre en el espacio de cada documento, los documentos de un espacio sin ese campo se omiten.
- Primero Docs muestra qué cambia: cuántos documentos cambian, cuáles ya están así, cuáles se omiten y por qué (sin derecho, acortaría la conservación, …). Después **Cambiar N documentos** cambia exactamente esos.
- Cada cambio queda en el historial de su documento, marcado como *lote*. **Deshacer** en el mensaje, o **Deshacer el lote** en el historial de un documento, restablece cada documento del lote que no se cambió desde entonces; la nueva lectura del texto se queda. Los lotes grandes se ejecutan en segundo plano con su avance.
- Un lote es una sola decisión para lo que aprende Docs: etiquetar 40 cartas a la vez enseña como una carta, no como 40.
- Un agente de IA usa el mismo comando; eliminar o mover se convierte en una sola propuesta para todo el grupo en [Tareas](/tasks).

## Correos, archivos de Office, PDF con contraseña

- Los **correos** (`.eml`, Outlook `.msg`) se muestran como correo: de, para, copia, fecha, asunto, el texto y los nombres de los adjuntos. El texto se muestra como texto sin formato – sin imágenes, nada cargado desde fuera, sin scripts. Los datos de la cabecera están también en *Campos propios*, y todo se puede buscar. Los adjuntos solo se listan; un buzón ([Correo](/help/mail)) los guarda como documentos propios.
- Los **archivos de Office** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) obtienen su texto sin servicios adicionales: las hojas de cálculo una línea por fila, las presentaciones diapositiva a diapositiva con las notas.
- Los **PDF con contraseña** (nóminas, extractos bancarios, algunas facturas) se guardan tal como llegaron. En el documento, introduce la contraseña y elige **Abrir**: Docs crea una copia generada automáticamente para el texto y las páginas; aparece en *Archivos* como *copia desbloqueada*, se conserva para siempre y está en cada copia de seguridad, así que tras una restauración no hace falta contraseña. El original no cambia. Solo una persona puede hacerlo, no un agente de IA; tras varias contraseñas erróneas, Docs espera un rato.
- **Recordar contraseña** (solo si lo marcas): *Solo para este documento* abre sus nuevas versiones por sí solo; *Contraseña conocida de este espacio* se prueba con cada nuevo PDF bloqueado allí, práctico para un banco o una operadora que siempre usa la misma contraseña. Docs la guarda cifrada, no la vuelve a mostrar y solo prueba contraseñas guardadas (no adivina nada); los agentes de IA nunca ven ninguna, pero sus subidas también se abren. El documento muestra *Contraseña recordada* con **Olvidar contraseña**; todas las de un espacio están en [Ajustes](/settings) › *Espacios* › *Contraseñas de PDF recordadas* (administradores y quien puede escribir allí) con nombre, último uso y documentos abiertos. Una contraseña del espacio recién recordada también se prueba una vez en los PDF del espacio ya guardados y aún bloqueados; el mensaje y la lista indican cuántos abrió.

## Páginas: girar, dividir, unir

- **Páginas** en un documento muestra todas las páginas: ↺ ↻ giran una página para la vista (imágenes, vista previa, vista grande; una página leída con reconocimiento de texto se vuelve a leer), ✂ entre dos páginas marca una división, **Dividir en N** crea documentos nuevos a partir de copias de las páginas. **En las hojas separadoras** divide un escaneo por lotes en las hojas separadoras de Docs.
- **Unir:** marca dos o más documentos en la lista y elige **Unir** en la barra; ordénalos con ↑ ↓: se crea un documento nuevo a partir de copias de sus páginas (todos del mismo espacio). El nuevo documento toma todas las etiquetas y lo que los originales tienen en común (tipo, remitente, fechas, importe con su moneda, campos propios, el ASN si solo uno lo tiene, el lugar del papel), la fecha de destrucción más tardía y todas sus notas; donde difieren, eliges tú. Si quieres, los originales van a la papelera (sus recordatorios abiertos y enlaces pasan al nuevo); **Deshacer** devuelve el estado anterior.
- Los originales nunca se modifican: quedan como están, salen de la pila y quedan enlazados con los documentos nuevos (*Dividido en*, *Páginas de*, *Unido a partir de*). Las páginas copiadas no se vuelven a codificar; se pueden copiar páginas de PDF y de imágenes JPEG y PNG.
- **Los correos y los archivos de Office** no se pueden dividir ni fusionar (no tienen páginas que copiar), ni tampoco los **PDF con contraseña** mientras no se abran; después, solo si la protección del PDF permite sacar páginas. Girar siempre funciona una vez abierto. Los documentos de **otra aplicación** (ERP) aquí son solo de lectura: sus páginas las cambia esa aplicación.
- **Filtros › Estado › Posibles duplicados** muestra los documentos que se parecen a otro de su espacio (mismo remitente, fecha e importe, o casi el mismo texto). Nada se borra por sí solo; **No es un duplicado** en el documento quita el aviso.
- **Filtros › Estado › Escaneos incompletos** muestra los documentos cuyas páginas están todas también en otro documento de su espacio con más páginas (un lote escaneado de nuevo con la hoja que faltaba). El aviso en el documento traspasa lo indicado y lleva el incompleto a la papelera; nunca por sí solo. Si un agente de IA lo propone, **Aceptar…** en [Tareas](/tasks) muestra la misma comprobación y pregunta dónde ambos tienen valores distintos.

## Versiones del archivo y envío por correo

- **Versiones:** en *Versiones del archivo* la página del documento muestra cada versión de su archivo – fecha, tamaño, el comienzo de su suma de comprobación y quién la guardó; la actual está marcada, cada una se abre o se descarga. **Nueva versión** guarda un archivo corregido o más reciente; las versiones anteriores quedan sin cambios, el texto, las páginas y las sugerencias siguen a la nueva. Los documentos de otra aplicación (el ERP) reciben sus versiones de esa aplicación.
- **Enviar por correo:** en un documento, o para documentos marcados en la lista (hasta 50), **Enviar por correo** envía los originales a la dirección que escribas – si quieres, también la copia desbloqueada de un PDF con contraseña y el texto leído – mediante el servidor de correo de esta instalación. Docs nunca envía nada por sí mismo; un agente de IA solo puede proponerlo ([Tareas](/tasks)). El historial de cada documento nombra el destinatario, nunca el contenido. Un correo lleva hasta 20 MB, una persona envía hasta 20 correos por hora (un administrador puede cambiar ambos).
