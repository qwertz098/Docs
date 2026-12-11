# 从外部访问

![访问途径：端口和地址、反向代理、Docs、服务、云服务](/help/architecture.png)

原则：**尽可能少地开放。** Docs 本身留在家庭网络中；只有真正需要的部分才对外开放。

| 配置 | 对互联网开放 | 外出时使用 Docs |
|---|---|---|
| `single.env` | 无 | –（仅限本机） |
| `team-ocr.env` | 无 | 通过你的 VPN |
| `team-full.env` | 443 投递，25 邮件 | 通过你的 VPN；扫描和邮件无需 VPN 也可用 |
| + `DOCS_REQUIRE_2FA=1` | 443 整个应用 | 随处可用，需通行密钥或验证码 |

## 外出时使用 VPN（推荐）

VPN 由你自己设置；Docs 不需要为此做任何事：

- **Fritzbox / 带 WireGuard 的路由器：** 在 Fritzbox 的“VPN (WireGuard)”中，用二维码连接手机。只要手机不在家庭 Wi-Fi 中，就可以自动打开 VPN。
- **Tailscale 或 Headscale：** 无需开放端口；在手机和 Docker 主机上装好应用即可。

应用只能通过 **https** 安装（实时相机也需要 https）。在家中可以用 Caddy（`tls internal`，配置 `caddy`）或 Tailscale 自带的证书实现。

如果无法访问 Docs（VPN 已关闭、没有网络），应用照样会打开，提示检查 VPN，并通过投递功能扫描。

## 只公开投递功能

投递端口接收扫描件和文件，但不显示任何内容——它是不用 VPN 时唯一必须开放的部分：

1. 在 `.env` 中：配置 `intake,caddy`（或 `intake,npm`），`DOCS_INTAKE_HOST=in.your-domain.com`，`DOCS_INTAKE_BIND=127.0.0.1`，`DOCS_TRUSTED_PROXIES=172.16.0.0/12`，`DOCS_INBOX_TOKEN=`（长且随机），`DOCS_INTAKE_URL=https://in.your-domain.com`。
2. 在 DNS 中：`in.your-domain.com` → 你的公网地址；在路由器中将端口 80 和 443 转发到 Docker 主机。
3. Caddy 会自行获取证书。你的个人链接在 [设置 › 来源](/settings/sources) 中。

## Caddy

配置 `caddy`，规则在 `caddy/Caddyfile` 中：投递功能公开，应用（`DOCS_LAN_HOST`）仅限家庭网络地址访问。只需在 `.env` 中设置这两个地址。

## Nginx Proxy Manager

配置 `npm`，在浏览器中通过 `http://<machine>:81` 管理（首次登录用 `admin@example.com` / `changeme`，请立即修改）：

1. *Hosts › Proxy Hosts › Add*：域名 `in.your-domain.com`，转发 `http`，主机 `intake`，端口 `8091`。
2. *SSL*：“Request a new SSL Certificate”、“Force SSL”、“HTTP/2”。
3. *Advanced*：`client_max_body_size 100m;`
4. 为家庭网络中的应用再建一个代理主机 → `docs`，端口 `8080`，并配一个只允许家庭网络的 *Access List*。

## 公开整个应用

只能在启用第二验证因素时这样做：`DOCS_AUTH=local` 和 `DOCS_REQUIRE_2FA=1`。这样每次登录都需要密码**和**通行密钥或验证码（参见 [人员](/help/people)）。在代理中像投递功能一样发布应用（不加家庭网络限制）。不计划支持通过其他服务（例如 Cloudflare）的隧道：它们会解开加密。

## 从手机分享

- **Android：** 已安装的应用会出现在分享菜单中；分享的文件进入待归档。
- **iPhone：** Apple 不允许网页应用进入分享菜单。可以借助一个快捷指令：在*快捷指令* App 中新建一个，打开“在共享表单中显示”（文件、图像、PDF），操作选*获取 URL 内容*：URL = 你的投递链接 + `/capture`，方法 *POST*，请求体 *表单*，字段 `pdf`，类型 *文件* = *快捷指令输入*。之后“Docs”就会出现在分享菜单中——无需 VPN 也可用。
