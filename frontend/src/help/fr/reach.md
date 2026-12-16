# Accessible de l’extérieur

![Accès : ports et adresses, proxy inverse, service de connexion, Docs, services, services cloud](/help/architecture.png)

Principe : **ouvrir le moins possible.** Chaque port n’est publié que sur l’adresse indiquée pour lui dans `.env`. Docker passe à côté du pare-feu de la machine (les règles ufw ne s’appliquent pas) : cette adresse est donc la vraie limite – jamais `0.0.0.0` pour l’app.

| Configuration | Ouvert vers Internet | En déplacement |
|---|---|---|
| `single.env` | rien | – |
| `team-lan.env` | rien | VPN |
| `team-full.env` | 443 dépôt, 25 e-mail | VPN ; dépôt, e-mail |
| `exposed-caddy.env` | 443 app avec Authelia | partout |
| `exposed-npm.env` | 443 app avec Authelia | partout |

## Comment les éléments s’assemblent

L’image ci-dessus, de l’extérieur vers l’intérieur :

- **Ports :** chacun a sa propre adresse dans `.env` : 443 (et 80) pour les sites publics du proxy, 8443 pour le site du réseau domestique sur l’adresse LAN, 25 pour le récepteur de mails. Le port propre de l’app (8090) et le port de dépôt (8091) restent sur `127.0.0.1`.
- **Proxy inverse :** Caddy ou Nginx Proxy Manager reçoit le https et transmet à Docs – pour l’app publique seulement après le oui d’Authelia, avec le secret partagé `DOCS_PROXY_SECRET`.
- **Docs** sert l’app, l’API, MCP pour les outils d’IA et les envois de l’application de bureau. Le port de dépôt et le récepteur de mails n’ont pas de réseau vers Docs : ils remettent les fichiers par un socket Unix qui n’accepte que les dépôts. Le conteneur de l’agent atteint Docs de la même façon, par son propre socket et avec une clé de courte durée.
- **À l’intérieur :** le bac à sable, l’antivirus et le lecteur IA sont dans un réseau sans internet ; seul Docs atteint la base de données. Les services hors de votre réseau (fournisseurs d’IA, Microsoft 365, WebDAV, boîtes mail) ne sont utilisés que là où vous les configurez.
- Chaque réglage est une ligne dans `.env` ; la liste complète se trouve dans `.env.example` et dans le README.

## Sur le réseau domestique (Caddy)

Docs ne connecte qu’en **https** ; en http simple vers le serveur, il répond « https requis ». Caddy (profil `caddy`) donne au réseau domestique sa propre adresse :

1. Dans `.env` : `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` et `DOCS_LAN_BIND=` l’adresse de cette machine sur le réseau domestique (`hostname -I`, par exemple `192.168.178.20`).
2. Dans le DNS du routeur (ou le fichier hosts de chaque appareil) : `docs.home.arpa` → cette adresse.
3. Ouvrez `https://docs.home.arpa:8443`. Le certificat vient de l’autorité de certification propre à Caddy ; installez une fois son certificat racine sur chaque appareil. Récupérez-le avec `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt` ; Android : *Paramètres › Sécurité › Installer un certificat › Certificat CA* ; iPhone : ouvrez le fichier, installez le profil, puis activez-le sous *Général › Informations › Réglages des certificats* ; Windows et macOS : importez-le comme autorité racine de confiance.

Ce site a son propre port (8443), publié uniquement sur l’adresse du réseau local. Il ne se fie pas à l’adresse du client : derrière Docker rootless, Docker Desktop, Podman ou IPv6, chaque connexion peut sembler venir du réseau domestique.

Seulement sur un réseau en qui vous avez entièrement confiance : `DOCS_INSECURE_COOKIE=1` permet la connexion en simple `http://<machine>:8090` – mot de passe et session sont alors lisibles en chemin.

## En déplacement avec un VPN

Vous configurez le VPN vous-même ; Docs n’a besoin de rien pour cela :

