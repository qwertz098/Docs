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

Si no se puede acceder a Docs (VPN desactivada, sin red), la app se abre igualmente, pregunta por la VPN y escanea a través de la entrada.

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

## Personas con Authelia

Nadie edita archivos: Docs gestiona las personas y escribe él mismo la lista de usuarios de Authelia.

- **Primer administrador:** desde `.env` en el primer arranque.
- **Crear, desactivar, hacer administrador:** [Ajustes › Personas](/settings/people), como siempre. Desactivada significa que ya no puede iniciar sesión, ni en la tarjeta de inicio de sesión ni a través de Authelia; las sesiones abiertas terminan.
- **Contraseña:** una sola contraseña para ambas vías. Un cambio, o un restablecimiento por parte de un administrador (contraseña de un solo uso), vale para las dos a la vez.
- **Segundo factor:** cada persona lo configura en la página de Authelia (enlace en [Ajustes › General](/settings)). Sin correo, los administradores encuentran los códigos en Ajustes › Personas › **Mensajes de inicio de sesión** y los entregan en persona.
- **En Docs:** espacios, entidades, membresías, administradores. **En Authelia:** el segundo factor y el inicio de sesión desde fuera.
- **Otros servicios:** Authentik (como en la Werkbank) con `DOCS_AUTH_PROXY=external` y `DOCS_FORWARD_AUTH=authentik`; las personas se gestionan entonces en Authentik y Docs incorpora a cada una en su primera visita. Un directorio de usuarios con interfaz web como LLDAP (contenedor propio) puede estar detrás de Authelia o Authentik.

## Nginx Proxy Manager

Perfil `npm` (plantilla `exposed-npm.env`), se gestiona en el navegador en `http://127.0.0.1:81` en la máquina (desde otro sitio: `ssh -L 81:127.0.0.1:81 <máquina>`). Su primer inicio de sesión `admin@example.com` / `changeme` es de conocimiento público: cambia enseguida correo y contraseña. Luego tres proxy hosts, cada uno con «Request a new SSL Certificate», «Force SSL» y «HSTS», y en *Advanced* el texto del archivo de la carpeta `npm/`:

| Host | Reenviar a | Advanced |
|---|---|---|
| app | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| entrada | `intake`, 8091 | `intake-advanced.conf` |

NPM sirve todos los hosts en su puerto público 443; un host para la red doméstica también sería accesible desde internet. En casa usa la dirección de Authelia, o elige Caddy, que sirve la red doméstica en un puerto propio.

## Compartir desde el móvil

- **Android:** la app instalada aparece en el menú de compartir; los archivos compartidos llegan a la bandeja. Tienes que haber iniciado sesión; si no, Docs te pide que inicies sesión y vuelvas a compartir.
- **iPhone:** Apple no deja entrar a las aplicaciones web en el menú de compartir. Ayuda un atajo: en la app *Atajos* crea uno, activa «Mostrar en la hoja de compartir» (archivos, imágenes, PDF), acción *Obtener contenido de URL*: URL = tu enlace de entrada + `/capture`, método *POST*, cuerpo de la solicitud *Formulario*, campo `pdf` de tipo *Archivo* = *Entrada del atajo*. Así «Docs» aparece en el menú de compartir, también sin VPN.
