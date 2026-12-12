# Escanear con el móvil y el PC

En [Escanear](/scan) fotografías papel; Docs encuentra las esquinas, endereza y recorta. Puedes ajustar el marco con la lupa y elegir un filtro (color, grises, blanco y negro). Varias páginas forman un solo PDF.

- **Hacer foto** abre la cámara del móvil (en vistas incrustadas, a veces la galería).
- **Cámara en directo** muestra la imagen de la cámara en la propia página y sigue abierta para varias páginas.
- **En el PC:** arrastra fotos al recuadro o usa la webcam.
- Sin conexión, los escaneos esperan en el dispositivo y se suben después. Si Docs rechaza alguno (demasiado grande, enlace ya no válido…), se queda con su motivo en **Escaneos en espera** en esta página: reintentar, guardar como PDF o eliminar.
- Las fotos originales se guardan junto al PDF; sus metadatos (EXIF), solo si así lo eliges.

## Escáner central: bandeja común

Un administrador marca una carpeta de origen como **bandeja común** en [Ajustes › Fuentes](/settings/sources) (por ejemplo la carpeta donde escribe el escáner de la oficina). Docs lee el **destinatario** en el bloque de dirección de cada carta y lo compara con las personas y entidades que conoce y con las formas de escribirlo que ya aprendió.

- **Seguro** (un nombre encaja claramente y ningún otro): el documento va directamente al espacio de esa persona o entidad; nadie más lo ve.
- **Dudoso:** espera en la **[bandeja común](/shared-inbox)**. Un clic en *A …* lo asigna (con deshacer); Docs aprende cómo se escribe ese destinatario en el bloque de dirección (por ejemplo «Familie S.») –nunca las líneas del remitente– y, tras dos asignaciones iguales, envía esas cartas allí por sí mismo.
- **Destinatario equivocado:** en el documento, *Destinatario equivocado* lo devuelve a la bandeja común; después, esas cartas siempre esperan allí.
- Quién ve la bandeja común se ajusta: **solo administradores** (por defecto) o **todos los miembros**. Nadie más ve nunca sus documentos.

## Carpeta de entrega personal

Con **Carpetas de entrega personales** activado (administradores, [Ajustes › Fuentes](/settings/sources)) Docs crea `/consume/personal/<login>/` para cada persona activa. Lo que llega allí –por ejemplo desde un perfil del escáner «Escanear para Anna»– va al espacio personal de esa persona; las subcarpetas se convierten en etiquetas (`Steuer/2026/beleg.pdf` recibe *Steuer* y *2026*). Su carpeta se muestra en [Ajustes › General](/settings). Los enlaces en la carpeta se rechazan, la ruta no se puede elegir y la carpeta de una persona desactivada se ignora.

## Cómo lee Docs el destinatario

- Solo cuenta el **bloque de dirección del destinatario**: las líneas justo encima de su línea de código postal (la ventana de dirección). El membrete del remitente, su línea de remite y el texto de la carta nunca deciden.
- Un nombre en el texto («su médico Bob Meier será informado») convierte a esa persona como mucho en candidata.
- Una forma de escribir aprendida solo decide sola tras **dos asignaciones iguales**; antes es la primera sugerencia. *Destinatario equivocado* la desaprende.
- Todo lo aprendido aparece en [Ajustes › Aprendido](/settings/learned) y se puede eliminar allí.
- Si **todos los miembros** ven la bandeja común, cualquiera puede asignar allí cada documento a cualquiera, también a sí mismo; elíjalo solo donde eso esté bien.
- `DOCS_CONSUME_DISPLAY` (por ejemplo `\\nas\scan`) muestra las carpetas de entrega personales como se conocen en la red.
