# AI 和代理（订阅）

在 [设置 › AI](/settings/ai) 中，你可以为每项任务选择一个服务：**建议、提问、文字识别、语义搜索**。

- 本地（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务。
- **代理（订阅）：** 用你的订阅使用 Claude Code、Codex 或 OpenCode，而不是 API 密钥。可直接在设置中安装和登录（终端中有可点击的链接）。代理不能使用 shell，也不能访问文件；使用 Docs 的工具时，它以提问者的身份工作，只能看到此人可见的内容，并且只能以提议的方式做出更改。订阅是个人的。
- **独立容器：** 使用 Compose 时，代理在容器 `agent` 中运行（在 `COMPOSE_PROFILES` 中加入配置文件 `agent`），接触不到 Docs 的数据、数据库和 `.env`。Docs 在那里只启动固定的命令（运行、安装、登录、退出登录、状态）；开启 Docs 的工具后，代理只能用短期令牌访问它们。不使用 Compose 时（试用、Windows），代理在 Docs 进程内与其数据一起运行，设置页面会注明这一点。
- 网络之外的服务只有在你确认文档内容会发送到那里之后才会运行。
