# 外部からのアクセス

![アクセス経路: ポートとアドレス、リバースプロキシ、サインインサービス、Docs、サービス、クラウドサービス](/help/architecture.png)

原則: **公開は最小限に。** 各ポートは `.env` で指定したアドレスにだけ公開されます。Docker はマシンのファイアウォールを素通りする（ufw のルールは効かない）ため、このアドレスが本当の境界です – アプリには決して `0.0.0.0` を使わないでください。

| 構成 | インターネットに公開 | 外出先 |
|---|---|---|
| `single.env` | なし | – |
| `team-lan.env` | なし | VPN |
| `team-full.env` | 443 受付、25 メール | VPN、受付、メール |
| `exposed-caddy.env` | 443 アプリ（Authelia） | どこでも |
| `exposed-npm.env` | 443 アプリ（Authelia） | どこでも |

## 各部分のつながり

上の図を外側から内側へ:

- **ポート:** それぞれ `.env` で自分のアドレスを持ちます。443（と 80）はプロキシの公開サイト、8443 は LAN アドレス上のホームネットワーク用サイト、25 はメール受信用です。アプリ自身のポート（8090）と投入ポート（8091）は `127.0.0.1` のままです。
- **リバースプロキシ:** Caddy または Nginx Proxy Manager が https を受けて Docs へ渡します。公開アプリでは Authelia が許可した後だけで、共有シークレット `DOCS_PROXY_SECRET` を添えます。
- **Docs** はアプリ、API、AI ツール向けの MCP、デスクトップアプリのアップロードを提供します。投入ポートとメール受信には Docs へのネットワークがなく、投入だけを受け付ける Unix ソケットでファイルを渡します。エージェントのコンテナーも同じように、専用のソケットと短期間のキーで Docs に届きます。
- **内部:** サンドボックス、ウイルススキャナー、AI 読み取りはインターネットのないネットワークにあり、データベースに届くのは Docs だけです。ネットワーク外のサービス（AI プロバイダー、Microsoft 365、WebDAV、メールボックス）は、設定した場合にだけ使われます。
- すべての切り替えは `.env` の 1 行です。完全な一覧は `.env.example` と README にあります。

## 自宅のネットワークで（Caddy）

Docs のサインインは **https** でのみ行えます。サーバーへの通常の http では「https が必要」と応答します。Caddy（プロファイル `caddy`）が自宅のネットワーク用に専用のアドレスを用意します:

1. `.env` に: `DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`、`DOCS_LAN_BIND=` にこのマシンの自宅ネットワーク内のアドレス（`hostname -I`、例: `192.168.178.20`）。
2. ルーターの DNS（または各端末の hosts ファイル）に: `docs.home.arpa` → そのアドレス。
3. `https://docs.home.arpa:8443` を開きます。証明書は Caddy 独自の認証局が発行します。そのルート証明書を各端末に一度インストールしてください。取得は `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`。Android: *設定 › セキュリティ › 証明書のインストール › CA 証明書*。iPhone: ファイルを開いてプロファイルをインストールし、*一般 › 情報 › 証明書信頼設定* でオンにします。Windows と macOS: 信頼されたルート証明機関としてインポートします。

このサイトは専用のポート（8443）を持ち、LAN のアドレスにだけ公開されます。接続元のアドレスには頼りません: rootless Docker、Docker Desktop、Podman、IPv6 の環境では、どの接続も自宅のネットワークから来たように見えることがあります。

完全に信頼できるネットワークに限り: `DOCS_INSECURE_COOKIE=1` で通常の `http://<マシン>:8090` からのサインインを許可します – その場合、パスワードとセッションは途中で読み取られる可能性があります。

## 外出先で VPN を使う

VPN はご自身で設定します。Docs 側で必要なものはありません:

- **Fritzbox / WireGuard 対応ルーター:** Fritzbox の「VPN (WireGuard)」で、QR コードを使ってスマートフォンを接続します。スマートフォンは自宅の Wi-Fi にいないときに自動で VPN をオンにできます。
- **Tailscale または Headscale:** スマートフォンと Docker マシンに入れます。自宅ネットワーク用のサイトは LAN のアドレスでしか待ち受けません: マシンに自宅のネットワークをサブネットルートとして広告させるか、`DOCS_LAN_BIND` にその Tailscale アドレスを設定します。

