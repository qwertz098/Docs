# バックアップ

バックアップは、Docs がなくても開ける **読めるフォルダー** です:

```
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

すべての設定は [設定 › バックアップ](/settings/backup) にあります（管理者）。

## 定期バックアップ

- **頻度:** 毎日、毎週または毎月、指定した時刻に実行します。Docs が停止していた間に逃した回は、次の起動時に実行されます。
- **フルまたは差分:** フルでは、毎回のバックアップにすべてのファイルが含まれます。差分では、毎週または毎月フルバックアップを作成し、その間は追加されたものだけを保存します（`..._diff`、横にあるフルバックアップを参照します）。
- **ローテーション:** 最新の N 個のフルバックアップが、その差分バックアップとともに残ります。それより古いものは削除されます。手動で作成したバックアップは決して削除されません。

## 保存先

- **バックアップフォルダー:** Compose では専用のボリューム（`DOCS_BACKUP_PATH`）です。別のディスクまたは NAS の共有に置くのが最適です。
- **WebDAV:** Nextcloud、ownCloud、ほとんどの NAS – フォルダーのアドレス、ユーザー名、パスワードを指定します。
- **rclone:** OneDrive、SharePoint（Microsoft 365）、S3、SFTP など多数。`docker compose exec docs rclone config` で設定し、`remote:folder` を入力します。他社のクラウドには **crypt** リモートを使ってください: ファイルは家の外に出る前に暗号化されます。
- 「保存先を確認」で、保存先に接続でき書き込めるかをテストします。

## データの整合性

毎回のバックアップの前に、Docs はすべての原本を読み直し、保存時から保持しているチェックサムと比較します。監査ログのチェーンと最新のバックアップも検査します。必要に応じて、独自の頻度でも実行できます。

- 検査で問題が見つかってもバックアップは実行されます（問題のないものはすべて保存され、破損したファイルは `docs.json` に記載されます）。ただし、すべてが正常に戻るまで **古いバックアップは削除されません**。
- 検出結果と失敗したバックアップは、管理者の [リマインダーのチャネル](/settings/reminders) に届きます。

## 復元

- **アプリ内で:** セットの横の「元に戻す」で、ここにない文書をすべて戻します – ID、タグ、テキスト、ゴミ箱の状態も同じです。上書きや削除は行いません。
- **ある状態に完全に戻す**（すべてを置き換える）: Docs を停止し、データボリュームを空にしてから、`docker compose run --rm docs python -m app.backup restore /backups/<set>` を実行します。SQLite ではデータベースのコピーが使われ、PostgreSQL ではすべてが `docs.json` から再構築されます。差分セットの場合は差分セットを指定してください。対応するフルセットがその横にある必要があります。
- **別の場所で:** `docs.json` と `SPEC.md` には、別のプログラム（または AI）が文書を引き継ぐのに必要なすべてが記載されています。
