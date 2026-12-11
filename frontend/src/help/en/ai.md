# AI and agent (subscription)

Under [Settings › AI](/settings/ai) you choose a service per job: **suggestions, questions, text recognition, semantic search**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service.
- **Agent (subscription):** Claude Code, Codex or OpenCode with your subscription instead of an API key. Install and sign in right in the settings (terminal with a clickable link). The agent gets no shell and no files; with Docs' tools it works as the person asking, sees only what they may see, and changes are only proposals. A subscription is personal.
- **Its own container:** with Compose the agent runs in the container `agent` (add the profile `agent` to `COMPOSE_PROFILES`), without Docs' data, database or `.env`. Docs starts only the fixed commands there (run, install, sign in, sign out, status); with Docs' tools on, the agent reaches them only with a short-lived token. Without Compose (trying it out, Windows) it runs inside Docs, next to its data – the settings page says so.
- Services outside your network only run after you confirm that document contents go there.