Docs にアクセスできない場合（VPN オフ、ネットワークなし）でもアプリは開き、VPN について尋ねます。スキャンは端末で待機します。受付が公開されている場合（`DOCS_INTAKE_URL`）は個人用の受付リンク経由での送信も試み、そこに届くという表示は実際に 1 件届いてから出ます。

## 受付だけを公開

受付ポートは個人コード付きのスキャンとファイルを受け取り、何も表示しません:

1. `.env` に: プロファイル `intake,caddy`、`DOCS_INTAKE_SITE=on`、`DOCS_INTAKE_HOST=in.your-domain.com`、`DOCS_INBOX_TOKEN=`（長いランダムな文字列）、`DOCS_INTAKE_URL=https://in.your-domain.com`、`DOCS_PROXY_BIND=0.0.0.0`。
2. DNS で: `in.your-domain.com` → あなたのグローバルアドレス。ルーターでポート 80 と 443 を Docker マシンへ転送します。
3. 証明書は Caddy が自分で取得します。個人用のリンクは [設定 › 取り込み元](/settings/sources) にあります。

受付ポート自体は `127.0.0.1`（`DOCS_INTAKE_BIND`）にとどまり、Caddy だけがアクセスします。サインインサービスの後ろには決して置きません – 個人コードが鍵です。

## アプリ全体をインターネットに公開（Authelia）

前段にサインインサービスを置く場合に限ります: **Authelia**（プロファイル `authelia`）は、Docs のどの部分にも届く前にパスワード **と** 2 つ目の認証要素（認証アプリまたはパスキー）を求めます。自宅では Docs のサインインカードがそのまま使えます – 同じアカウント、同じパスワードです。

