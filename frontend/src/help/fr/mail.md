# E-mail vers Docs, lien de dépôt

**Adresses de réception :** envoyez des documents à `tag1+tag2+name@docs.example.com`. Les parties deviennent des étiquettes (les fautes de frappe sont reconnues), la dernière partie peut être une personne, une partie peut aussi être un espace (par exemple foyer). Les mots inconnus sont seulement suggérés.

- Seuls les expéditeurs enregistrés pour vous sont acceptés.
- **Le contrôle de l’expéditeur est simple :** Docs compare uniquement l’adresse d’expédition écrite dans l’e-mail (From), sans SPF ni DKIM. Cette adresse se falsifie facilement – quiconque connaît votre adresse Docs et l’un de vos expéditeurs autorisés peut déposer des documents sur votre pile. Ils arrivent comme documents non vérifiés et ne modifient jamais les documents existants, mais vérifiez un courrier inattendu avant d’agir (payer une facture, par exemple) et gardez l’adresse pour vous. Une boîte fourre-tout via IMAP apporte les filtres anti-spam et anti-usurpation de votre fournisseur de messagerie.
- **Personne inconnue** dans l’adresse (même en tenant compte des fautes de frappe) : si l’expéditeur appartient à exactement une personne, l’e-mail va à celle-ci ; dans un Docs à une seule personne, à cette personne ; sinon il est refusé et consigné – il n’arrive jamais chez quelqu’un d’autre.
- Deux possibilités : une boîte mail fourre-tout via IMAP – aucun port ouvert – ou le propre serveur de réception de Docs (profil Compose *mx*, port 25).

**Lien de dépôt :** votre lien personnel ouvre l’**app de dépôt** – numériser avec redressement et envoyer, rien d’autre. Idéal en déplacement quand seul le port de dépôt est ouvert ; il ne demande pas de connexion, le code personnel du lien est la clé – ne transmettez donc pas le lien. Sur le téléphone, choisissez « Sur l’écran d’accueil ». Une fois ouvert avec une connexion, le lien s’ouvre aussi sans réseau ; les numérisations attendent alors sur le téléphone. **Nouveau lien** sous [Paramètres › Sources](/settings/sources) en crée un nouveau – l’ancien cesse aussitôt de fonctionner.

## Boîtes mail et dossiers

- **Boîtes mail** (IMAP) : chaque personne ajoute les siennes sous [Paramètres › Sources](/settings/sources). Chiffrement SSL/TLS (port 993) ou STARTTLS (143) ; *Aucun* uniquement dans le réseau local, car le mot de passe circule alors en clair. Docs n’ouvre que le dossier indiqué et, si vous le souhaitez, marque d’une étiquette les e-mails relevés.
- **Dossiers** (administrateurs) : un partage de scanner monté dans le conteneur (par exemple `/consume`) ou un dossier cloud via WebDAV. Les nouveaux fichiers arrivent sur la pile ; ensuite Docs les garde, les déplace ou les supprime, selon le réglage.
- Si l’adresse ou l’utilisateur d’une boîte mail ou d’un dossier change, saisissez à nouveau le mot de passe – il ne part jamais vers un autre serveur sans qu’on le demande.

## Adresses du réseau local

Les boîtes mail, dossiers cloud, webhooks, ntfy et imports joignent les adresses sur Internet. Les adresses du réseau local (NAS, votre propre serveur mail) restent fermées jusqu’à ce qu’un administrateur les inscrive sous [Paramètres › Sources](/settings/sources) › **Adresses du réseau local** : noms d’hôte, adresses ou réseaux entiers, séparés par des virgules (par exemple `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` dans `.env` complète la liste.