- **Fritzbox / routeur avec WireGuard :** dans la Fritzbox « VPN (WireGuard) », connectez le téléphone par QR code. Le téléphone peut activer le VPN tout seul dès qu’il n’est plus sur le Wi-Fi de la maison.
- **Tailscale ou Headscale :** sur le téléphone et sur la machine Docker. Le site du réseau domestique n’écoute que sur l’adresse locale : faites annoncer le réseau domestique comme route de sous-réseau par la machine, ou mettez dans `DOCS_LAN_BIND` son adresse Tailscale.

Si Docs est injoignable (VPN désactivé, pas de réseau), l’app s’ouvre quand même et pose la question du VPN. Les numérisations attendent sur l’appareil ; si le dépôt est public (`DOCS_INTAKE_URL`), l’app les tente aussi via votre lien de dépôt personnel, et le bandeau n’annonce qu’elles y arrivent qu’une fois qu’une y est arrivée.

## Seul le dépôt public

Le port de dépôt accepte numérisations et fichiers avec un code personnel et ne montre rien :

1. Dans `.env` : profils `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, aléatoire), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.
2. Dans le DNS : `in.your-domain.com` → votre adresse publique ; dans le routeur, ports 80 et 443 vers la machine Docker.
3. Caddy obtient le certificat tout seul. Votre lien personnel se trouve sous [Paramètres › Sources](/settings/sources).

Le port de dépôt lui-même reste sur `127.0.0.1` (`DOCS_INTAKE_BIND`) ; seul Caddy l’atteint. Il n’est jamais derrière le service de connexion – le code personnel est la clé.

## L’app complète sur Internet (Authelia)

Seulement avec un service de connexion devant : **Authelia** (profil `authelia`) demande le mot de passe **et** un second facteur (app d’authentification ou clé d’accès) avant que quoi que ce soit de Docs soit accessible. À la maison, la carte de connexion de Docs reste – même compte, même mot de passe.

1. Partez de `examples/exposed-caddy.env` : `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, les hôtes `DOCS_APP_HOST` (l’app) et `DOCS_AUTH_HOST` (la page d’Authelia) sous un même domaine `DOCS_AUTH_DOMAIN`, ainsi que `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.
2. DNS des deux hôtes → votre adresse publique ; dans le routeur, ports 80 et 443 vers la machine. Puis `docker compose up -d` ; les clés d’Authelia sont créées toutes seules.
3. Ouvrez l’adresse de l’app, connectez-vous sur la page d’Authelia comme administrateur et configurez le second facteur. Authelia envoie un code de confirmation : par e-mail si `DOCS_AUTH_SMTP_*` est défini, sinon dans un fichier – lisez le tout premier sur le serveur avec `docker compose exec docs cat /authelia/notify/notification.txt`.

Sans service de connexion (`DOCS_FORWARD_AUTH=off`), le site public refuse toute requête. Les tunnels via des services tiers (p. ex. Cloudflare) ne sont pas prévus : ils cassent le chiffrement.

**Deux choses protègent l’accès :**

- `DOCS_PROXY_SECRET` (à créer avec `openssl rand -hex 32`) : seule l’étape de connexion de Caddy ou de NPM l’envoie à Docs, et Docs n’accepte une personne venant du proxy qu’avec lui. Un hôte proxy sans l’extrait Authelia affiche alors la carte de connexion au lieu de livrer le compte de quelqu’un. Sans ce secret, Docs ne démarre pas dans cette configuration.
- Un domaine propre à Authelia : `DOCS_AUTH_DOMAIN=docs.example.com` avec le portail sous `auth.docs.example.com`. Chaque site sous le domaine du cookie reçoit le cookie de connexion d’Authelia – donc pas `example.com` si d’autres choses y tournent.

**Durée d’une connexion :** `DOCS_AUTH_INACTIVITY` (par défaut 1h sans requête), `DOCS_AUTH_EXPIRATION` (12h au plus), `DOCS_AUTH_REMEMBER_ME` (3d avec « rester connecté » ; `-1` le désactive). Quand une connexion a expiré, l’app installée va d’elle-même sur la page d’Authelia puis revient à la page où elle était.

**Liens avec leur propre clé :** l’abonnement au calendrier (`/calendar/…`) et les boutons des rappels (`/act/…`) passent Authelia, pour que le calendrier du téléphone puisse récupérer les échéances de l’extérieur. Docs signe ces liens et ils expirent ; qui en détient un peut l’utiliser – renouvelez le lien du calendrier sous [Paramètres › Rappels](/settings/reminders) s’il a fuité. Quelques semaines avant la fin du lien du calendrier, Docs vous le rappelle.

## Les personnes avec Authelia

Personne ne modifie de fichiers : Docs gère les personnes et écrit lui-même la liste des utilisateurs d’Authelia.

- **Premier administrateur :** depuis `.env` au premier démarrage.
- **Créer, désactiver, nommer administrateur :** [Administration › Personnes](/admin/people), comme toujours. Désactivé signifie plus aucune connexion, ni sur la carte de connexion ni via Authelia ; les sessions ouvertes se terminent.
- **Mot de passe :** un seul mot de passe pour les deux accès. Un changement, ou une réinitialisation par un administrateur (mot de passe à usage unique), vaut pour les deux à la fois.
- **Second facteur :** chaque personne le configure sur la page d’Authelia (lien sous [Paramètres › Général](/settings)). Sans e-mail, les administrateurs trouvent les codes sous Administration › Personnes › **Messages de connexion** et les transmettent en personne.
- **Dans Docs :** espaces, entités, adhésions, administrateurs. **Chez Authelia :** le second facteur et la connexion depuis l’extérieur.
- **Adresse e-mail :** nécessaire pour chacun, car Authelia y envoie les codes du second facteur.
- **Réinitialisation, désactivation, « Se déconnecter partout » :** Docs met aussi fin aux sessions Authelia qu’il a vues. Limite : Authelia n’indique pas à Docs quand une session s’est connectée ; Docs se fie au moment où il l’a vue pour la première fois. Une session jamais passée par Docs auparavant, et son usage sur d’autres sites du même domaine de cookie, durent jusqu’à ce qu’Authelia les termine – gardez « rester connecté » court.
- **Autres services :** Authentik (comme dans la Werkbank) avec `DOCS_AUTH_PROXY=external` et `DOCS_FORWARD_AUTH=authentik` – les personnes sont alors gérées dans Authentik, et Docs reprend chaque personne lors de sa première visite. Un annuaire d’utilisateurs avec interface web comme LLDAP (conteneur à part) peut se trouver derrière Authelia ou Authentik.

## Nginx Proxy Manager

Profil `npm` (modèle `exposed-npm.env`), géré dans le navigateur sur `http://127.0.0.1:81` sur la machine (depuis ailleurs : `ssh -L 81:127.0.0.1:81 <machine>`). Sa première connexion `admin@example.com` / `changeme` est publiquement connue – changez tout de suite e-mail et mot de passe. Ensuite trois proxy hosts, chacun avec « Request a new SSL Certificate », « Force SSL » et « HSTS », et sous *Advanced* le texte du fichier du dossier `npm/` :

