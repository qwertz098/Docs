# Paperless-ngx と Papra からの取り込み

[設定 › 取り込み](/settings/import)（管理者）で、Paperless-ngx、Papra または Docs のバックアップから文書を移せます – タグ、取引先、種類、テキスト、ASN、メモ、独自フィールドも一緒です。ファイルはビット単位でそのまま保持され、既存のテキストが引き継がれます（文字認識はやり直しません）。既にあるものはスキップされるため、2 回目の実行では新しいものだけが追加されます。取り込んだ文書は保管済みとして扱われ、ワークフローは実行されません。

まず **確認**（何があるかを数えます）、次に **取り込みを開始** を押します。取り込みはバックグラウンドで実行され、停止できます。

## Paperless-ngx: エクスポート（推奨）

1. Paperless でエクスポートします: `docker compose exec webserver document_exporter ../export`（`--passphrase` なし。`--zip` も使えます）。
2. Docs の `.env` に `PAPERLESS_IMPORT_DIR=/path/to/paperless/export` を設定します – Docs からはこのフォルダーが `/import/paperless` として読み取り専用で見えます。
3. 取り込み › Paperless-ngx: エクスポート で、フォルダーを選び、確認して開始します。

引き継がれるもの: タイトル、本文、日付、取引先、種類、割り当てルールと色付きのタグ、ASN、メモ、独自フィールド。Paperless の受信トレイタグが付いた文書はスタックに入ります。ゴミ箱の文書はチェックを付けた場合だけです。

## Paperless-ngx: API

アドレスと API トークン（Paperless: プロフィール › API auth token）。トークンは今回の実行にだけ使われ、保存されません。Paperless が別のマシンで動いている場合に便利です。

## Papra: データフォルダー

Papra には独自のエクスポート機能がないため、Docs はそのデータフォルダーを直接読み取ります:

1. Docs の `.env` に `PAPRA_IMPORT_DIR=/path/to/papra/app-data`（`db/` と `documents/` を含むフォルダー）を設定します。
2. 取り込み › Papra: データフォルダー で、確認して開始します。

Papra が暗号化して保存しているファイルは、API 経由でのみ取り込めます。

## Papra: API

アドレスと、`organizations:read`、`documents:read`、`tags:read` の権限を持つ API キー（Papra: 設定 › API keys）。アカウントのすべての組織が引き継がれます。

## Docs のバックアップ

`/import` またはバックアップフォルダーにあるバックアップセット – インストール間の移行や、2 つのインストールの統合に使います。
