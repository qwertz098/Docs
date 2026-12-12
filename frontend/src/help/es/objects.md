# Objetos

Un **objeto** es algo cuyos papeles y costes van juntos: una casa, un piso, un coche. En [Objetos](/objects) cada objeto agrupa sus documentos con su **propia etiqueta** y lleva sus costes a grandes rasgos; a propósito sencillo: sin alquileres, sin inquilinos, sin contabilidad.

## Crear un objeto

**Nuevo objeto:** elige el tipo (**Inmueble** o **Vehículo**; un administrador puede añadir más), un nombre, el espacio al que pertenece, la dirección (inmueble) o la matrícula (vehículo) y, para un inmueble, la superficie en m². Docs crea la etiqueta a la vez (o usa una etiqueta existente con ese nombre). Quien puede leer o escribir en el espacio puede leer o modificar el objeto, grupos incluidos.

Todo documento de ese espacio con la etiqueta pertenece al objeto: etiquétalo en la bandeja, con una [regla de archivo](/help/filing), un [flujo de trabajo](/help/workflows) o `#etiqueta` en un correo reenviado.

## Costes

De cada documento etiquetado Docs lee:

- el **importe**,
- el **periodo**: un periodo de facturación en la carta («periodo del 01.07.2025 al 30.06.2026», «del año 2026»); si no, la fecha del documento,
- la **categoría de coste**: inmueble: electricidad, gas, agua/alcantarillado, calefacción, basuras, limpieza viaria, IBI, seguro, reparación/mantenimiento; vehículo: combustible/carga, seguro, impuesto de circulación, taller/mantenimiento, ITV, neumáticos, aparcamiento/peajes, financiación/leasing,
- en un vehículo, el **kilometraje** (las facturas del taller suelen indicarlo).

Son **propuestas**: revísalas en *Costes por confirmar*, corrige lo que esté mal y **Confirma**, o marca un documento como **No es un coste** (un contrato, una carta). Solo cuentan los costes confirmados. Quitar la etiqueta a un documento (o moverlo a otro espacio) aparta su coste confirmado – no se cuenta ni se muestra – y volver a ponerla lo trae de vuelta sin cambios; un coste que nadie ha confirmado todavía simplemente se vuelve a leer. Una nota de crédito se propone como coste negativo (dinero devuelto) y un recordatorio de pago sin importe, porque repite una factura; introduce el recargo si debe contar.

## Costes por año

La página del objeto muestra los costes **por año y categoría** como tabla y gráfico, el cambio respecto al año anterior y, cuando se conoce la referencia, los costes **por m²** (superficie) o **por 100 km** (kilómetros recorridos en el año según las lecturas del cuentakilómetros). Un coste cuyo periodo abarca dos años se reparte entre ellos por días. **CSV (tabla)** y **CSV (todos los costes)** descargan las cifras para una hoja de cálculo, en tu idioma. Los importes en monedas distintas nunca se suman: los totales, por m² y por 100 km están en la moneda de la mayoría de los costes, y los costes en otra moneda tienen su propio total (también en la lista de objetos y en el CSV).

## Aprender las categorías

Docs reconoce una categoría por sus palabras clave y aprende de lo que confirmas, por espacio, igual que con las etiquetas: tras unas cuantas facturas de agua confirmadas del mismo proveedor, la siguiente se propone como agua aunque la palabra no aparezca. Lo aprendido está en [Ajustes › Aprendido](/settings/learned) (*Categorías de coste de los objetos*), donde puedes eliminarlo. Nada de lo aprendido en un espacio aparece en otro.

## Para otros programas

Los objetos, sus documentos y los costes leídos están disponibles por la API y MCP con los mismos permisos. Una app de alquileres o el ERP puede hacer más (inquilinos, rentas, liquidación de gastos) y usar Docs para los papeles.
