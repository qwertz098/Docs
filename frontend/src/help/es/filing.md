# Etiquetas, remitentes, tipos

El orden viene solo de las etiquetas. Un documento se encuentra bajo **cada una** de sus etiquetas.

- **Etiquetas** con grupos (por ejemplo *Ámbito*: casa, coche, seguro) y **estado** (pendiente, hecho, importante, sin pagar, pagado, impuestos).
- **Remitentes** (HDI, Sparkasse…) y **tipos de documento** (factura, recordatorio de pago, nota de crédito, contrato…). Docs reconoce un recordatorio de pago o una nota de crédito por su encabezado («Recordatorio de pago», «Nota de crédito», «Mahnung», «Gutschrift»).
- Cada etiqueta tiene una **regla de asignación**: aprendida (automática), palabras, frase exacta o expresión regular. De ahí salen las sugerencias.
- **En un documento:** × junto a una etiqueta la quita (con Deshacer en el mensaje), el campo *Añadir etiqueta…* (en la pila **+ Etiqueta**) añade una; el nombre de una etiqueta no hace nada al tocarlo.
- **Campos propios** ([Ajustes › Archivo › Campos propios](/settings/filing)): campos con tipo para los documentos de un espacio – texto, número, importe con moneda, fecha, sí/no, selección, dirección web o enlace a otro documento. Aparecen en el documento y en los detalles de la pila (**Detalles**), se filtran y ordenan en la lista, se rellenan para muchos documentos a la vez (**Campo** en la barra) y desde los flujos (`custom.<nombre>`). Los definen los administradores (si estás solo: tú); los rellena quien puede escribir en el espacio. Un importe siempre indica su moneda.
- Editar, fusionar, eliminar: [Ajustes › Clasificación](/settings/filing). Con varias personas, solo los administradores cambian las etiquetas compartidas; todos las usan.
