# L’app sur le téléphone

Docs est une application web (PWA) : ouvrez-la dans le navigateur et choisissez **Sur l’écran d’accueil**. L’installation exige **https** – à la maison l’adresse de Caddy, avec son certificat racine sur le téléphone, voir [Accessible de l’extérieur](/help/reach).

- **À la maison :** ouvrez l’adresse sur le réseau domestique et installez ; en déplacement, les numérisations attendent sur le téléphone.
- **En déplacement** avec un VPN, ou via Authelia quand l’app est sur Internet : l’app complète, partout.
- **App de dépôt :** votre lien de dépôt comme app à part – seulement numériser et envoyer.
- Sur le téléphone : en bas Pile, Documents, Numériser, Tâches et **Plus** (objets, paramètres, aide, **Téléverser des fichiers** et les numérisations en attente s’il y en a).
- **Numérisations en attente :** celles qui n’ont pas encore atteint Docs sont listées avec leur motif sous [Numériser](/scan) ; leur nombre s’affiche sur Numériser dans la barre. Pour chacune : réessayer, enregistrer en PDF ou supprimer.

## Sur le serveur

Le conteneur Docs tourne sous l’utilisateur 10001. Les dossiers de la machine dans lesquels il écrit – le dossier du scanner (`./consume`) et le dossier de sauvegarde (`./backups`) – doivent appartenir à cet utilisateur, sinon les sauvegardes et « déplacer après reprise » échouent. Une fois, dans le dossier de Docs :

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Montez un partage NAS avec `uid=10001`. Les dossiers d’import doivent seulement être lisibles.

**Pages web et fichiers Office en PDF (facultatif) :** ajoutez le profil `render` à `COMPOSE_PROFILES` et mettez `DOCS_RENDER_URL=http://gotenberg:3000` dans `.env`. Gotenberg tourne alors dans son propre conteneur sans internet ; *Statut* dans la barre latérale indique s’il est joignable.

## Application de bureau

Pour Windows, Linux et macOS il existe aussi une [application de bureau](/help/desktop) avec dossier surveillé, *Envoyer vers › Docs*, scanner et icône dans la zone de notification. Au premier démarrage, vous choisissez :

- **Se connecter à un serveur Docs** – Docs tourne sur un serveur ou un NAS (cette page) ; l’application est un client. Pour plusieurs personnes et un accès de partout.
- **Seulement cet ordinateur** – l’application démarre son propre Docs, sans serveur, Docker ni connexion. Pour essayer ou pour une personne sur un PC. Reconnaissance de texte avec Tesseract ; IA seulement via un fournisseur de votre choix ou votre agent d’abonnement – aucun modèle d’IA sur le PC. Plus tard, vous pouvez [passer à un serveur](/help/desktop#passer-a-un-serveur) avec un jeu de sauvegarde.
