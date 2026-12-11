# ユーザー、スペース、管理

各ユーザーには **個人スペース** があり、**組織**（世帯、会社）にはメンバーがいます。各スペースは閲覧用または編集用に共有でき、すべての文書はいずれか 1 つのスペースに属します。設定: [一般](/settings)。

## サインイン

- **サインインなし**（`DOCS_AUTH=none`、構成 `examples/single.env`）: Docs は 1 人用として、このマシンだけで動作します。
- **サインインあり**（`DOCS_AUTH=local`）: 各ユーザーにログイン名とパスワードがあります。`.env` の `DOCS_ADMIN_LOGIN` と `DOCS_ADMIN_PASSWORD` で最初の管理者を作成します（1 回だけ。その後 Docs でパスワードを変更してください）。これらがないと、Docs はサインインありでは起動しません。
- パスワードを忘れた場合: `docker compose exec docs python -m app.auth set-password <login>`。

## 管理

管理者には、設定に **管理** グループが表示されます: [ユーザー](/settings/people)（作成、役割、有効）、[AI](/settings/ai)、[バックアップ](/settings/backup)、[取り込み](/settings/import)。管理者はバックアップと整合性に関する通知を受け取ります。有効な管理者が常に 1 人以上残ります。
