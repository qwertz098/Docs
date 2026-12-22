# Applications

D'autres applications de la suite déposent leurs fichiers dans Docs – MiniERP avant tout (factures, bons de livraison, documents d'articles et de projets), mais aussi Vereinsheim ou une application de gestion locative. L'application garde une référence et un aperçu, Docs conserve le fichier (versions, contrôle de sécurité, texte, conservation). Chaque application se connecte de la même façon et reste propriétaire de ses dossiers.

## Jetons de service

- Une application accède à Docs avec son propre **jeton de service**. Il agit comme l'application, pas comme une personne : il n'atteint que les documents de cette application et aucun des vôtres, et ne peut modifier ni personnes, ni réglages, ni droits.
- Les administrateurs en créent un sous [Administration › Applications](/admin/apps) : application (par exemple `erp` ou `vereinsheim`) et un libellé. Le jeton n'est affiché **qu'une fois** ; donnez-le à l'application (par exemple dans son `.env`). Docs n'en garde qu'une empreinte.
- **Révoquer** le met hors service immédiatement. Un jeton peut aussi venir de l'environnement du serveur (`DOCS_APP_TOKENS`) ; la page indique quelles applications en ont un, jamais le jeton. Les noms `docs` et `system` sont réservés.

## Connecter une application

- Qui peut lire les documents d'une application, c'est l'application qui le décide. Docs la consulte via son **lien** : l'adresse de l'application et un jeton de droit de lecture que l'application donne pour Docs. Docs envoie à chaque application uniquement son propre jeton et ne l'interroge que sur ses propres documents.
- **L'application enregistre elle-même son lien**, avec son jeton de service : elle envoie son adresse et le jeton à Docs (`POST /api/v1/apps/links`), et les administrateurs en sont informés. Ainsi, aucun administrateur de Docs ne peut diriger le lien d'une application vers son propre serveur. Le jeton est stocké chiffré et n'est plus jamais affiché ; une nouvelle adresse demande à nouveau le jeton. Ce n'est que si le serveur définit `DOCS_APP_LINKS_ADMIN=1` que les administrateurs peuvent définir eux-mêmes des liens sous [Administration › Applications](/admin/apps).
- Le serveur peut aussi le définir dans son environnement : `DOCS_APP_ERP_URL` et `DOCS_APP_ERP_CAN_READ_TOKEN` pour l'application `erp`, de même avec le nom de l'application en majuscules pour toute autre (`DOCS_APP_VEREINSHEIM_URL` …). Un tel lien est affiché sur la page mais ne se modifie que sur le serveur.
- **Tester** sur la carte d'une application l'interroge sur un dossier fictif et indique si elle a répondu comme convenu, refusé le jeton ou n'est pas joignable.
- **Supprimer le lien** arrête aussitôt de consulter l'application : personne ne voit ses documents dans Docs tant que le lien n'est pas redéfini.
- Avec un lien vers l'ERP, Docs est le service de fichiers de l'ERP : le courrier passe par l'ERP et Docs ne relève plus ses propres boîtes aux lettres. Définir un tel lien sur la page demande d'abord confirmation et indique le nombre de boîtes ; après sa suppression, elles sont de nouveau relevées. Les liens d'autres applications ne touchent pas au courrier de Docs.
- Personnes, groupes et connexion ne sont pas partagés par Docs : un service de connexion commun (comme Authentik) donne à chacun un compte pour toutes les applications, et chaque application garde ses propres droits.

## Qui voit les documents d'une application

- L'application possède ses dossiers, Docs n'y enregistre donc aucun droit. Quand vous ouvrez un document d'une application dans Docs, **Docs consulte l'application** pour savoir si vous pouvez lire ce dossier ; sans réponse en trois secondes, la réponse est non. Si l'application ne répond pas, Docs ne la consulte plus pendant cinq secondes – les autres applications sont consultées normalement. Sinon, personne ne peut partager l'espace d'une application avec des personnes ou des groupes, pas même les administrateurs ; le point suivant est la seule exception.
- Une application peut permettre à Docs d'accorder **la lecture par des groupes** (Vereinsheim le fait, l'ERP non). Un administrateur ouvre alors les documents de cette application à un groupe sous [Administration › Personnes](/admin/people) : ses membres lisent **tous** les documents de l'application directement dans Docs, sans que l'application soit consultée, et les trouvent à gauche sous « Documents : … ». Personne n'a ce droit d'office, pas même les administrateurs ; il ne permet ni modification ni suppression. Retiré, il cesse aussitôt.
- Un document d'une application est **en lecture seule** dans Docs : il est modifié et supprimé dans l'application. Les workflows, les modifications de nombreux documents et les agents IA n'y touchent pas.
- Les documents des applications ne sont ni sur votre pile ni dans vos listes ; vous les ouvrez depuis l'application. Les agents et clients API les trouvent avec le filtre de liste `owner_app` (par exemple `owner_app=erp`) – avec vos droits, et seulement ceux que l'application vous laisse lire.
- Sans lien (adresse et jeton), personne ne voit les documents d'une application dans Docs, pas même les administrateurs, sauf par un groupe comme ci-dessus.
- Sans connexion (`DOCS_AUTH=none`), Docs ne consulte jamais une application : les droits d'un compte de l'application ne doivent pas aller à quiconque atteint Docs. Seule l'application lit alors ses documents ; [Administration › Applications](/admin/apps) l'indique.
- Un document que l'application a supprimé disparaît aussi pour vous dans Docs, corbeille comprise ; seule l'application peut le récupérer.
- Les étiquettes, correspondants et types qu'une application définit sont des données de base communes : tout le monde voit leurs noms, même s'ils ne figurent que sur des documents de l'application (les nombres ne comptent que ce que vous pouvez lire). Les termes confidentiels n'ont pas leur place dans les étiquettes d'une application.

## D'abord le fichier, ensuite la référence

- L'application dépose d'abord le fichier dans Docs, puis son dossier. Quand sa propre étape a réussi, elle **confirme** le fichier dans Docs.
- Un fichier que l'application ne confirme pas dans les 24 heures (`DOCS_APP_BIND_HOURS`, le même pour toutes les applications) va à la corbeille, pour qu'il ne reste rien d'inachevé. Une confirmation tardive le fait revenir ; un fichier que l'application a supprimé elle-même reste dans la corbeille.
- Les nouvelles versions d'un fichier s'ajoutent au même document ; les versions antérieures restent inchangées.
- Les fichiers retenus par le contrôle vont en [quarantaine](/admin/quarantine). Les administrateurs n'y voient les fichiers d'une application que comme « fichier de l'application » (par exemple « fichier de l'ERP »), sans nom ni référence, et peuvent les écarter mais jamais les libérer : l'application décide avec son jeton, avec une justification conservée dans l'historique.
- Quand le contrôle d'intégrité trouve le fichier d'un document d'une application manquant ou modifié, son rapport ne nomme que le document de l'application (par exemple « document ERP ») avec l'identifiant et le type de dossier (par exemple `purchase_doc`), jamais le titre. Il en va de même lors du contrôle d'une sauvegarde.