| Hôte | Transférer vers | Advanced |
|---|---|---|
| app | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| dépôt | `intake`, 8091 | `intake-advanced.conf` |

Le configurateur de la page d’accueil affiche ces proxy hosts avec vos noms, le texte pour *Advanced* prêt à copier.

`docs-advanced.conf` envoie aussi `DOCS_PROXY_SECRET` (`authelia-init` l’écrit pour NPM à partir du `.env`). Utilisez-le sur chaque hôte proxy vers `docs` qui passe par Authelia ; un hôte sans lui ne peut désigner personne.

NPM sert chaque hôte sur son port public 443 ; un hôte pour le réseau domestique y serait donc aussi accessible depuis Internet. À la maison, utilisez l’adresse Authelia, ou prenez Caddy, qui sert le réseau domestique sur un port à part.

## Partager depuis le téléphone

Android : l’app installée et l’app de dépôt installée figurent dans le menu de partage (Chrome, Edge, Samsung Internet ; pas Firefox) ; ce qui est partagé attend sur le téléphone jusqu’à ce que Docs ou le port de dépôt soit joignable. iPhone : un raccourci que chaque personne crée une fois avec son propre lien de dépôt – il n’a besoin que du port de dépôt, sans VPN. Pas à pas : [Numériser avec le téléphone et le PC › Partager depuis le téléphone](/help/scan#partager-depuis-le-telephone).
