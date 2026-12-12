# AI and agent (subscription)

Under [Settings › AI](/settings/ai) you choose a service per job: **suggestions, questions, replies to letters, text recognition, semantic search**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service.
- **Agent (subscription):** Claude Code, Codex or OpenCode with your subscription instead of an API key. Install and sign in right in the settings (terminal with a clickable link). The agent gets no shell and no files; with Docs' tools it works as the person asking, sees only what they may see, and changes are only proposals. A subscription is personal.
- **What the agent may and may not do:** it may answer, read page images for text recognition and – with Docs' tools on – search and read Docs as the person asking and make proposals. It may not run commands, read, write or edit files, fetch or search the web, or start sub-agents of its own. Claude Code gets this for every session; for Codex and OpenCode Docs writes fixed settings into their home before every start (changes there are overwritten), keeps Codex read-only and refuses every permission request that is not for Docs' own tools. In the agent container Codex also has a protected policy file that allows nothing but read-only mode. Codex still shows the model its file-edit tool, but every edit needs a permission, which Docs refuses. Where Docs cannot confirm the restriction – a version it has not checked, a tool still offered, an own agent command – Settings › AI shows a warning.
- **Its own container:** with Compose the agent runs in the container `agent` (add the profile `agent` to `COMPOSE_PROFILES`), without Docs' data, database or `.env`. Docs starts only the fixed commands there (run, install, sign in, sign out, status); with Docs' tools on, the agent reaches them only with a short-lived token. Without Compose (trying it out, Windows) it runs inside Docs, next to its data – the settings page says so.
- Services outside your network only run after you confirm that document contents go there.

## AI tools on this computer (desktop app)

The desktop app's own Docs brings no AI models: the choices are the outside providers, your own service (an Ollama or LM Studio you run yourself, as *own service*) and the agents with your subscription – the Compose services are not offered there.

With the [desktop app](/help/desktop) in the mode *Only this computer*, local AI tools reach Docs through MCP at `http://127.0.0.1:<port>/mcp` with a key. The app shows the address, the key and ready-made settings for Claude Code (`claude mcp add …`), Claude Desktop and other MCP clients under *This computer › Connect AI tools*; **Renew token** locks out the old key. This key works **only for AI tools (MCP)** and acts as the first administrator (in the app: you) with the same rights. Tools only for people (passwords and sign-in, devices, imports and restores, settings such as AI, mail-in and the integrity check) are refused. Deleting, moving, merging, sharing, changing rights and the other tools whose description says “recorded as a proposal” become proposals you confirm in Docs; every other change – a document’s fields, text and tags, new tags and names, objects and their costs – is made directly. On a server Docs accepts such a key too when an administrator sets `DOCS_AI_TOKEN` (at least 20 characters). It opens nothing else of Docs (the app keeps its own key for the window and the uploads). Keep it like a password.

The agents with your subscription (Claude Code, Codex, OpenCode) run inside Docs in this mode and need **Node.js** on the computer; the app does not bring it. If it is missing, [Settings › AI](/settings/ai) says so – install it from [nodejs.org](https://nodejs.org/).

## Everything over the API and MCP

Every function of Docs is reachable through the API (REST, `/api/v1`, described at `/docs`) and through MCP (`/mcp`) – with the same rights as in the app. AI tools act as the person they work for; deleting and changes that touch rights or other people stay proposals. Only a handful of routes cannot be functions of their own (signing in with the browser cookie, file downloads and uploads as streams, the intake port); the README lists them.

## Skill for AI agents

Docs brings a skill that teaches AI agents to work with it correctly: what they may do and what becomes a proposal, how to search, how to sort documents without teaching Docs wrong things, the costs of objects, bank files, and never adding amounts in different currencies. MCP clients take it from Docs itself – as resources `docs://skill/…`, as the prompt `docs_skill` (a slash command in many clients) or with the tool `agent_skill`; the agent with your subscription has it already. For Claude or Claude Code, download it under [Settings › AI](/settings/ai) (*Download skill*) and add the ZIP as a skill.
