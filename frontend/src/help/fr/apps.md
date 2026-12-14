# Applications et l'ERP

D'autres applications de la suite déposent leurs fichiers dans Docs – l'ERP avant tout : factures, bons de livraison, documents d'articles et de projets. L'ERP garde une référence et un aperçu, Docs conserve le fichier (versions, contrôle de sécurité, texte, conservation).

## Jetons de service

- Une application atteint Docs avec son propre **jeton de service**. Il agit comme l'application, pas comme une personne : il n'atteint que les documents de cette application et aucun des vôtres, et il ne peut modifier ni personnes, ni réglages, ni droits.
- Les administrateurs en créent un sous [Administration › Applications](/admin/apps) : application (par exemple `erp`) et un libellé. Le jeton n'est affiché **qu'une fois** ; donnez-le à l'application (par exemple dans le `.env` de l'ERP). Docs n'en garde qu'une empreinte.
- **Révoquer** le met hors service immédiatement. Un jeton peut aussi venir de l'environnement du serveur (`DOCS_APP_TOKENS`) ; la page indique quelles applications en ont un, jamais le jeton. Les noms `docs` et `system` sont réservés.

## Qui voit les documents de l'ERP

- L'ERP possède ses opérations, Docs n'y enregistre donc aucun droit. Quand vous ouvrez un document de l'ERP dans Docs, Docs **demande à l'ERP** si vous pouvez lire cette opération ; sans réponse en trois secondes, la réponse est non. Si l'ERP ne répond pas, Docs ne l'interroge plus pendant cinq secondes. L'espace de l'ERP ne peut être partagé ni avec des personnes ni avec des groupes – administrateurs compris.
- Un document de l'ERP est **en lecture seule** dans Docs : il est modifié et supprimé dans l'ERP. Les workflows, les modifications groupées et les agents IA n'y touchent pas.
- Les documents de l'ERP ne sont ni sur votre pile ni dans vos listes ; vous les ouvrez depuis l'ERP. Les agents et les programmes API les trouvent avec le filtre de liste `owner_app=erp` – avec vos droits, et seulement ceux que l'ERP vous laisse lire.
- Sans l'adresse de l'ERP (`DOCS_ERP_URL`) et sa clé (`DOCS_ERP_TOKEN`), personne ne les voit dans Docs – administrateurs compris.
- Sans connexion (`DOCS_AUTH=none`), Docs ne demande jamais à l'ERP : les droits d'un compte de l'ERP ne doivent pas passer à quiconque atteint Docs. Seul l'ERP lit alors ses documents ; [Administration › Applications](/admin/apps) l'indique.
- Un document que l'ERP a supprimé disparaît aussi pour vous dans Docs, corbeille comprise ; seul l'ERP peut le faire revenir.
- Les étiquettes, correspondants et types que l'ERP pose sont des données de base communes : tout le monde voit leurs noms, même s'ils ne sont que sur des documents de l'ERP (les nombres ne comptent que ce que vous pouvez lire). Les termes confidentiels n'ont pas leur place dans les étiquettes de l'ERP.

## D'abord le fichier, ensuite la référence

- L'ERP dépose d'abord le fichier dans Docs, puis son opération. Quand sa propre étape a réussi, il **confirme** le fichier dans Docs.
- Un fichier que l'ERP ne confirme pas dans les 24 heures (`DOCS_ERP_BIND_HOURS`) va à la corbeille, pour qu'il ne reste rien d'inachevé. Une confirmation tardive le fait revenir ; un fichier que l'ERP a supprimé lui-même reste dans la corbeille.
- Les nouvelles versions d'un fichier s'ajoutent au même document ; les anciennes restent inchangées.
- Les fichiers retenus par le contrôle vont en [quarantaine](/admin/quarantine). Les administrateurs n'y voient les fichiers de l'ERP que comme « fichier de l'ERP », sans nom ni référence, et peuvent les supprimer mais jamais les libérer : c'est l'ERP qui décide avec son jeton, avec un motif conservé dans l'historique.
- Si le contrôle d'intégrité trouve le fichier d'un document de l'ERP manquant ou modifié, son rapport ne nomme que « document de l'ERP » avec l'id et le type d'enregistrement (par exemple `purchase_doc`), jamais le titre. Il en va de même lors de la vérification d'une sauvegarde.
