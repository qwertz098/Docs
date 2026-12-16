# 从外部访问

![访问途径：端口和地址、反向代理、登录服务、Docs、服务、云服务](/help/architecture.png)

原则：**尽量少开放。** 每个端口只发布在 `.env` 中为它指定的地址上。Docker 会绕过本机防火墙（ufw 规则不起作用），所以这个地址才是真正的边界——应用绝不要用 `0.0.0.0`。

| 配置 | 对互联网开放 | 外出时 |
|---|---|---|
| `single.env` | 无 | – |
| `team-lan.env` | 无 | VPN |
| `team-full.env` | 443 投递，25 邮件 | VPN；投递、邮件 |
| `exposed-caddy.env` | 443 应用（Authelia） | 随处 |
| `exposed-npm.env` | 443 应用（Authelia） | 随处 |

## 各部分如何连接

上图从外到内：

- **端口：** 每个端口在 `.env` 中都有自己的地址：443（和 80）用于代理的公开站点，8443 用于局域网地址上的家庭网络站点，25 用于邮件接收器。应用自己的端口（8090）和投递端口（8091）只在 `127.0.0.1` 上。
- **反向代理：** Caddy 或 Nginx Proxy Manager 接收 https 并转发给 Docs——对公开的应用，只有在 Authelia 同意之后，并带上共享密钥 `DOCS_PROXY_SECRET`。
- **Docs** 提供应用、API、供 AI 工具使用的 MCP，以及桌面应用的上传。投递端口和邮件接收器没有通向 Docs 的网络：它们通过一个只接受投递的 Unix 套接字交付文件。代理容器也以同样方式访问 Docs，通过它自己的套接字并使用短期密钥。
- **内部：** 沙箱、病毒扫描器和 AI 识别器位于没有互联网的网络中；只有 Docs 能访问数据库。你网络之外的服务（AI 提供商、Microsoft 365、WebDAV、邮箱）只在你设置的地方使用。
- 每个开关都是 `.env` 中的一行；完整列表见 `.env.example` 和 README。

## 在家庭网络中（Caddy）

Docs 只通过 **https** 登录；通过普通 http 访问服务器时会回答“需要 https”。Caddy（配置 `caddy`）为家庭网络提供一个独立地址：

1. 在 `.env` 中：`DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`，以及 `DOCS_LAN_BIND=` 本机在家庭网络中的地址（`hostname -I`，例如 `192.168.178.20`）。
2. 在路由器的 DNS 中（或每台设备的 hosts 文件中）：`docs.home.arpa` → 这个地址。
3. 打开 `https://docs.home.arpa:8443`。证书来自 Caddy 自己的证书颁发机构；在每台设备上安装一次它的根证书。用 `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt` 获取；Android：*设置 › 安全 › 安装证书 › CA 证书*；iPhone：打开文件、安装描述文件，然后在 *通用 › 关于本机 › 证书信任设置* 中开启；Windows 和 macOS：作为受信任的根证书导入。

这个站点有自己的端口（8443），只发布在局域网地址上。它不依赖访问者的地址：在 rootless Docker、Docker Desktop、Podman 或 IPv6 下，任何连接都可能看起来来自家庭网络。

仅限于你完全信任的网络：`DOCS_INSECURE_COOKIE=1` 允许通过普通的 `http://<机器>:8090` 登录——此时密码和会话在传输途中可被读取。

## 外出时使用 VPN

VPN 由你自己设置，Docs 不需要为此做任何事：

- **Fritzbox / 带 WireGuard 的路由器：** 在 Fritzbox 中打开“VPN (WireGuard)”，用二维码连接手机。手机不在家庭 Wi-Fi 时可以自动开启 VPN。
- **Tailscale 或 Headscale：** 安装在手机和 Docker 主机上。家庭网络站点只监听局域网地址：让主机把家庭网络作为子网路由发布，或把 `DOCS_LAN_BIND` 设为它的 Tailscale 地址。

