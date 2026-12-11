# AI 和代理（订阅）

在 [设置 › AI](/settings/ai) 中，你可以为每项任务选择一个服务：**建议、提问、文字识别、语义搜索**。

- 本地（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务。
- **代理（订阅）：** 用你的订阅使用 Claude Code、Codex 或 OpenCode，而不是 API 密钥。可直接在设置中安装和登录（终端中有可点击的链接）。代理不能使用 shell，也不能访问文件；使用 Docs 的工具时，它以提问者的身份工作，只能看到此人可见的内容，并且只能以提议的方式做出更改。订阅是个人的。
- **独立容器：** 使用 Compose 时，代理在容器 `agent` 中运行（在 `COMPOSE_PROFILES` 中加入配置文件 `agent`），接触不到 Docs 的数据、数据库和 `.env`。Docs 在那里只启动固定的命令（运行、安装、登录、退出登录、状态）；开启 Docs 的工具后，代理只能用短期令牌访问它们。不使用 Compose 时（试用、Windows），代理在 Docs 进程内与其数据一起运行，设置页面会注明这一点。
- 网络之外的服务只有在你确认文档内容会发送到那里之后才会运行。
## 本机上的 AI 工具（桌面应用）

桌面应用自己的 Docs 不附带 AI 模型：可选择外部服务商、你自己的服务（你自己运行的 Ollama 或 LM Studio，作为*自有服务*）以及你订阅中的代理——那里不提供 Compose 服务。

当[桌面应用](/help/desktop)处于 *仅此计算机* 模式时，本地 AI 工具可通过 MCP 使用密钥访问 `http://127.0.0.1:<端口>/mcp` 上的 Docs。应用在 *本机 › 连接 AI 工具* 中显示地址、密钥，以及适用于 Claude Code（`claude mcp add …`）、Claude Desktop 和其他 MCP 客户端的现成设置；**更新令牌**会使旧密钥失效。该密钥可打开此 Docs 的所有文档——请像密码一样保管。

你订阅中的代理（Claude Code、Codex、OpenCode）在此模式下运行于 Docs 内部，需要计算机上安装 **Node.js**；应用不附带它。如果缺少，[设置 › AI](/settings/ai) 会提示——请从 [nodejs.org](https://nodejs.org/) 安装。
