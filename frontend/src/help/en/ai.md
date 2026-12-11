# AI and agent (subscription)

Under [Settings › AI](/settings/ai) you choose a service per job: **suggestions, questions, text recognition, semantic search**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service.
- **Agent (subscription):** Claude Code, Codex or OpenCode with your subscription instead of an API key. Install and sign in right in the settings (terminal with a clickable link). The agent gets no shell and no files; with Docs' tools it works as the person asking, sees only what they may see, and changes are only proposals. A subscription is personal.
- **Its own container:** with Compose the agent runs in the container `agent` (add the profile `agent` to `COMPOSE_PROFILES`), without Docs' data, database or `.env`. Docs starts only the fixed commands there (run, install, sign in, sign out, status); with Docs' tools on, the agent reaches them only with a short-lived token. Without Compose (trying it out, Windows) it runs inside Docs, next to its data – the settings page says so.
- Services outside your network only run after you confirm that document contents go there.
## AI tools on this computer (desktop app)

The desktop app's own Docs brings no AI models: the choices are the outside providers, your own service (an Ollama or LM Studio you run yourself, as *own service*) and the agents with your subscription – the Compose services are not offered there.

With the [desktop app](/help/desktop) in the mode *Only this computer*, local AI tools reach Docs through MCP at `http://127.0.0.1:<port>/mcp` with a key. The app shows the address, the key and ready-made settings for Claude Code (`claude mcp add …`), Claude Desktop and other MCP clients under *This computer › Connect AI tools*; **Renew token** locks out the old key. The key opens every document of this Docs – keep it like a password.

The agents with your subscription (Claude Code, Codex, OpenCode) run inside Docs in this mode and need **Node.js** on the computer; the app does not bring it. If it is missing, [Settings › AI](/settings/ai) says so – install it from [nodejs.org](https://nodejs.org/).
