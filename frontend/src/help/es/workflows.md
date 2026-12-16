# Flujos de trabajo y tareas

Los flujos de trabajo son una caja de herramientas: **cuando** ocurre algo **y** se cumplen las condiciones, **entonces** se ejecutan acciones. Configúralos en [Ajustes › Flujos de trabajo](/settings/workflows). Con varias personas, los administradores cambian los flujos compartidos.

- **Desencadenantes:** llega un documento, se archiva, se pone una etiqueta, se acerca una fecha, un ritmo (a diario, semanalmente, mensualmente), un botón, un **valor cambia** (a elegir: etiquetas, tipo, remitente, importe, una fecha, un campo propio…; guardar los mismos valores no es un cambio, y el propio cambio de un flujo nunca lo vuelve a iniciar).
- **Condiciones:** tipo, etiquetas, interlocutor, importe, vencimiento, estado, vía de entrada (*fuente*), **buzón** (el nombre del buzón del que vino un correo, p. ej. *Enviados*), texto y campos propios. Al *entrar un documento* el tipo a menudo solo está sugerido: para «buzón es Enviados y tipo es factura» usa *se archiva*.
- **Acciones:** añadir o quitar etiquetas, rellenar un campo (por ejemplo today, today+14, la sugerencia), recordar (con un campo **Para**: personas, un espacio, un grupo o el espacio del documento, ver [Recordatorios](/help/reminders)), escribir en el registro.
- Los **botones** (por ejemplo «Pagado») aparecen en cada documento al que se ajustan sus condiciones, también como enlace en los recordatorios.
- Plantillas de serie: *Detectar factura, Recordar antes del vencimiento, Pagado*; desactivadas *Documentos sin procesar* y *Destruir papel*.
- **Aplicar a los documentos existentes** (en un flujo guardado) ejecuta sus acciones en los documentos ya presentes que cumplen sus condiciones: primero una vista previa, luego un lote que se puede deshacer; no se envían mensajes por documentos antiguos, un paso de recordatorio solo pone su etiqueta de tarea.
