# Accesible desde fuera

![Vías de acceso: puertos y direcciones, proxy inverso, servicio de inicio de sesión, Docs, servicios, servicios en la nube](/help/architecture.png)

Principio: **abrir lo menos posible.** Cada puerto se publica solo en la dirección indicada para él en `.env`. Docker pasa por alto el cortafuegos de la máquina (las reglas de ufw no se aplican), así que esa dirección es el límite real: nunca `0.0.0.0` para la app.

| Configuración | Abierto a internet | Fuera de casa |
|---|---|---|
| `single.env` | nada | – |
| `team-lan.env` | nada | VPN |
| `team-full.env` | 443 entrada, 25 correo | VPN; entrada, correo |
| `exposed-caddy.env` | 443 app con Authelia | en todas partes |
| `exposed-npm.env` | 443 app con Authelia | en todas partes |

## Cómo encajan las piezas

La imagen de arriba, de fuera hacia dentro:

- **Puertos:** cada uno tiene su propia dirección en `.env`: 443 (y 80) para los sitios públicos del proxy, 8443 para el sitio de la red doméstica en la dirección LAN, 25 para el receptor de correo. El puerto propio de la app (8090) y el puerto de entrada (8091) se quedan en `127.0.0.1`.
- **Proxy inverso:** Caddy o Nginx Proxy Manager recibe el https y lo pasa a Docs – para la app pública solo después de que Authelia dijo que sí, junto con el secreto compartido `DOCS_PROXY_SECRET`.
- **Docs** sirve la app, la API, MCP para las herramientas de IA y las subidas de la aplicación de escritorio. El puerto de entrada y el receptor de correo no tienen red hacia Docs: entregan los archivos por un socket Unix que solo acepta entradas. El contenedor del agente llega a Docs del mismo modo, por su propio socket y con una clave de corta duración.
- **Dentro:** el sandbox, el antivirus y el lector de IA están en una red sin internet; solo Docs llega a la base de datos. Los servicios fuera de tu red (proveedores de IA, Microsoft 365, WebDAV, buzones) solo se usan donde los configuras.
- Cada ajuste es una línea en `.env`; la lista completa está en `.env.example` y en el README.

## En la red doméstica (Caddy)

Docs solo inicia sesión por **https**; por http simple hacia el servidor responde «se requiere https». Caddy (perfil `caddy`) da a la red doméstica su propia dirección:

1. En `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` y `DOCS_LAN_BIND=` la dirección de esta máquina en la red doméstica (`hostname -I`, por ejemplo `192.168.178.20`).
2. En el DNS del router (o en el archivo hosts de cada dispositivo): `docs.home.arpa` → esa dirección.
3. Abre `https://docs.home.arpa:8443`. El certificado procede de la autoridad de certificación propia de Caddy; instala una vez su certificado raíz en cada dispositivo. Obtenlo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Ajustes › Seguridad › Instalar certificado › Certificado de CA*; iPhone: abre el archivo, instala el perfil y actívalo en *General › Información › Ajustes de confianza de certificados*; Windows y macOS: impórtalo como entidad raíz de confianza.

Este sitio tiene su propio puerto (8443), publicado solo en la dirección de la red local. No se fía de la dirección del cliente: detrás de Docker rootless, Docker Desktop, Podman o IPv6, cualquier conexión puede parecer que viene de la red doméstica.

Solo en una red en la que confíes plenamente: `DOCS_INSECURE_COOKIE=1` permite iniciar sesión por `http://<máquina>:8090` simple; la contraseña y la sesión se pueden leer entonces por el camino.

## Fuera de casa con VPN

La VPN la configuras tú; Docs no necesita nada para ello:

