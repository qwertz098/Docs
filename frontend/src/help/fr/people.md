# Personnes, espaces, administration

Chaque personne a un **espace personnel** ; les **entités** (foyer, entreprise) ont des membres. Chaque espace peut être partagé en lecture ou en écriture, et chaque document appartient à un espace. Paramètres : [Général](/settings).

## Connexion

- **Sans connexion** (`DOCS_AUTH=none`, configuration `examples/single.env`) : Docs fonctionne pour une seule personne, sur cette machine seulement.
- **Avec connexion** (`DOCS_AUTH=local`) : chaque personne a un identifiant et un mot de passe (au moins 10 caractères) et se connecte sur la carte de connexion de Docs. `DOCS_ADMIN_LOGIN` et `DOCS_ADMIN_PASSWORD` dans `.env` créent le premier administrateur (une seule fois ; changez ensuite le mot de passe dans Docs). La connexion ne fonctionne qu’en **https** ([Accessible de l’extérieur](/help/reach)).
- **Depuis Internet** (`DOCS_AUTH_PROXY=authelia`) : les mêmes comptes se connectent sur la page d’Authelia, avec un second facteur. Avec `external` (par exemple Authentik), les personnes viennent de ce service.
- **Avec un compte auprès d’un service de connexion** (OpenID Connect, `DOCS_OIDC_ISSUER`) : si le serveur l’a activé, la carte de connexion affiche aussi *Se connecter avec …* (Pocket ID, Authentik, un compte d’entreprise). Associez votre compte une fois sous [Paramètres › Général](/settings) › Connexion avec *Associer* et votre mot de passe Docs ; le mot de passe reste valable. Une telle connexion dure 12 heures, sauf réglage contraire.
- Après quelques mauvais mots de passe pour un identifiant depuis une adresse (ou beaucoup depuis une adresse), chaque nouvel essai depuis celle-ci attend plus longtemps, jusqu’à 15 minutes ; depuis une autre adresse le compte fonctionne toujours, personne ne peut donc le bloquer. Cela survit à un redémarrage.
- **Applications et outils d’IA :** l’application de bureau (mode serveur) reçoit une **clé d’appareil** une fois que vous l’avez confirmée – elle peut seulement déposer des fichiers dans votre espace personnel. Les outils d’IA accèdent à Docs via MCP avec une clé qui a vos droits ; supprimer, déplacer, partager, modifier les droits et les autres outils marqués comme propositions deviennent des propositions que vous confirmez, les autres changements sont faits directement, les outils réservés aux personnes sont refusés. Le Docs propre à l’application de bureau (*Seulement cet ordinateur*) exige sa clé d’installation à chaque requête. Voir [Application de bureau](/help/desktop) et [IA](/help/ai).

![Voies de connexion : carte de connexion, service de connexion, clé d’appareil, clé d’installation, clé MCP](/help/signin-paths.png)

## Mot de passe et sessions

- **Nouvelle personne :** un administrateur la crée sous [Administration › Personnes](/admin/people) avec nom, identifiant et e-mail. Un mot de passe donné là est un mot de passe à usage unique : la personne choisit le sien à la première connexion. Sans mot de passe, choisissez **Réinitialiser le mot de passe** pour en obtenir un à usage unique.
- **Définir un mot de passe** pour quelqu’un d’autre exige votre propre mot de passe. Avec Authelia, chaque personne a besoin d’une adresse e-mail.
- **Changer son mot de passe :** [Paramètres › Général](/settings) › Changer le mot de passe. Vos autres appareils sont déconnectés.
- **Se déconnecter** termine cette session ; **Se déconnecter partout** termine les sessions sur tous vos appareils (par exemple après la perte d’un téléphone). Connecté via Authelia, la déconnexion vous déconnecte aussi là-bas.
- **Se déconnecter avec des numérisations en attente :** Docs demande d’abord – les envoyer maintenant, les garder pour vous (elles ne partent qu’à votre prochaine connexion, jamais sous un autre compte) ou les supprimer. L’appareil oublie aussi votre lien de dépôt et la numérisation en cours.
- **Oublié :** un administrateur choisit **Réinitialiser le mot de passe** chez la personne sous [Administration › Personnes](/admin/people) et confirme avec son propre mot de passe. Docs affiche une seule fois un **mot de passe à usage unique** – à transmettre en personne. Les sessions de la personne se terminent ; à la prochaine connexion, elle définit d’abord un nouveau mot de passe.
- **Plus aucun administrateur ne peut se connecter :** sur le serveur `docker compose exec docs python -m app.auth set-password <login>`.
- Il n’y a pas de réinitialisation par e-mail.

## Administration

Les administrateurs ont leur propre entrée de menu **Administration** (à côté des paramètres, sur le téléphone sous *Plus*) : [Personnes](/admin/people) (créer, administrateur, actif, réinitialiser le mot de passe), [IA](/admin/ai), [Sauvegardes](/admin/backup), [Import](/admin/import), [Quarantaine](/admin/quarantine), [Applications](/admin/apps), [Codes bancaires](/admin/bank-codes) et [Langues de la reconnaissance de texte](/admin/ocr-languages). Ils reçoivent les messages sur les sauvegardes et l’intégrité. Il reste toujours au moins un administrateur actif.

Avec plus d’une personne, seuls les administrateurs créent, modifient et suppriment les **étiquettes, correspondants, types de documents et automatisations** communs ; tout le monde les utilise. Le journal ne montre à chacun que les entrées des documents et espaces qu’il peut lire.

## Groupes

Les groupes facilitent l'organisation des accès quand il y a beaucoup de personnes : dans [Administration › Personnes](/admin/people) › **Groupes**, un administrateur crée un groupe (nom, description), y ajoute ou en retire des personnes et donne au groupe un droit de **lecture** ou d'**écriture** sur des entités. Chaque membre reçoit cet accès ; si quelqu'un a aussi un droit propre, le plus élevé compte. Retirer une personne d'un groupe (ou supprimer le groupe) lui retire l'accès immédiatement – listes, recherche, Demander, compteurs, export et l'agent suivent aussitôt.

- Un **espace personnel** n'est ouvert à un groupe que par son propriétaire : [Paramètres › Général](/settings) › l'espace › *Partager avec un groupe*.
- **Service de connexion en amont :** avec `DOCS_AUTH_PROXY=external` (par exemple Authentik), un groupe peut *reprendre ses membres du service de connexion* : qui est dans le groupe du même nom là-bas est membre dans Docs, vérifié à chaque connexion. Avec `authelia`, Docs fait foi et écrit les noms des groupes dans le fichier d'utilisateurs d'Authelia (utilisables dans ses règles d'accès).
- **OpenID Connect :** avec `DOCS_OIDC_ISSUER`, les groupes peuvent de la même façon reprendre leurs membres de ce service ; les membres du groupe d’administrateurs (`docs-admins`) deviennent administrateurs. Les deux sont vérifiés à chaque connexion.
- **Les droits cessent immédiatement :** retirer une personne d'un groupe, un groupe d'un espace ou un membre d'un espace prend effet tout de suite ; *Annuler* rend le droit.
- **Limite avec un service de connexion en amont :** après *Se déconnecter partout* ou une réinitialisation du mot de passe, Docs refuse les sessions du service qu'il a déjà vues. Une session que Docs n'a jamais vue (connecté au service, Docs pas encore ouvert) reste valable jusqu'à son expiration au service (Authelia : `session.expiration` et `inactivity`).
