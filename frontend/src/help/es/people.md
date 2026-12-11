# Personas, espacios, administración

Cada persona tiene un **espacio personal**; las **entidades** (hogar, empresa) tienen miembros. Cada espacio se puede compartir para leer o para escribir, y cada documento pertenece a un espacio. Ajustes: [General](/settings).

## Inicio de sesión

- **Sin inicio de sesión** (`DOCS_AUTH=none`, configuración `examples/single.env`): Docs funciona para una sola persona, solo en esta máquina.
- **Con inicio de sesión** (`DOCS_AUTH=local`): cada persona tiene un usuario y una contraseña. `DOCS_ADMIN_LOGIN` y `DOCS_ADMIN_PASSWORD` en `.env` crean el primer administrador (una sola vez; después cambia la contraseña en Docs). Sin ellos, Docs no arranca con inicio de sesión.
- Contraseña olvidada: `docker compose exec docs python -m app.auth set-password <login>`.

## Administración

Los administradores ven el grupo **Administración** en Ajustes: [Personas](/settings/people) (crear, rol, activo), [IA](/settings/ai), [Copias de seguridad](/settings/backup) e [Importar](/settings/import). Reciben los avisos sobre copias de seguridad e integridad. Siempre queda al menos un administrador activo.