如果无法访问 Docs（VPN 关闭、没有网络），应用仍会打开并询问 VPN。扫描件在设备上等待；如果投递地址是公开的（`DOCS_INTAKE_URL`），应用还会尝试通过你的个人投递链接发送，只有确实有一份送达后，提示才会说扫描件经由那里送达。

## 只公开投递功能

投递端口接收带个人代码的扫描件和文件，不显示任何内容：

1. 在 `.env` 中：配置 `intake,caddy`，`DOCS_INTAKE_SITE=on`，`DOCS_INTAKE_HOST=in.your-domain.com`，`DOCS_INBOX_TOKEN=`（长、随机），`DOCS_INTAKE_URL=https://in.your-domain.com`，`DOCS_PROXY_BIND=0.0.0.0`。
2. 在 DNS 中：`in.your-domain.com` → 你的公网地址；在路由器中把 80 和 443 端口转发到 Docker 主机。
3. Caddy 会自己获取证书。你的个人链接在 [设置 › 来源](/settings/sources) 中。

投递端口本身留在 `127.0.0.1`（`DOCS_INTAKE_BIND`）上，只有 Caddy 能访问它。它从不位于登录服务之后——个人代码就是钥匙。

## 在互联网上开放整个应用（Authelia）

只能在前面加一个登录服务：**Authelia**（配置 `authelia`）在访问 Docs 的任何内容之前，要求输入密码**和**第二验证因素（验证器应用或通行密钥）。在家里仍使用 Docs 的登录卡片——同一个账户，同一个密码。

