# Correo a Docs, enlace de entrada

**Direcciones de entrada de correo:** envía documentos a `tag1+tag2+name@docs.example.com`. Las partes se convierten en etiquetas (se reconocen errores de escritura), la última parte puede ser una persona y una parte también puede ser un espacio (por ejemplo hogar). Las palabras desconocidas solo se sugieren.

- Solo se aceptan los remitentes registrados para ti.
- **La comprobación del remitente es sencilla:** Docs compara solo la dirección del remitente escrita en el correo (From), sin SPF ni DKIM. Esa dirección es fácil de falsificar: quien conozca tu dirección de Docs y uno de tus remitentes permitidos puede dejar documentos en tu bandeja. Llegan como documentos sin comprobar y nunca cambian los existentes, pero revisa el correo inesperado antes de actuar (pagar una factura, por ejemplo) y no compartas la dirección. Un buzón general por IMAP añade los filtros de spam y suplantación de tu proveedor de correo.
- **Persona desconocida** en la dirección (incluso teniendo en cuenta las erratas): si el remitente pertenece a una sola persona, el correo va a ella; en un Docs de una sola persona, a esa persona; si no, se rechaza y se registra: nunca acaba en manos de otra persona.
- Dos formas: un buzón general (catch-all) por IMAP, sin puerto abierto, o el receptor de correo propio de Docs (perfil de Compose *mx*, puerto 25).

**Enlace de entrada:** tu enlace personal abre la **app de entrada**: escanear con enderezado y subir, nada más. Ideal fuera de casa cuando solo está abierto el puerto de entrada; no necesita inicio de sesión, el código personal del enlace es la llave, así que no compartas el enlace. En el móvil elige «Añadir a pantalla de inicio».
