# 备份

备份是一个**可直接阅读的文件夹**，无需 Docs 即可打开：

```
2026-12-11_023000_full/
├─ index.html          搜索、标签、年份——用浏览器打开
├─ index.csv           每个文档一行
├─ docs.json           全部元数据（用于恢复和导入到其他地方）
├─ files/<space>/<year>/<date>_<title>.pdf   原件，逐位保持原样
├─ database/           数据库副本（仅限 SQLite）
├─ checksums.sha256    校验和：sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

所有设置都在 [设置 › 备份](/settings/backup) 中（管理员）。

## 计划备份

- **周期：** 每天、每周或每月，在指定时间运行。Docs 关闭期间错过的时间点会在下次启动时补上。
- **完整或差异：** 完整备份时，每次备份都包含所有文件。差异备份每周或每月做一次完整备份，其间只备份新增的内容（`..._diff`，指向旁边的完整备份）。
- **滚动保留：** 保留最新的 N 个完整备份及其差异备份；更早的会被删除。手动创建的备份永远不会被删除。

## 保存到

- **备份文件夹：** 在 Compose 中是独立的卷（`DOCS_BACKUP_PATH`），最好放在另一块磁盘或 NAS 共享上。
- **WebDAV：** Nextcloud、ownCloud、大多数 NAS——填写文件夹地址、用户名和密码。
- **rclone：** OneDrive、SharePoint（Microsoft 365）、S3、SFTP 等等。用 `docker compose exec docs rclone config` 设置，然后输入 `remote:folder`。对于其他服务商的云，请使用 **crypt** 远程：文件在离开家之前就已加密。
- “检查目标”会测试目标能否访问和写入。

## 数据完整性

每次备份前，Docs 都会重新读取每个原件，并与存储时保存的校验和比对；审计日志的链和最新的备份也会被检查。也可以选择让这项检查按自己的周期运行。

- 如果检查发现问题，备份仍会运行（所有完好的内容都会保存，损坏的文件列在 `docs.json` 中），但在一切恢复正常之前，**不会删除较旧的备份**。
- 发现的问题和失败的备份会通过管理员的[提醒渠道](/settings/reminders)通知他们。

## 恢复

- **在应用中：** 备份集旁的“恢复”会找回此处缺失的所有文档——ID、标签、文本和回收站状态都保持不变。不会覆盖或删除任何内容。
- **完全回到某个状态**（替换全部内容）：停止 Docs，清空数据卷，然后运行 `docker compose run --rm docs python -m app.backup restore /backups/<set>`。使用 SQLite 时会用数据库副本；使用 PostgreSQL 时会根据 `docs.json` 重建全部内容。对于差异备份集，请指定该差异备份集；它的完整备份集必须位于旁边。
- **迁移到别处：** `docs.json` 和 `SPEC.md` 描述了其他程序（或 AI）接管这些文档所需的一切。