- **Fritzbox / router con WireGuard:** en la Fritzbox «VPN (WireGuard)», conecta el móvil con un código QR. El móvil puede activar la VPN por sí solo cuando no está en la wifi de casa.
- **Tailscale o Headscale:** en el móvil y en la máquina Docker. El sitio de la red doméstica escucha solo en la dirección local: haz que la máquina anuncie la red doméstica como ruta de subred, o pon en `DOCS_LAN_BIND` su dirección de Tailscale.

Si no se puede acceder a Docs (VPN desactivada, sin red), la app se abre igualmente y pregunta por la VPN. Los escaneos esperan en el dispositivo; si la entrada es pública (`DOCS_INTAKE_URL`), la app también los intenta por tu enlace de entrada personal, y el aviso solo dice que llegan allí cuando uno ya ha llegado.

## Solo la entrada, pública

El puerto de entrada recibe escaneos y archivos con un código personal y no muestra nada:

1. En `.env`: perfiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (largo, aleatorio), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.
2. En el DNS: `in.your-domain.com` → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina Docker.
3. Caddy obtiene el certificado por sí mismo. Tu enlace personal está en [Ajustes › Fuentes](/settings/sources).

El puerto de entrada en sí se queda en `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy llega a él. Nunca está detrás del servicio de inicio de sesión: el código personal es la llave.

## Toda la app en internet (Authelia)

Solo con un servicio de inicio de sesión delante: **Authelia** (perfil `authelia`) pide la contraseña **y** un segundo factor (app de autenticación o llave de acceso) antes de que se pueda llegar a nada de Docs. En casa sigue la tarjeta de inicio de sesión de Docs: la misma cuenta, la misma contraseña.

1. Parte de `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, los hosts `DOCS_APP_HOST` (la app) y `DOCS_AUTH_HOST` (la página de Authelia) bajo un mismo dominio `DOCS_AUTH_DOMAIN`, y además `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.
2. DNS de ambos hosts → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina. Después `docker compose up -d`; las claves de Authelia se crean solas.
3. Abre la dirección de la app, inicia sesión en la página de Authelia como administrador y configura el segundo factor. Authelia envía un código de confirmación: por correo si `DOCS_AUTH_SMTP_*` está definido; si no, a un archivo; el primero de todos lo lees en el servidor con `docker compose exec docs cat /authelia/notify/notification.txt`.

Sin servicio de inicio de sesión (`DOCS_FORWARD_AUTH=off`), el sitio público rechaza todas las peticiones. Los túneles a través de servicios ajenos (p. ej. Cloudflare) no están previstos: rompen el cifrado.

**Dos cosas protegen el acceso:**

- `DOCS_PROXY_SECRET` (créalo con `openssl rand -hex 32`): solo el paso de inicio de sesión de Caddy o NPM lo envía a Docs, y Docs solo acepta a una persona del proxy junto con él. Un host de proxy sin el fragmento de Authelia muestra entonces la tarjeta de inicio de sesión en lugar de entregar la cuenta de alguien. Sin el secreto, Docs no arranca en esta configuración.
- Un dominio propio para Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con el portal en `auth.docs.example.com`. Cada sitio bajo el dominio de la cookie recibe la cookie de inicio de sesión de Authelia, así que no uses `example.com` si allí funcionan otras cosas.

**Cuánto dura un inicio de sesión:** `DOCS_AUTH_INACTIVITY` (por defecto 1h sin peticiones), `DOCS_AUTH_EXPIRATION` (12h como máximo), `DOCS_AUTH_REMEMBER_ME` (3d con «recordarme»; `-1` lo desactiva). Cuando un inicio de sesión ha caducado, la app instalada va sola a la página de Authelia y después vuelve a la página en la que estaba.

**Enlaces con clave propia:** la suscripción al calendario (`/calendar/…`) y los botones de los recordatorios (`/act/…`) pasan por delante de Authelia, para que el calendario del teléfono pueda obtener los vencimientos desde fuera. Docs firma estos enlaces y caducan; quien tenga uno puede usarlo: renueva el enlace del calendario en [Ajustes › Recordatorios](/settings/reminders) si ha caído en malas manos. Unas semanas antes de que caduque el enlace del calendario, Docs te lo recuerda.

## Personas con Authelia

Nadie edita archivos: Docs gestiona las personas y escribe él mismo la lista de usuarios de Authelia.

- **Primer administrador:** desde `.env` en el primer arranque.
- **Crear, desactivar, hacer administrador:** [Administración › Personas](/admin/people), como siempre. Desactivada significa que ya no puede iniciar sesión, ni en la tarjeta de inicio de sesión ni a través de Authelia; las sesiones abiertas terminan.
- **Contraseña:** una sola contraseña para ambas vías. Un cambio, o un restablecimiento por parte de un administrador (contraseña de un solo uso), vale para las dos a la vez.
- **Segundo factor:** cada persona lo configura en la página de Authelia (enlace en [Ajustes › General](/settings)). Sin correo, los administradores encuentran los códigos en Administración › Personas › **Mensajes de inicio de sesión** y los entregan en persona.
- **En Docs:** espacios, entidades, membresías, administradores. **En Authelia:** el segundo factor y el inicio de sesión desde fuera.
- **Dirección de correo:** necesaria para cada persona, porque Authelia envía allí los códigos del segundo factor.
- **Restablecer, desactivar, «Cerrar sesión en todas partes»:** Docs también termina las sesiones de Authelia que ha visto. Límite: Authelia no le dice a Docs cuándo inició sesión una sesión; Docs se guía por cuándo la vio por primera vez. Una sesión que antes nunca llegó a Docs, y su uso en otros sitios bajo el mismo dominio de cookie, duran hasta que Authelia las termine: mantén «recordarme» corto.
- **Otros servicios:** Authentik (como en la Werkbank) con `DOCS_AUTH_PROXY=external` y `DOCS_FORWARD_AUTH=authentik`; las personas se gestionan entonces en Authentik y Docs incorpora a cada una en su primera visita. Un directorio de usuarios con interfaz web como LLDAP (contenedor propio) puede estar detrás de Authelia o Authentik.

## Nginx Proxy Manager

Perfil `npm` (plantilla `exposed-npm.env`), se gestiona en el navegador en `http://127.0.0.1:81` en la máquina (desde otro sitio: `ssh -L 81:127.0.0.1:81 <máquina>`). Su primer inicio de sesión `admin@example.com` / `changeme` es de conocimiento público: cambia enseguida correo y contraseña. Luego tres proxy hosts, cada uno con «Request a new SSL Certificate», «Force SSL» y «HSTS», y en *Advanced* el texto del archivo de la carpeta `npm/`:

| Host | Reenviar a | Advanced |
|---|---|---|
| app | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| entrada | `intake`, 8091 | `intake-advanced.conf` |

El configurador de la página de inicio muestra estos proxy hosts con tus nombres y el texto de *Advanced* listo para copiar.

`docs-advanced.conf` también envía `DOCS_PROXY_SECRET` (`authelia-init` lo escribe para NPM a partir del `.env`). Úsalo en cada host de proxy hacia `docs` que pase por Authelia; un host sin él no puede nombrar a ninguna persona.

NPM sirve todos los hosts en su puerto público 443; un host para la red doméstica también sería accesible desde internet. En casa usa la dirección de Authelia, o elige Caddy, que sirve la red doméstica en un puerto propio.

## Compartir desde el móvil

Android: la app instalada y la app de entrada instalada aparecen en el menú de compartir (Chrome, Edge, Samsung Internet; no Firefox); lo compartido espera en el móvil hasta que Docs o el puerto de entrada estén accesibles. iPhone: un atajo que cada persona crea una vez con su propio enlace de entrada; solo necesita el puerto de entrada, sin VPN. Paso a paso: [Escanear con el móvil y el PC › Compartir desde el móvil](/help/scan#compartir-desde-el-movil).
