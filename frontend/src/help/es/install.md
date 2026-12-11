# App en el móvil

Docs es una aplicación web (PWA): ábrela en el navegador y elige **Añadir a pantalla de inicio**. Instalarla requiere **https**: en casa, la dirección de Caddy con su certificado raíz en el móvil; ver [Accesible desde fuera](/help/reach).

- **En casa:** abre la dirección en la red doméstica e instala; fuera de casa los escaneos esperan en el móvil.
- **Fuera de casa** con VPN, o a través de Authelia cuando la app está en internet: la app completa en todas partes.
- **App de entrada:** tu enlace de entrada como app propia: solo escanear y enviar.
- En el móvil: abajo Bandeja, Documentos, Escanear, Tareas y **Más** (contratos y cuentas, ajustes, ayuda, **Subir archivos** y los escaneos en espera, si los hay).
- **Escaneos en espera:** los que aún no han llegado a Docs aparecen con el motivo en [Escanear](/scan); su número se ve en Escanear en la barra. Para cada uno: reintentar, guardar como PDF o eliminar.

## En el servidor

El contenedor de Docs funciona como el usuario 10001. Las carpetas de la máquina en las que escribe (la carpeta del escáner, `./consume`, y la de copias de seguridad, `./backups`) deben pertenecer a ese usuario; si no, las copias de seguridad y «mover tras recoger» fallan. Una vez, en la carpeta de Docs:

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Monta un recurso compartido de NAS con `uid=10001`. Las carpetas de importación solo tienen que ser legibles.
