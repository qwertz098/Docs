# 从 Paperless-ngx 和 Papra 导入

在 [设置 › 导入](/settings/import)（管理员）中，你可以从 Paperless-ngx、Papra 或 Docs 备份迁入文档——连同标签、往来方、类型、文本、ASN、备注和自定义字段。文件逐位保持原样，已有的文本会直接沿用（不再进行第二次文字识别）。已有的内容会被跳过，因此再次运行只会添加新内容。导入的文档视为已归档；工作流不会因它们触发。

先点**检查**（统计现有内容），再点**开始导入**。导入在后台运行，可以随时停止。

## Paperless-ngx：导出（推荐）

1. 在 Paperless 中导出：`docker compose exec webserver document_exporter ../export`（不加 `--passphrase`；`--zip` 也可以）。
2. 在 Docs 的 `.env` 中：`PAPERLESS_IMPORT_DIR=/path/to/paperless/export`——Docs 以只读方式将该文件夹视为 `/import/paperless`。
3. 导入 › Paperless-ngx：导出，选择文件夹，检查，开始。

会沿用：标题、内容、日期、往来方、类型、标签及其匹配规则和颜色、ASN、备注和自定义字段。带有 Paperless 收件箱标签的文档会进入待归档。回收站中的文档只有在勾选时才会导入。

## Paperless-ngx：API

填写地址和 API 令牌（Paperless：个人资料 › API auth token）。令牌仅用于本次运行，不会保存。适合 Paperless 运行在另一台机器上的情况。

## Papra：数据文件夹

Papra 没有自己的导出功能；Docs 直接读取它的数据文件夹：

1. 在 Docs 的 `.env` 中：`PAPRA_IMPORT_DIR=/path/to/papra/app-data`（包含 `db/` 和 `documents/` 的文件夹）。
2. 导入 › Papra：数据文件夹，检查，开始。

Papra 加密保存的文件只能通过 API 导入。

## Papra：API

填写地址和具有 `organizations:read`、`documents:read` 和 `tags:read` 权限的 API 密钥（Papra：设置 › API keys）。该账户的所有组织都会被导入。

## Docs 备份

`/import` 下或备份文件夹中的备份集——用于从一个安装迁移到另一个安装，或合并两个安装。
