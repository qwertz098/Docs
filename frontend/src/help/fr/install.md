# L’app sur le téléphone

Docs est une application web (PWA) : ouvrez-la dans le navigateur et choisissez **Sur l’écran d’accueil**. L’installation exige **https** – à la maison l’adresse de Caddy, avec son certificat racine sur le téléphone, voir [Accessible de l’extérieur](/help/reach).

- **À la maison :** ouvrez l’adresse sur le réseau domestique et installez ; en déplacement, les numérisations attendent sur le téléphone.
- **En déplacement** avec un VPN, ou via Authelia quand l’app est sur Internet : l’app complète, partout.
- **App de dépôt :** votre lien de dépôt comme app à part – seulement numériser et envoyer.
- Sur le téléphone : en bas Pile, Documents, Numériser, Tâches et **Plus** (contrats et comptes, paramètres, aide, **Téléverser des fichiers** et les numérisations en attente s’il y en a).
- **Numérisations en attente :** celles qui n’ont pas encore atteint Docs sont listées avec leur motif sous [Numériser](/scan) ; leur nombre s’affiche sur Numériser dans la barre. Pour chacune : réessayer, enregistrer en PDF ou supprimer.

## Sur le serveur

Le conteneur Docs tourne sous l’utilisateur 10001. Les dossiers de la machine dans lesquels il écrit – le dossier du scanner (`./consume`) et le dossier de sauvegarde (`./backups`) – doivent appartenir à cet utilisateur, sinon les sauvegardes et « déplacer après reprise » échouent. Une fois, dans le dossier de Docs :

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Montez un partage NAS avec `uid=10001`. Les dossiers d’import doivent seulement être lisibles.
