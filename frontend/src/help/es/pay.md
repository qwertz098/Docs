# Pagar y ficheros bancarios

Los contratos y el dinero son cosa del ERP: Docs es el lugar donde están los papeles. Un documento se vincula a un contrato con una **etiqueta** (por ejemplo «Seguro del coche»); Docs no lleva contratos, cuentas ni apuntes propios. Lo que pertenece al documento se queda en Docs.

## Pagar una factura

- **Reconocido en el documento:** vencimiento, importe, IBAN y beneficiario se leen y se ofrecen como sugerencias en la bandeja; los plazos pueden convertirse en [recordatorios](/help/reminders).
- **Código QR para la app del banco** junto a cada factura pendiente: el **GiroCode** para pagos en euros y la **factura QR suiza** para CHF o EUR a un IBAN de Suiza o Liechtenstein (la dirección del beneficiario y la referencia QR o RF se introducen una vez en la factura). Beneficiario, IBAN, importe y concepto se pueden cambiar en el recuadro; el código se actualiza al momento. **Leer código QR** pasa al recuadro una factura QR o un GiroCode impreso en la factura escaneada.
- **Comprobación del IBAN** para todos los países IBAN, sin conexión: longitud, estructura y dígitos de control; para 13 países (p. ej. Francia, Italia, España, Bélgica, Polonia) también el dígito de control del número de cuenta. El nombre del banco y el BIC salen del directorio bancario integrado (Alemania, Austria, Suiza, Francia, Italia, España, Países Bajos, Bélgica, Reino Unido y más). Para IBAN alemanes, un administrador puede subir el fichero de códigos bancarios del Bundesbank (TXT de bundesbank.de) en [Administración › Códigos bancarios](/admin/bank-codes); tiene prioridad y añade la localidad.
- **Comprobación ligera del beneficiario:** Docs compara con los beneficiarios de tus propias facturas y avisa si un interlocutor conocido tiene de pronto un IBAN nuevo, o un IBAN conocido otro nombre. La comprobación real del beneficiario la hace tu banco.

Docs no paga ni contabiliza nada: pagas en la app de tu banco y la etiqueta «pagado» (o el botón de flujo de trabajo «Pagado») marca la factura.

## Los ficheros bancarios son documentos

Los extractos y ficheros de pagos que vienen del banco o van a él se quedan en Docs como documentos:

- **Extracto bancario:** camt.053 y camt.052 (XML), MT940 (`.sta`) y CSV de la banca online (los formatos habituales de bancos alemanes, austriacos, suizos, franceses, neerlandeses, italianos y españoles).
- **Fichero de pagos:** pain.001 (transferencias SEPA), por ejemplo generado por el ERP.

Docs los reconoce al guardarlos y fija el tipo de documento con la **cuenta (IBAN)**, el **periodo** o la **fecha de ejecución**, el **total** (uno por moneda, nunca sumados) y el **número de movimientos**: se pueden buscar y etiquetar como cualquier otro documento. Al abrirlos se muestran como **tabla** (fecha, importe, contraparte, concepto) en vez de XML o CSV; el fichero original queda a un clic. Un CSV con un formato que Docs no conoce sigue siendo un documento CSV normal. Docs no contabiliza ni concilia nada.

## Facturas electrónicas

Una **factura electrónica** – una XRechnung (XML) o un PDF con los datos de la factura adjuntos (ZUGFeRD, Factur-X) – trae sus valores: número, fecha de la factura, vencimiento, importes bruto, neto y del impuesto con la moneda, el vendedor con su NIF-IVA e IBAN, las referencias del comprador y del pedido, y si es una factura o una nota de crédito. Docs los ofrece como valores **de la factura electrónica**, por delante de lo que lee en el texto: archivar en la pila los aplica, y en el documento **Aplicar** rellena lo que aún está vacío; un valor que hayas puesto tú siempre se queda. Una XRechnung sin PDF se muestra como **tabla** de sus líneas, impuestos y totales; un PDF conserva sus páginas y muestra debajo los datos de la factura electrónica. Avisos como «El neto más el impuesto no da el importe bruto» aparecen en el documento, en tu idioma. Docs no contabiliza nada. Para ver, descargar y enviar, Docs compone una XRechnung sin PDF como un **PDF** legible: vendedor, destinatario, líneas, impuestos, totales, pago y las observaciones. Cada página indica que Docs la creó a partir del XML; el archivo XML sigue siendo el original y es la factura que vale (**Original** lo descarga).

## Monedas

Cada factura conserva su **moneda** (EUR, CHF, GBP, …); los importes se muestran con ella en el formato de tu idioma. El GiroCode es solo para euros; la factura QR suiza admite CHF y EUR.

## País y año fiscal

En [Ajustes](/settings) › País indicas dónde declaras tus impuestos (sin ajuste, Docs lo deduce de tu idioma). Las vistas «Impuestos del año pasado» e «Impuestos de este año» siguen su **año fiscal**: Reino Unido desde el 6 de abril, Australia desde el 1 de julio, Nueva Zelanda, India y Hong Kong desde el 1 de abril, Sudáfrica desde el 1 de marzo, en el resto el año natural. Un IBAN de otro país recibe la nota «cuenta en el extranjero».
