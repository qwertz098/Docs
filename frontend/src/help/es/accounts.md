# Contratos y cuentas

En [Contratos y cuentas](/accounts) Docs reúne lo que pertenece a un contrato: **cuenta, préstamo, pensión, seguro, ahorro**.

- **Documentos:** todo lo que menciona el número de contrato o el IBAN le pertenece automáticamente; otros se pueden vincular a mano.
- **Historial:** valores de los documentos: saldo de cada extracto, pensión prevista de cada informe anual, deuda pendiente de cada extracto anual del préstamo, valor de rescate. No se calcula nada; los valores sacados del texto son **propuestas** (punto hueco en el gráfico), los saldos de archivos de extractos se confirman al momento.
- **Plazos:** la fecha de preaviso y el fin del contrato van al calendario del móvil y se convierten en recordatorios.

## Cuentas

Las cuentas son contratos de la clase «cuenta». Su valor es el **último saldo conocido** de un extracto. Los movimientos vienen de **archivos de extractos** (CAMT.053/052, MT940, CSV de la banca online). Docs nunca se conecta a un banco.

- Después de una importación, Docs propone qué movimiento corresponde a qué factura pendiente (importe, número de factura, IBAN, nombre, fecha). **Solo son propuestas:** tú confirmas y entonces la factura queda pagada.
- «Sin documento» muestra los movimientos a los que les falta un justificante; vincula uno o márcalo como «No necesita documento».
- **Transferencia:** marca las facturas pendientes, revísalas, crea un archivo **pain.001** y súbelo a tu banca online.
- **GiroCode:** un código QR junto a cada factura pendiente para la app del banco.
- **Comprobación del IBAN:** dígitos de control, longitud, banco (para IBAN alemanes, del archivo de códigos bancarios del Bundesbank – el archivo TXT de bundesbank.de, que un administrador sube en [Ajustes › Códigos bancarios](/settings/bank-codes); sin él los IBAN se comprueban igual, solo faltan el nombre del banco y el BIC) y tu historial: Docs avisa cuando un remitente conocido tiene de repente un IBAN nuevo. La comprobación real del beneficiario la hace tu banco.
