# Contratos y cuentas

En [Contratos y cuentas](/accounts) Docs reúne lo que pertenece a un contrato: **cuenta, préstamo, pensión, seguro, ahorro**.

- **Documentos:** todo lo que menciona el número de contrato o el IBAN le pertenece automáticamente; otros se pueden vincular a mano.
- **Historial:** valores de los documentos: saldo de cada extracto, pensión prevista de cada informe anual, deuda pendiente de cada extracto anual del préstamo, valor de rescate. No se calcula nada; los valores sacados del texto son **propuestas** (punto hueco en el gráfico), los saldos de archivos de extractos se confirman al momento.
- **Plazos:** la fecha de preaviso y el fin del contrato van al calendario del móvil y se convierten en recordatorios.

## Cuentas

Las cuentas son contratos del tipo «cuenta». Su valor es el **último saldo conocido** según un extracto. Los movimientos vienen de **ficheros de extracto** (CAMT.053/052, MT940, CSV de la banca online). Docs nunca se conecta a un banco.

- Tras una importación, Docs propone qué movimiento corresponde a qué factura abierta (importe y moneda, número de factura, referencia de pago, IBAN, nombre, fecha). **Solo propuestas:** tú confirmas y la factura queda pagada.
- «Sin justificante» muestra movimientos sin recibo; vincula uno o márcalo como «no necesita justificante».
- **Transferir:** marca facturas abiertas, revísalas, crea un fichero **pain.001** y súbelo a tu banca online. Los ficheros SEPA son **solo en euros**.
- **Comprobado antes de que lo recibas:** cada archivo pain.001 (versión 09 o 03, apunte individual o agrupado, inmediato) se comprueba con las reglas del esquema ISO 20022 y las reglas SEPA del EPC y de la banca alemana: orden de los elementos, formato de IBAN y BIC, importes, longitudes de texto, juego de caracteres SEPA, euro, sumas. Un archivo que no las cumple no se ofrece. Los archivos XSD oficiales no pueden distribuirse con Docs; un administrador puede ponerlos en la carpeta `DOCS_PAIN_XSD_DIR` (por defecto `xsd` en la carpeta de datos) y Docs también valida con ellos. Aún falta una prueba con un banco real: revisa el primer archivo en tu banca en línea antes de enviarlo.
- **Esquemas oficiales** (descárgalos tú mismo y ponlos en `DOCS_PAIN_XSD_DIR`): el [catálogo de mensajes ISO 20022](https://www.iso20022.org/iso-20022-message-definitions) para pain.001.001.09, el [archivo de mensajes ISO 20022](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive) para pain.001.001.03, las [guías de la transferencia SEPA](https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook) (EPC132-08) y de la [transferencia inmediata SEPA](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp) (EPC122-16) del EPC, y el [Anlage 3 del acuerdo DFÜ](https://www.ebics.de/de/datenformate) de la banca alemana. [Ajustes › Códigos bancarios](/settings/bank-codes) muestra los mismos enlaces y qué archivos de esquema encontró Docs.
- **Código QR** junto a cada factura abierta para la app bancaria: el **GiroCode** para pagos en euros, la **QR-factura suiza** para CHF o EUR a un IBAN de Suiza o Liechtenstein (la dirección del beneficiario y la referencia QR o RF se introducen una vez en la factura). **Leer código QR** lleva al bloque de pago una QR-factura o un GiroCode impreso en la factura escaneada.
- **Comprobación del IBAN** para todos los países con IBAN, sin conexión: longitud, estructura y dígitos de control; en 13 países (p. ej. Francia, Italia, España, Bélgica, Polonia) también el dígito de control del número de cuenta. El nombre del banco y el BIC vienen del directorio bancario integrado (Alemania, Austria, Suiza, Francia, Italia, España, Países Bajos, Bélgica, Reino Unido y otros). Para IBAN alemanes, un administrador puede subir el fichero de códigos bancarios del Bundesbank (TXT de bundesbank.de) en [Ajustes › Códigos bancarios](/settings/bank-codes); prevalece y añade la localidad. Docs también revisa tu historial y avisa cuando un interlocutor conocido tiene de repente un IBAN nuevo. La verificación real del beneficiario la hace tu banco.

## Monedas

Cada cuenta y cada contrato tiene una **moneda** (EUR, CHF, GBP, …). Los importes se muestran con su moneda en el formato de tu idioma. Los movimientos conservan la moneda del extracto.

## CSV de cualquier banco

Cada banco escribe su CSV de forma distinta. Docs reconoce formatos habituales de Alemania, Austria, Suiza, Francia, Países Bajos, Italia y España. Ante un formato desconocido muestra las primeras filas y pregunta una vez qué columna es la fecha, el importe (o cargo y abono), el nombre, el IBAN, el concepto y la referencia, cómo se escriben fechas e importes, el separador y la línea de encabezado. Docs **recuerda las columnas por cuenta**; «Olvidar las columnas CSV» si el banco cambia su exportación.

## País y año fiscal

En [Ajustes](/settings) › País indicas dónde declaras tus impuestos (sin ajuste, Docs lo toma de tu idioma). Las vistas «Impuestos del año pasado» e «Impuestos de este año» siguen su **año fiscal**: Reino Unido desde el 6 de abril, Australia desde el 1 de julio, Nueva Zelanda, India y Hong Kong desde el 1 de abril, Sudáfrica desde el 1 de marzo, en el resto el año natural.

## Separador decimal y formato de fecha

Docs lee el separador decimal y el formato de fecha de los datos, también para un formato desconocido, y los rellena. Un importe debe encajar con el separador decimal: el otro signo solo puede agrupar los miles de tres en tres (`1.044,70` con coma decimal, `1,044.70` con punto decimal); todo lo demás se rechaza, de modo que un ajuste erróneo nunca guarda un importe erróneo. Los valores que se pueden leer de dos maneras (`1.044` solo) y las fechas que encajan con dos formatos (`01/02/2026`) se marcan en la vista previa, y la importación espera a que confirme el separador decimal o el formato de fecha; una plantilla de país los decide.
