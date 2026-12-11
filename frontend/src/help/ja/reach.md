# 外部からのアクセス

![入口: ポートとアドレス、リバースプロキシ、Docs、サービス、クラウドサービス](/help/architecture.png)

原則: **公開はできるだけ少なく。** Docs 本体は自宅のネットワーク内にとどまり、必要なものだけを外部に公開します。

| 構成 | インターネットに公開 | 外出先での Docs |
|---|---|---|
| `single.env` | なし | –（このマシンのみ） |
| `team-ocr.env` | なし | 自分の VPN 経由 |
| `team-full.env` | 443 受付、25 メール | 自分の VPN 経由。スキャンとメールは VPN なしでも可 |
| + `DOCS_REQUIRE_2FA=1` | 443 アプリ全体 | どこでも、パスキーまたはコードで |

## 外出先で VPN を使う（推奨）

VPN はご自身で設定します。Docs 側の設定は不要です:

- **WireGuard 対応の Fritzbox / ルーター:** Fritzbox の「VPN (WireGuard)」で、スマートフォンを QR コードで接続します。スマートフォンは、自宅の Wi-Fi に接続していないときに自動で VPN をオンにできます。
- **Tailscale または Headscale:** 開放ポートは不要です。スマートフォンと Docker マシンにアプリを入れれば完了です。

アプリは **https** でのみインストールできます（ライブカメラにも必要です）。自宅では Caddy（`tls internal`、プロファイル `caddy`）または Tailscale 独自の証明書で実現できます。

Docs に接続できない場合（VPN オフ、ネットワークなし）でもアプリは開き、VPN について確認を促し、受付経由でスキャンします。

## 受付だけを公開

受付ポートはスキャンとファイルを受け取るだけで、何も表示しません – VPN なしで開放が必要なのはこれだけです:

1. `.env` に: プロファイル `intake,caddy`（または `intake,npm`）、`DOCS_INTAKE_HOST=in.your-domain.com`、`DOCS_INTAKE_BIND=127.0.0.1`、`DOCS_TRUSTED_PROXIES=172.16.0.0/12`、`DOCS_INBOX_TOKEN=`（長いランダムな値）、`DOCS_INTAKE_URL=https://in.your-domain.com`。
2. DNS で: `in.your-domain.com` → あなたのパブリックアドレス。ルーターでポート 80 と 443 を Docker マシンに転送します。
3. Caddy が証明書を自動で取得します。個人用のリンクは [設定 › 取り込み元](/settings/sources) にあります。

## Caddy

プロファイル `caddy`、ルールは `caddy/Caddyfile` にあります: 受付は公開、アプリ（`DOCS_LAN_HOST`）は自宅のネットワークのアドレスからのみ。`.env` の 2 つのアドレス以外に設定は不要です。

## Nginx Proxy Manager

プロファイル `npm`、ブラウザーで `http://<machine>:81` から管理します（初回サインインは `admin@example.com` / `changeme`。すぐに変更してください）:

1. *Hosts › Proxy Hosts › Add*: ドメイン `in.your-domain.com`、転送 `http`、ホスト `intake`、ポート `8091`。
2. *SSL*: 「Request a new SSL Certificate」、「Force SSL」、「HTTP/2」。
3. *Advanced*: `client_max_body_size 100m;`
4. 自宅のネットワークでアプリを使うために、2 つ目のプロキシホスト → `docs`、ポート `8080` を作成し、自宅のネットワークだけを許可する *Access List* を設定します。

## アプリ全体を公開

2 つ目の認証要素を使う場合のみ: `DOCS_AUTH=local` と `DOCS_REQUIRE_2FA=1`。この場合、すべてのサインインにパスワード **と** パスキーまたはコードが必要です（[ユーザー](/help/people) を参照）。プロキシでは、受付と同じようにアプリを公開します（自宅のネットワークの制限なし）。他のサービス（例: Cloudflare）を経由するトンネルは予定していません: 暗号化が途中で解除されるためです。

## スマートフォンから共有

- **Android:** インストールしたアプリが共有メニューに表示されます。共有したファイルはスタックに届きます。
- **iPhone:** Apple は Web アプリを共有メニューに入れることを認めていません。ショートカットで対応できます: *ショートカット* アプリでショートカットを作成し、「共有シートに表示」（ファイル、画像、PDF）をオンにして、アクション *URL の内容を取得* を追加します: URL = 受付リンク + `/capture`、方法 *POST*、要求本文 *フォーム*、フィールド `pdf`（種類 *ファイル*）= *ショートカットの入力*。これで「Docs」が共有メニューに表示されます – VPN なしでも使えます。
