# IA y agente (suscripción)

En [Ajustes › IA](/settings/ai) eliges un servicio para cada tarea: **sugerencias, preguntas, reconocimiento de texto, búsqueda semántica**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio.
- **Agente (suscripción):** Claude Code, Codex u OpenCode con tu suscripción en lugar de una clave de API. Se instala e inicia sesión directamente en los ajustes (terminal con un enlace en el que se puede hacer clic). El agente no tiene acceso a shell ni a archivos; con las herramientas de Docs actúa como la persona que pregunta, solo ve lo que ella puede ver y solo cambia cosas mediante propuestas. Una suscripción es personal.
- **Su propio contenedor:** con Compose, el agente se ejecuta en el contenedor `agent` (añade el perfil `agent` a `COMPOSE_PROFILES`), sin los datos, la base de datos ni el `.env` de Docs. Docs solo inicia allí los comandos fijos (ejecutar, instalar, iniciar sesión, cerrar sesión, estado); con las herramientas de Docs activadas, el agente solo llega a ellas con un token de corta duración. Sin Compose (para probar, Windows) se ejecuta dentro de Docs, junto a sus datos; la página de ajustes lo indica.
- Los servicios fuera de tu red solo funcionan después de que confirmes que el contenido de los documentos se envía allí.
