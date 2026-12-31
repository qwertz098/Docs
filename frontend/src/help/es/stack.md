# Bandeja y archivado

La bandeja es la entrada: cada documento nuevo que aún no está archivado. Docs lee el texto (capa de texto o, si no la hay, reconocimiento de texto) y sugiere título, fecha, importe, vencimiento, remitente, tipo y etiquetas. Cada sugerencia indica si se ha **encontrado en el texto** o si hay que **revisarla**.

## Decidir

- Tres botones grandes bajo el documento: **Archivar** toma las sugerencias seguras y archiva, **Más tarde** pone el documento al final, **Papelera** lo mueve a la papelera. El siguiente documento aparece al instante.
- Cada decisión se puede deshacer: **Deshacer** en el mensaje, **Z** o Ctrl/⌘+Z; el documento vuelve arriba. **Más tarde** no cambia nada en el documento, por eso no muestra mensaje.
- Al archivar solo se toman los valores encontrados con seguridad; las sugerencias «por revisar» quedan abiertas hasta que las tomes.
- **Fechas:** la fecha de la carta es la que sigue al lugar («Madrid, 3 de marzo de 2025»), la que sigue a «Fecha:» o la que está sola en el encabezado – no un vencimiento, un periodo, una fecha de nacimiento ni «su carta del …». Los nombres de los meses se leen en los siete idiomas, también las fechas chinas y japonesas. Una fecha como 03/04/2025 se lee en el orden de tu país ([Ajustes › General](/settings) › País: primero el mes en EE. UU., primero el día en la mayor parte de Europa); mientras no se elija un país allí, esa fecha queda marcada «revisar».
- **Deslizar en el móvil** recorre la pila y no decide nada: hacia la izquierda, el documento siguiente; hacia la derecha, el anterior, y desde el primero, el último escaneado. No hay animaciones: la tarjeta no se mueve bajo el dedo y la pantalla no se desplaza. La primera vez, una breve indicación sobre los botones dice qué hacer (× la cierra).
- Con teclado (la tarjeta o la página tiene el foco, no mientras escribes en un campo): **→** o **↵** archiva, **←** más tarde, **Supr** papelera, los dígitos **1–9** toman sugerencias de etiquetas.

## ¿Por qué estas sugerencias?

Debajo de las sugerencias, *¿Por qué estas sugerencias?* indica para cada una de dónde viene: su **regla de asignación**, su **nombre** en el texto o las **palabras que Docs aprendió** en este espacio – con *Mostrar*, que abre la entrada en [Ajustes › Aprendido](/settings/learned), donde puedes borrarla. Consulta [Lo que Docs aprendió](/help/learned).

## Cambiar valores y etiquetas

Un toque en un valor (importe, vencimiento, tipo, interlocutor …) toma la sugerencia; un segundo toque o el lápiz ✎ lo abre para editar. ↵ o salir del campo guarda, Esc cancela. Los valores cambiados llevan «✎ por ti». El nombre de una etiqueta no hace nada al tocarlo: **×** a su lado la quita (con Deshacer), **+ Etiqueta** o el campo *Añadir etiqueta…* añade una.

**Siempre un recuadro:** remitente, tipo, fecha e importe tienen siempre uno; sin sugerencia está vacío y con borde discontinuo (**+ Remitente**), y un toque abre el campo – remitente y tipo ofrecen los existentes, un nombre nuevo se crea. Un importe puede llevar su moneda («120 CHF»). Encima de los recuadros, **Espacio** mueve el documento a otro espacio en el que puedes escribir (solo se muestra si hay varios; las sugerencias se calculan de nuevo para ese espacio), y **Objeto** le asigna un objeto de su espacio – una casa, un coche – poniendo la etiqueta del objeto (**Sin objeto** la quita). Ambos con Deshacer. En el teléfono, todo esto está en la hoja *Detalles*.

## Vista grande

Un toque en la página muestra el documento en grande dentro de la app, con todas las páginas y zoom; desde ahí también se abre en una pestaña nueva o se descarga. En el móvil, el botón de arriba a la derecha de la página cambia entre todo el ancho (la página se puede mover arriba y abajo) y toda la altura.

## Páginas giradas y documentos parecidos

- **La página parece girada:** antes de leer un escaneo, Docs comprueba la orientación; si está seguro, lee la página derecha y pregunta *Girar* o *Dejar* (una línea en la tarjeta, ambas con Deshacer). **Páginas** (en los detalles) gira cualquier página a mano o divide el documento: el archivo original nunca se modifica.
- **Se parece a …:** un documento que se parece a otro del espacio (mismo remitente, fecha e importe, o casi el mismo texto) lo indica. *Revisar* lo muestra: abre el otro, marca **No es un duplicado** o mueve este a la papelera. Docs nunca borra un duplicado por sí solo.
- **Escaneo incompleto:** si un lote se escaneó de nuevo porque faltaba una hoja, Docs compara las páginas (su texto y sus cifras, o la imagen de la página si no hay texto) y lo indica en ambos: «todas las páginas están también en …, allí además la página 3». *Eliminar el incompleto…* muestra lo que se traspasa al completo (etiquetas, tipo, remitente, campos, ASN, nota, recordatorios) y pregunta donde ambos tienen valores distintos; después el incompleto va a la papelera, con Deshacer. **No incompleto** quita el aviso. Nada ocurre por sí solo.

## En el móvil y en ventanas estrechas

La página ocupa la parte superior de la tarjeta; debajo están el título, una línea con los valores que caben (remitente, fecha, importe, tipo …), las etiquetas y las etiquetas sugeridas como fichas, y los tres botones. Las fichas llenan el ancho – una fila en el teléfono, hasta dos en una ventana más ancha; **×** quita una etiqueta, un toque en una sugerencia (**+ Nombre**, discontinua) la toma, ambas cosas con Deshacer; lo que no cabe queda tras **+N**. Un toque en los valores (**Detalles**), en **+N** o en **+ Etiqueta** lo abre todo en una hoja: todos los valores, todas las etiquetas, las sugerencias de etiquetas y su motivo. Los títulos y nombres de etiqueta largos terminan en «…».

Las palabras desconocidas nunca se crean sin avisar; las etiquetas nuevas solo aparecen cuando las aceptas.

**Ancho de la página en la tarjeta ancha:** arrastra la línea entre la página y los campos para ensanchar o estrechar la página (← → con la línea enfocada); un doble clic vuelve al ancho automático. El navegador lo recuerda.
