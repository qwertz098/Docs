# 人员、空间、管理

每个人都有一个**个人空间**；**团体**（家庭、公司）有成员。每个空间都可共享为只读或可写，每个文档属于一个空间。设置：[常规](/settings)。

## 登录

- **无需登录**（`DOCS_AUTH=none`，配置 `examples/single.env`）：Docs 供一人使用，仅限本机。
- **需要登录**（`DOCS_AUTH=local`）：每个人都有用户名和密码。`.env` 中的 `DOCS_ADMIN_LOGIN` 和 `DOCS_ADMIN_PASSWORD` 会创建第一个管理员（只创建一次；之后请在 Docs 中修改密码）。没有它们，Docs 无法以登录模式启动。
- 忘记密码：`docker compose exec docs python -m app.auth set-password <login>`。

## 管理

管理员会在设置中看到**管理**分组：[人员](/settings/people)（创建、角色、启用）、[AI](/settings/ai)、[备份](/settings/backup) 和 [导入](/settings/import)。他们会收到有关备份和完整性的消息。始终至少保留一名启用的管理员。
