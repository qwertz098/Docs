# Sécurité

## Fichiers venant de l’extérieur

- **Contrôle à l’arrivée :** le contenu doit correspondre au nom du fichier ; les PDF avec JavaScript, actions à l’ouverture, fichiers intégrés ou formulaires qui envoient des données, les fichiers Office avec macros et les archives contenant des programmes vont en quarantaine au lieu d’arriver sur la pile.
- **Bac à sable (facultatif) :** vérifie et lit chaque fichier venant de l’extérieur dans son propre conteneur, sans Internet, base de données ni stockage. S’il ne répond pas, le fichier va en quarantaine.
- **Pages web (conversion PDF facultative) :** Docs n’ouvre jamais lui-même un fichier HTML dans un navigateur. Avec la conversion (Gotenberg, son propre conteneur sans internet), la page devient un PDF sans JavaScript et sans rien charger de l’extérieur ; le PDF est vérifié comme un nouveau fichier. Sans elle, ou en cas d’échec, la page va en quarantaine.
- **Sans bac à sable :** Docs lit chaque fichier dans un processus enfant à part, avec les limites de mémoire et de temps du bac à sable ; un fichier qui atteint une limite est conservé sans texte, avec une remarque. Sous Windows seulement, Docs lit dans son propre processus.
- **Quarantaine :** les fichiers qui semblent dangereux ou n’ont pas pu être vérifiés sont mis de côté au lieu d’être classés. Les administrateurs les voient sous [Administration › Quarantaine](/admin/quarantine) avec motif et provenance, et les **libèrent** (ils deviennent un document sur la pile) ou les **rejettent**. Un agent IA peut seulement proposer une libération ; une personne la confirme sous [Tâches](/tasks). Les fichiers de l'ERP n'y apparaissent que comme « fichier de l'ERP » : les administrateurs peuvent les supprimer, seul l'ERP les libère.
- **Antivirus (facultatif) :** ClamAV à côté du bac à sable, sans Internet ; un assistant à part récupère les signatures.
- **E-mail :** les expéditeurs autorisés sont reconnus uniquement à l’adresse d’expédition (From), sans SPF ni DKIM – voir [E-mail](/help/mail).

## Connexion et sessions

- Les mots de passe sont stockés sous forme de hachage scrypt ; la connexion ne fonctionne qu’en https ; le cookie de session est HttpOnly et SameSite=Strict.
- Du service de connexion placé devant (Authelia, Authentik), Docs ne reprend la personne que pour les requêtes qui passent par Caddy ou Nginx Proxy Manager de cette pile (ou par une adresse de `DOCS_TRUSTED_PROXIES`) ; les mêmes en-têtes venant d’ailleurs sont ignorés.
- Docs n’accepte cette personne qu’avec le secret partagé `DOCS_PROXY_SECRET`, que seule l’étape de connexion de Caddy ou de NPM envoie ; un hôte proxy sans lui obtient la carte de connexion. Après une réinitialisation du mot de passe, une désactivation ou « Se déconnecter partout », Docs refuse aussi les sessions du service de connexion qu’il a vues auparavant.
- Les mauvais mots de passe sont comptés par identifiant **et** adresse, si bien que personne d’autre ne peut bloquer un compte ; au plus deux vérifications de mot de passe tournent en même temps.
- Les sessions sont gardées sur le serveur : se déconnecter (ou se déconnecter partout) les termine aussitôt, un changement de mot de passe termine toutes les autres sessions, désactiver une personne termine les siennes.
- Les mauvais mots de passe ralentissent : après quelques-uns, chaque nouvel essai attend plus longtemps, jusqu’à 15 minutes.
- Partager vers Docs (`/share`) et la documentation de l’API (`/docs`) exigent une personne connectée.
- Avec plusieurs personnes, seuls les administrateurs modifient les étiquettes, correspondants, types de documents et automatisations communs ; le journal ne montre à chacun que ce qu’il peut lire.
- Depuis Internet, Authelia demande mot de passe et second facteur avant que Docs soit accessible ([Accessible de l’extérieur](/help/reach)).

## Accès

- Chaque port n’est publié que sur sa propre adresse ; Docker passe à côté du pare-feu de la machine, cette adresse est donc la vraie limite.
- **Réseau domestique :** le port propre de Caddy sur l’adresse locale. **En déplacement :** un VPN, ou l’app derrière Authelia. **Seulement le dépôt :** numérisations avec code personnel, rien à voir.

## Dans les conteneurs

- Docs, bac à sable, port de dépôt et réception d’e-mails : système de fichiers en lecture seule, aucun privilège supplémentaire, utilisateur 10001, un `/tmp` de taille limitée, des limites de mémoire et de processus.
- Caddy, Authelia, les modèles de langue et le lecteur IA tournent aussi en lecture seule sans privilèges ; le lecteur IA et l’antivirus n’ont pas Internet.
- Nginx Proxy Manager a besoin de root ; sa première connexion est publiquement connue – changez-la tout de suite.

Les originaux ne sont jamais modifiés ; chaque changement figure dans le journal (avec une chaîne de sommes de contrôle).
