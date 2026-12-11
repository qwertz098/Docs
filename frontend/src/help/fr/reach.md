# Joignable de l’extérieur

![Les accès : ports et adresses, proxy inverse, Docs, services, services cloud](/help/architecture.png)

Règle : **ouvrir le moins possible.** Docs lui-même reste sur le réseau domestique ; seul ce dont vous avez besoin sort.

| Configuration | Ouvert sur internet | Docs en déplacement |
|---|---|---|
| `single.env` | rien | – (cette machine seulement) |
| `team-ocr.env` | rien | via votre VPN |
| `team-full.env` | 443 dépôt, 25 e-mail | via votre VPN ; numérisation et e-mail aussi sans |
| + `DOCS_REQUIRE_2FA=1` | 443 l’app complète | partout, avec clé d’accès ou code |

## En déplacement avec un VPN (recommandé)

Vous mettez le VPN en place vous-même ; Docs n’a besoin de rien pour cela :

- **Fritzbox / routeur avec WireGuard :** dans la Fritzbox, « VPN (WireGuard) », connectez le téléphone par code QR. Le téléphone peut activer le VPN de lui-même dès qu’il n’est pas sur le Wi-Fi de la maison.
- **Tailscale ou Headscale :** aucun port ouvert ; l’app sur le téléphone et sur la machine Docker, c’est tout.

L’app ne s’installe que via **https** (la caméra en direct en a besoin aussi). À la maison, cela fonctionne avec Caddy (`tls internal`, profil `caddy`) ou avec le certificat propre de Tailscale.

Si Docs est injoignable (VPN désactivé, pas de réseau), l’app s’ouvre quand même, pose la question du VPN et numérise via le dépôt.

## Seul le dépôt public

Le port de dépôt reçoit les numérisations et les fichiers et n’affiche rien – c’est la seule chose qui doit être ouverte sans VPN :

1. Dans `.env` : profils `intake,caddy` (ou `intake,npm`), `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INTAKE_BIND=127.0.0.1`, `DOCS_TRUSTED_PROXIES=172.16.0.0/12`, `DOCS_INBOX_TOKEN=` (long, aléatoire), `DOCS_INTAKE_URL=https://in.your-domain.com`.
2. Dans le DNS : `in.your-domain.com` → votre adresse publique ; dans le routeur, les ports 80 et 443 vers la machine Docker.
3. Caddy obtient le certificat lui-même. Votre lien personnel se trouve sous [Paramètres › Sources](/settings/sources).

## Caddy

Profil `caddy`, règles dans `caddy/Caddyfile` : le dépôt public, l’app (`DOCS_LAN_HOST`) seulement pour les adresses du réseau domestique. Rien à régler sauf les deux adresses dans `.env`.

## Nginx Proxy Manager

Profil `npm`, géré dans le navigateur sur `http://<machine>:81` (première connexion `admin@example.com` / `changeme`, à changer tout de suite) :

1. *Hosts › Proxy Hosts › Add* : domaine `in.your-domain.com`, transfert `http`, hôte `intake`, port `8091`.
2. *SSL* : « Request a new SSL Certificate », « Force SSL », « HTTP/2 ».
3. *Advanced* : `client_max_body_size 100m;`
4. Pour l’app sur le réseau domestique, un second proxy host → `docs`, port `8080`, avec une *Access List* qui n’autorise que le réseau domestique.

## L’app complète publique

Seulement avec un second facteur : `DOCS_AUTH=local` et `DOCS_REQUIRE_2FA=1`. Chaque connexion demande alors le mot de passe **et** une clé d’accès ou un code (voir [Personnes](/help/people)). Dans le proxy, publiez l’app comme le dépôt (sans la limite au réseau domestique). Les tunnels via d’autres services (par ex. Cloudflare) ne sont pas prévus : ils cassent le chiffrement.

## Partager depuis le téléphone

- **Android :** l’app installée figure dans le menu de partage ; les fichiers partagés arrivent sur la pile.
- **iPhone :** Apple n’admet pas les applications web dans le menu de partage. Un raccourci aide : dans l’app *Raccourcis*, créez-en un, activez « Afficher dans la feuille de partage » (fichiers, images, PDF), action *Obtenir le contenu de l’URL* : URL = votre lien de dépôt + `/capture`, méthode *POST*, corps de la requête *Formulaire*, champ `pdf` de type *Fichier* = *Entrée du raccourci*. « Docs » apparaît alors dans le menu de partage – sans VPN également.