1. `examples/exposed-caddy.env` から始めます: `DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`、ホスト `DOCS_APP_HOST`（アプリ）と `DOCS_AUTH_HOST`（Authelia のページ）を 1 つのドメイン `DOCS_AUTH_DOMAIN` の下に置き、さらに `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。
2. 両方のホストの DNS → あなたのグローバルアドレス。ルーターでポート 80 と 443 をマシンへ転送します。次に `docker compose up -d`。Authelia の鍵は自動で作成されます。
3. アプリのアドレスを開き、Authelia のページで管理者としてサインインし、2 つ目の認証要素を設定します。Authelia は確認コードを送ります: `DOCS_AUTH_SMTP_*` が設定されていればメールで、そうでなければファイルに書き込みます – 最初のコードはサーバーで `docker compose exec docs cat /authelia/notify/notification.txt` で読みます。

サインインサービスがない場合（`DOCS_FORWARD_AUTH=off`）、公開サイトはすべてのリクエストを拒否します。他社サービス経由のトンネル（例: Cloudflare）は想定していません: 暗号化が途中で解かれてしまいます。

**入口を守る 2 つの仕組み:**

- `DOCS_PROXY_SECRET`（`openssl rand -hex 32` で作成）: Caddy または NPM のサインイン手順だけがこれを Docs に送り、Docs はこれと一緒の場合にだけプロキシからのユーザーを受け入れます。Authelia のスニペットがないプロキシホストは、誰かのアカウントを渡す代わりにログインカードを表示します。この構成では、シークレットがないと Docs は起動しません。
- Authelia 専用のドメイン: `DOCS_AUTH_DOMAIN=docs.example.com` とし、ポータルを `auth.docs.example.com` に置きます。Cookie ドメイン配下のすべてのサイトが Authelia のサインイン Cookie を受け取るため、ほかのものも動いている場合は `example.com` にしないでください。

**サインインの有効期間:** `DOCS_AUTH_INACTIVITY`（既定はリクエストなしで 1h）、`DOCS_AUTH_EXPIRATION`（最長 12h）、`DOCS_AUTH_REMEMBER_ME`（「ログインしたままにする」で 3d、`-1` で無効）。サインインが切れると、インストールしたアプリは自動で Authelia のページへ移り、その後元のページに戻ります。

**独自の鍵を持つリンク:** カレンダー購読（`/calendar/…`）とリマインダー内のボタン（`/act/…`）は Authelia を通過するため、スマートフォンのカレンダーは外出先からも期日を取得できます。Docs はこれらのリンクに署名し、期限もあります。持っている人は誰でも使えるため、漏れた場合は [設定 › リマインダー](/settings/reminders) でカレンダーリンクを更新してください。カレンダーリンクが切れる数週間前に Docs が知らせます。

## Authelia を使う場合のユーザー

ファイルを編集する人はいません: Docs がユーザーを管理し、Authelia のユーザー一覧を自分で書き込みます。

- **最初の管理者:** 初回起動時に `.env` から作成されます。
- **作成、無効化、管理者にする:** いつもどおり [管理 › ユーザー](/admin/people) で行います。無効にすると、サインインカードからも Authelia 経由でもサインインできなくなり、開いているセッションは終了します。
- **パスワード:** 両方の入口で 1 つのパスワードです。変更や管理者によるリセット（ワンタイムパスワード）は両方に同時に適用されます。
- **2 つ目の認証要素:** 各ユーザーが Authelia のページで設定します（リンクは [設定 › 一般](/settings) にあります）。メールがない場合、管理者は 管理 › ユーザー › **サインインのメッセージ** でコードを確認し、本人に直接伝えます。
- **Docs で管理:** スペース、組織、メンバーシップ、管理者。**Authelia で管理:** 2 つ目の認証要素と外部からのサインイン。
- **メールアドレス:** Authelia が二要素認証のコードを送るため、全員に必要です。
- **リセット、無効化、「すべての端末からサインアウト」:** Docs は自分が見た Authelia のセッションも終了させます。制限: Authelia はセッションがいつサインインしたかを Docs に伝えないため、Docs は最初に見た時刻を基準にします。それ以前に Docs に来たことのないセッションや、同じ Cookie ドメインのほかのサイトでの利用は、Authelia が終了させるまで有効です。「ログインしたままにする」は短くしてください。
- **ほかのサービス:** Authentik（Werkbank と同じ）を `DOCS_AUTH_PROXY=external` と `DOCS_FORWARD_AUTH=authentik` で使えます – その場合ユーザーは Authentik で管理され、Docs は各ユーザーを最初の訪問時に取り込みます。LLDAP のような Web 画面付きのユーザーディレクトリ（専用コンテナー）を Authelia や Authentik の後ろに置くこともできます。

## Nginx Proxy Manager

プロファイル `npm`（テンプレート `exposed-npm.env`）。マシン上のブラウザーで `http://127.0.0.1:81` から管理します（別の場所から: `ssh -L 81:127.0.0.1:81 <マシン>`）。初回サインインの `admin@example.com` / `changeme` は公開されている情報です – メールアドレスとパスワードをすぐに変更してください。その後、プロキシホストを 3 つ作成し、それぞれ「Request a new SSL Certificate」「Force SSL」「HSTS」を有効にし、*Advanced* に `npm/` フォルダーのファイルの内容を入れます:

| ホスト | 転送先 | Advanced |
|---|---|---|
| アプリ | `docs`、8080 | `docs-advanced.conf` |
| Authelia | `authelia`、9091 | `auth-advanced.conf` |
| 受付 | `intake`、8091 | `intake-advanced.conf` |

ホームページの構成ツールは、これらのプロキシホストをあなたのホスト名で出力し、*Advanced* 用のテキストもそのままコピーできます。

`docs-advanced.conf` は `DOCS_PROXY_SECRET` も送ります（`authelia-init` が `.env` から NPM 用に書き出します）。Authelia を経由して `docs` へ転送するすべてのプロキシホストで使ってください。これがないホストはユーザーを名乗らせることができません。

NPM はすべてのホストを公開ポート 443 で提供するため、そこに自宅ネットワーク用のホストを作るとインターネットからも届いてしまいます。自宅でも Authelia のアドレスを使うか、自宅ネットワークを専用ポートで提供する Caddy を使ってください。

## スマートフォンから共有

Android: インストールしたアプリとインストールした受付アプリが共有メニューに表示されます（Chrome、Edge、Samsung Internet。Firefox は不可）。共有したものは、Docs または受付ポートに接続できるまでスマートフォンで待機します。iPhone: 各自が自分の受付リンクで一度作るショートカット – 受付ポートだけで使え、VPN は不要です。手順: [スマートフォンと PC でのスキャン › スマートフォンから共有](/help/scan#スマートフォンから共有)。
