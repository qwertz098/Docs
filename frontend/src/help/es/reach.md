# Accesible desde fuera

![Vías de entrada: puertos y direcciones, proxy inverso, Docs, servicios, servicios en la nube](/help/architecture.png)

Regla: **abrir lo menos posible.** Docs en sí se queda en la red doméstica; solo sale fuera lo que necesitas.

| Configuración | Abierto a internet | Docs fuera de casa |
|---|---|---|
| `single.env` | nada | – (solo esta máquina) |
| `team-ocr.env` | nada | a través de tu VPN |
| `team-full.env` | 443 entrada, 25 correo | a través de tu VPN; escanear y el correo también sin ella |
| + `DOCS_REQUIRE_2FA=1` | 443 toda la app | en cualquier sitio, con llave de acceso o código |

## Fuera de casa con una VPN (recomendado)

La VPN la configuras tú; Docs no necesita nada para ello:

- **Fritzbox / router con WireGuard:** en la Fritzbox, «VPN (WireGuard)», conecta el móvil con el código QR. El móvil puede activar la VPN por sí mismo siempre que no esté en el wifi de casa.
- **Tailscale o Headscale:** ningún puerto abierto; la app en el móvil y en la máquina Docker, y listo.

La app solo se instala por **https** (la cámara en directo también lo necesita). En casa funciona con Caddy (`tls internal`, perfil `caddy`) o con el certificado propio de Tailscale.

Si no se puede acceder a Docs (VPN desactivada, sin red), la app se abre igualmente, pregunta por la VPN y escanea a través de la entrada.

## Solo la entrada, pública

El puerto de entrada recibe escaneos y archivos y no muestra nada: es lo único que tiene que estar abierto sin VPN:

1. En `.env`: perfiles `intake,caddy` (o `intake,npm`), `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INTAKE_BIND=127.0.0.1`, `DOCS_TRUSTED_PROXIES=172.16.0.0/12`, `DOCS_INBOX_TOKEN=` (largo, aleatorio), `DOCS_INTAKE_URL=https://in.your-domain.com`.
2. En el DNS: `in.your-domain.com` → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina Docker.
3. Caddy obtiene el certificado por sí mismo. Tu enlace personal está en [Ajustes › Fuentes](/settings/sources).

## Caddy

Perfil `caddy`, reglas en `caddy/Caddyfile`: la entrada pública y la app (`DOCS_LAN_HOST`) solo para direcciones de la red doméstica. No hay que configurar nada más que las dos direcciones en `.env`.

## Nginx Proxy Manager

Perfil `npm`, se gestiona en el navegador en `http://<machine>:81` (primer inicio de sesión `admin@example.com` / `changeme`; cámbialo enseguida):

1. *Hosts › Proxy Hosts › Add*: dominio `in.your-domain.com`, reenvío `http`, host `intake`, puerto `8091`.
2. *SSL*: «Request a new SSL Certificate», «Force SSL», «HTTP/2».
3. *Advanced*: `client_max_body_size 100m;`
4. Para la app en la red doméstica, un segundo proxy host → `docs`, puerto `8080`, con una *Access List* que solo permita la red doméstica.

## Toda la app, pública

Solo con un segundo factor: `DOCS_AUTH=local` y `DOCS_REQUIRE_2FA=1`. Así, cada inicio de sesión necesita la contraseña **y** una llave de acceso o un código (ver [Personas](/help/people)). En el proxy, publica la app como la entrada (sin la limitación a la red doméstica). No están previstos túneles a través de otros servicios (p. ej. Cloudflare): rompen el cifrado.

## Compartir desde el móvil

- **Android:** la app instalada aparece en el menú de compartir; los archivos compartidos llegan a la bandeja.
- **iPhone:** Apple no deja entrar a las aplicaciones web en el menú de compartir. Ayuda un atajo: en la app *Atajos* crea uno, activa «Mostrar en la hoja de compartir» (archivos, imágenes, PDF), acción *Obtener contenido de URL*: URL = tu enlace de entrada + `/capture`, método *POST*, cuerpo de la solicitud *Formulario*, campo `pdf` de tipo *Archivo* = *Entrada del atajo*. Así «Docs» aparece en el menú de compartir, también sin VPN.
