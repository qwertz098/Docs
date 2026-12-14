# App en el móvil

Docs es una aplicación web (PWA): ábrela en el navegador y elige **Añadir a pantalla de inicio**. Instalarla requiere **https**: en casa, la dirección de Caddy con su certificado raíz en el móvil; ver [Accesible desde fuera](/help/reach).

- **En casa:** abre la dirección en la red doméstica e instala; fuera de casa los escaneos esperan en el móvil.
- **Fuera de casa** con VPN, o a través de Authelia cuando la app está en internet: la app completa en todas partes.
- **App de entrada:** tu enlace de entrada como app propia: solo escanear y enviar.
- En el móvil: abajo Bandeja, Documentos, Escanear, Tareas y **Más** (objetos, ajustes, ayuda, **Subir archivos** y los escaneos en espera, si los hay).
- **Escaneos en espera:** los que aún no han llegado a Docs aparecen con el motivo en [Escanear](/scan); su número se ve en Escanear en la barra. Para cada uno: reintentar, guardar como PDF o eliminar.

## En el servidor

El contenedor de Docs funciona como el usuario 10001. Las carpetas de la máquina en las que escribe (la carpeta del escáner, `./consume`, y la de copias de seguridad, `./backups`) deben pertenecer a ese usuario; si no, las copias de seguridad y «mover tras recoger» fallan. Una vez, en la carpeta de Docs:

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Monta un recurso compartido de NAS con `uid=10001`. Las carpetas de importación solo tienen que ser legibles.

**Páginas web y archivos de Office como PDF (opcional):** añade el perfil `render` a `COMPOSE_PROFILES` y pon `DOCS_RENDER_URL=http://gotenberg:3000` en `.env`. Gotenberg se ejecuta entonces en su propio contenedor sin internet; *Estado* en la barra lateral muestra si es accesible.

## Aplicación de escritorio

Para Windows, Linux y macOS hay también una [aplicación de escritorio](/help/desktop) con carpeta vigilada, *Enviar a › Docs*, escáner e icono en el área de notificación. En el primer inicio eliges:

- **Conectar con un servidor Docs**: Docs funciona en un servidor o NAS (esta página); la aplicación es un cliente. Para varias personas y acceso desde cualquier lugar.
- **Solo este equipo**: la aplicación inicia su propio Docs, sin servidor, Docker ni inicio de sesión. Para probarlo o para una persona en un PC. Reconocimiento de texto con Tesseract; IA solo a través de un proveedor que elijas o tu agente de suscripción, sin modelos de IA en el PC. Más tarde puedes [pasar a un servidor](/help/desktop#pasar-a-un-servidor) con un juego de copia.