1. 以 `examples/exposed-caddy.env` 为起点：`DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`，主机 `DOCS_APP_HOST`（应用）和 `DOCS_AUTH_HOST`（Authelia 页面）位于同一个域名 `DOCS_AUTH_DOMAIN` 下，另外还有 `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。
2. 两个主机的 DNS → 你的公网地址；在路由器中把 80 和 443 端口转发到这台机器。然后运行 `docker compose up -d`；Authelia 的密钥会自动生成。
3. 打开应用地址，以管理员身份在 Authelia 页面登录并设置第二验证因素。Authelia 会发送确认码：如果设置了 `DOCS_AUTH_SMTP_*` 就通过邮件，否则写入一个文件——第一个确认码请在服务器上用 `docker compose exec docs cat /authelia/notify/notification.txt` 读取。

没有登录服务时（`DOCS_FORWARD_AUTH=off`），公开站点会拒绝所有请求。不打算使用经由第三方服务的隧道（例如 Cloudflare）：它们会破坏加密。

**两项措施保护访问入口：**

- `DOCS_PROXY_SECRET`（用 `openssl rand -hex 32` 生成）：只有 Caddy 或 NPM 的登录步骤会把它发给 Docs，Docs 只在带有它时才接受来自代理的人员。缺少 Authelia 片段的代理主机因此只会显示登录卡片，而不会交出别人的账户。在这种部署中，没有该密钥 Docs 不会启动。
- 为 Authelia 使用独立域名：`DOCS_AUTH_DOMAIN=docs.example.com`，门户位于 `auth.docs.example.com`。Cookie 域名下的每个网站都会收到 Authelia 的登录 Cookie——如果 `example.com` 下还运行着别的服务，就不要用它。

**登录有效多久：** `DOCS_AUTH_INACTIVITY`（默认无请求 1h）、`DOCS_AUTH_EXPIRATION`（最长 12h）、`DOCS_AUTH_REMEMBER_ME`（勾选“记住我”时 3d；`-1` 关闭）。登录失效后，已安装的应用会自动转到 Authelia 的页面，之后回到原来的页面。

**自带密钥的链接：** 日历订阅（`/calendar/…`）和提醒中的按钮（`/act/…`）会绕过 Authelia，这样手机日历在外面也能获取到期日。Docs 会对这些链接签名，并且它们会过期；拿到链接的人都能使用——如果日历链接外泄，请在 [设置 › 提醒](/settings/reminders) 中更新。日历链接到期前几周，Docs 会提醒你。

## 使用 Authelia 时的人员

无需任何人编辑文件：Docs 管理人员，并自行写入 Authelia 的用户列表。

- **第一个管理员：** 首次启动时来自 `.env`。
- **创建、停用、设为管理员：** 和往常一样在 [管理 › 人员](/admin/people) 中进行。停用意味着不能再登录，无论是登录卡片还是通过 Authelia；已打开的会话会结束。
- **密码：** 两种方式共用一个密码。修改密码，或由管理员重置（一次性密码），会同时对两者生效。
- **第二验证因素：** 每个人在 Authelia 页面上自行设置（链接在 [设置 › 常规](/settings) 中）。没有邮件时，管理员可在 管理 › 人员 › **登录消息** 中找到确认码，并当面转交。
- **在 Docs 中：** 空间、团体、成员关系、管理员。**在 Authelia 中：** 第二验证因素和从外部登录。
- **邮箱地址：** 每个人都需要，因为 Authelia 会把第二因素的验证码发到那里。
- **重置、停用、“在所有设备上退出”：** Docs 也会结束它见过的 Authelia 会话。限制：Authelia 不会告诉 Docs 会话何时登录，Docs 以首次见到它的时间为准。此前从未到达 Docs 的会话，以及它在同一 Cookie 域名下其他网站的使用，会一直有效直到 Authelia 结束它们——所以请把“记住我”设得短一些。
- **其他服务：** Authentik（与 Werkbank 中相同），使用 `DOCS_AUTH_PROXY=external` 和 `DOCS_FORWARD_AUTH=authentik`——此时人员在 Authentik 中管理，Docs 会在每个人第一次访问时接管。像 LLDAP 这样带网页界面的用户目录（独立容器）可以放在 Authelia 或 Authentik 后面。

## Nginx Proxy Manager

配置 `npm`（模板 `exposed-npm.env`），在本机浏览器中通过 `http://127.0.0.1:81` 管理（从其他地方：`ssh -L 81:127.0.0.1:81 <机器>`）。它的首次登录 `admin@example.com` / `changeme` 是公开的——请立即修改邮箱和密码。然后创建三个代理主机，每个都启用 “Request a new SSL Certificate”、“Force SSL” 和 “HSTS”，并在 *Advanced* 中填入 `npm/` 文件夹中对应文件的内容：

| 主机 | 转发到 | Advanced |
|---|---|---|
| 应用 | `docs`，8080 | `docs-advanced.conf` |
| Authelia | `authelia`，9091 | `auth-advanced.conf` |
| 投递 | `intake`，8091 | `intake-advanced.conf` |

主页上的配置器会按你的主机名列出这些代理主机，*Advanced* 的文本可直接复制。

`docs-advanced.conf` 也会发送 `DOCS_PROXY_SECRET`（`authelia-init` 会根据 `.env` 为 NPM 写入它）。在每个经由 Authelia 转发到 `docs` 的代理主机上使用它；没有它的主机无法指明任何人员。

NPM 在其公开的 443 端口上提供所有主机，因此在那里为家庭网络设置的主机也能从互联网访问。在家里请使用 Authelia 地址，或者使用 Caddy，它在独立端口上为家庭网络提供服务。

## 从手机分享

Android：已安装的应用和已安装的投递应用都会出现在分享菜单中（Chrome、Edge、Samsung Internet；Firefox 不行）；分享的内容会在手机上等待，直到 Docs 或投递端口可以访问。iPhone：每个人用自己的投递链接做一次快捷指令——只需要投递端口，不需要 VPN。分步说明：[用手机和电脑扫描 › 从手机分享](/help/scan#从手机分享)。
