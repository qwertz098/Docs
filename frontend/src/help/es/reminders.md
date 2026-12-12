# Recordatorios

En [Ajustes › Recordatorios](/settings/reminders) eliges dónde te llegan los recordatorios: correo electrónico, push al móvil, Telegram, WhatsApp, ntfy, webhook. También hay una **suscripción de calendario** para el móvil con todos los vencimientos pendientes y los plazos de los contratos.

- Telegram, WhatsApp, ntfy y los webhooks pasan por servidores de terceros; por eso los mensajes allí son **breves** por defecto (sin título, importe ni nombres).
- Quién recibe un recordatorio se indica en su campo **Para** (ver abajo); cada persona lo recibe por sus propios canales, en el idioma en que usa Docs (elegido en Ajustes › General; mientras tanto, el idioma de la instalación, `DOCS_LANGUAGE`).
- Una copia de seguridad programada que falla también llega así a los administradores.
- La dirección del calendario es la llave de estas fechas: guárdala para ti. Vale un año (la página muestra hasta cuándo); **Nueva dirección del calendario** crea otra en cualquier momento y la anterior deja de funcionar al instante.

## Recordatorios en un documento

En cada documento, **Recordar** programa un recordatorio para un día: con un mensaje breve y el campo **Para**. Docs lo envía ese día a partir de las 8. Una respuesta a una carta puede traer su propio recordatorio del plazo.

## Para: a quién llega un recordatorio

El campo **Para** existe en los recordatorios de un documento, en el paso «Recordar» de los flujos de trabajo y en los plazos de los contratos.

- **Personas:** usted y las personas con las que comparte un espacio (administradores: todas).
- **Un espacio:** o bien *todos los que pueden leer*, o bien *solo quienes pueden escribir*.
- **Un grupo:** sus miembros.
- **El espacio del documento** (flujos de trabajo): las personas del espacio en el que está el documento.
- Vacío: quien lo creó. Los flujos que trae Docs y los plazos de contrato sin destinatario llegan, como antes, a todos los que pueden escribir en el espacio.

Docs determina los destinatarios al enviar: quien haya dejado un grupo o un espacio para entonces no recibe nada; quien se haya unido, sí. Quien aparece dos veces (directamente y por un grupo) lo recibe una sola vez. Solo se informa a las personas que pueden leer el documento; una persona sin derecho de lectura se rechaza ya al guardar. Para recordar a otros hace falta derecho de escritura en el espacio del documento; para recordarse a uno mismo basta el de lectura. Los agentes solo proponen recordatorios.
