# Sauvegarde

Une sauvegarde est un **dossier lisible** qui s’ouvre sans Docs :

```
2026-12-11_023000_full/
├─ index.html          recherche, étiquettes, années – à ouvrir dans un navigateur
├─ index.csv           une ligne par document
├─ docs.json           toutes les métadonnées (pour restaurer et importer ailleurs)
├─ files/<espace>/<année>/<date>_<titre>.pdf   les originaux, bit pour bit
├─ database/           copie de la base de données (SQLite seulement)
├─ checksums.sha256    sommes de contrôle : sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

Tout se trouve sous [Administration › Sauvegardes](/admin/backup) (administrateurs).

## Sauvegardes planifiées

- **Rythme :** chaque jour, chaque semaine ou chaque mois à une heure donnée. Les créneaux manqués pendant que Docs était arrêté sont rattrapés au prochain démarrage.
- **Complète ou différentielle :** en mode complet, chaque sauvegarde contient tous les fichiers. Le mode différentiel fait une sauvegarde complète chaque semaine ou chaque mois et, entre les deux, seulement ce qui a été ajouté (`..._diff`, qui renvoie à la sauvegarde complète posée à côté).
- **Rotation :** les N sauvegardes complètes les plus récentes restent avec leurs différentielles ; les plus anciennes sont supprimées. Les sauvegardes faites à la main ne sont jamais supprimées.

## Destination

- **Dossier de sauvegarde :** son propre volume dans Compose (`DOCS_BACKUP_PATH`), de préférence sur un autre disque ou un partage NAS.
- **WebDAV :** Nextcloud, ownCloud, la plupart des NAS – l’adresse du dossier, l’utilisateur, le mot de passe.
- **rclone :** OneDrive, SharePoint (Microsoft 365), S3, SFTP et bien d’autres. Configurez-le avec `docker compose exec docs rclone config`, puis saisissez `remote:folder`. Pour le cloud d’autres fournisseurs, utilisez un remote **crypt** : les fichiers sont chiffrés avant de quitter la maison.
- « Vérifier la destination » teste que la destination est joignable et accessible en écriture.

## Intégrité des données

Avant chaque sauvegarde, Docs relit chaque original et le compare à la somme de contrôle conservée depuis son enregistrement ; la chaîne du journal et les sauvegardes les plus récentes sont vérifiées aussi. En option, cette vérification tourne aussi selon son propre rythme.

- Si la vérification trouve quelque chose, la sauvegarde a quand même lieu (tout ce qui est intact est sauvegardé, les fichiers endommagés sont listés dans `docs.json`), mais **les anciennes sauvegardes ne sont pas supprimées** tant que tout n’est pas rentré dans l’ordre.
- Les constats et les sauvegardes échouées parviennent aux administrateurs par leurs [canaux de rappel](/settings/reminders).

## Chiffrement des fichiers

Docs peut conserver ses fichiers chiffrés sur le disque : originaux, aperçus, copies et quarantaine. Tout fonctionne comme avant. C'est activé dans les nouvelles installations ; dans une installation existante, un administrateur l'active ici. Les fichiers présents sont convertis en arrière-plan et restent lisibles pendant ce temps ; désactiver l'option les déchiffre.

- **La clé** est `files.key` dans le dossier de données, ou `DOCS_FILES_KEY` dans `.env`. **Gardez-en une copie ailleurs : sans elle, les fichiers sont perdus.** Les sauvegardes n'en ont pas besoin.
- **Non chiffrés :** les textes, les titres et l'index de recherche dans la base, les sauvegardes, le dossier d'export et les fichiers en attente dans les dossiers surveillés.
- **Protège** le dossier des fichiers sur un NAS ou un autre disque, et ses copies, tant que la clé n'est pas à côté. Contre le vol de l'ordinateur, seul un disque chiffré protège.
- **Sans Docs**, le script `tools/docs-decrypt.py` lit les fichiers avec la clé.

## Dossier d’export

![Le dossier d’export dans Administration › Sauvegarde](/help/export-folder.png)

Outre les sauvegardes, Docs peut tenir à jour lui-même un **dossier d’export** (Administration › Sauvegardes › Dossier d’export) : les originaux bit pour bit (de chaque document sa version la plus récente : un formulaire rempli tel que rempli), nommés selon un modèle comme `{space}/{year}/{date}_{title}`, un `index.html` pour les chercher hors ligne dans tout navigateur, `index.csv` et `docs.json`. En option, des copies dans `archive/` : les documents aux pages tournées tels qu’affichés, ou un **PDF consultable** de chaque document – tourné comme affiché, avec une couche de texte invisible sur les pages numérisées (les images des pages restent telles quelles). Il s’exécute toutes les quelques minutes quand quelque chose a changé et n’écrit que ce qui a changé ; les documents mis à la corbeille ou fusionnés dans un autre le quittent, les fichiers que vous y avez mis vous-même restent (sauf `index.html`, `index.csv` et `docs.json`, que Docs écrit). Il contient les documents de tous les espaces : ne le partagez qu’avec des personnes qui peuvent tout voir. Ce n’est pas une sauvegarde : ni corbeille, ni anciennes versions, ni restauration. Le dossier est fixé par la personne qui exploite Docs (`DOCS_EXPORT_DIR`, dans Compose `./export`).

## Restaurer

- **Dans l’app :** « Restaurer » à côté d’un jeu ramène chaque document qui manque ici – mêmes identifiants, étiquettes, texte et état de corbeille. Rien n’est écrasé ni supprimé. Ce qu’une installation tout juste démarrée possède déjà (étiquettes, types de documents et types d’objets intégrés, le premier administrateur) est rattaché par son nom au lieu d’être doublé ; les lignes qui ne peuvent pas être restaurées sont listées après la restauration.
- **Revenir entièrement à un état** (tout remplacer) : arrêtez Docs, videz le volume de données, puis `docker compose run --rm docs python -m app.backup restore /backups/<set>`. Avec SQLite, la copie de la base de données est utilisée ; avec PostgreSQL, tout est reconstruit à partir de `docs.json`. Pour un jeu différentiel, indiquez le jeu différentiel ; son jeu complet doit se trouver à côté.
- **Ailleurs :** `docs.json` et `SPEC.md` décrivent tout ce dont un autre programme (ou une IA) a besoin pour reprendre les documents.

## Ce qu'un jeu contient encore

Outre les documents, un jeu contient ce que Docs a appris ([Paramètres › Appris](/settings/learned) : mots de suggestion par espace, destinataires de la boîte commune, catégories de coût des objets) et les listes de réception par mail ; après une restauration, les suggestions et la boîte commune fonctionnent comme avant. Les connexions, les jetons d'agent et d'appareil, les liens de dépôt, les flux de calendrier et les adresses mail secrètes ne sont jamais restaurés comme valides : chacun se reconnecte et crée de nouveaux liens. Le jeu est complet aussi sans copie de la base (PostgreSQL) : chaque table est dans `data/`, les personnes se connectent avec leur mot de passe. Les mots de passe enregistrés des boîtes mail, des sources et de l'IA restent chiffrés avec la clé de l'installation, qui n'est pas dans le jeu – conservez-la à part ; sans elle, il faut les saisir à nouveau. Les documents ouverts avec un mot de passe reviennent avec leur copie déverrouillée (aucun mot de passe nécessaire) ; les mots de passe PDF mémorisés ne sont dans le jeu que chiffrés et ne fonctionnent après une restauration sur une autre machine qu’avec la même clé d’installation. Les pages web et les fichiers Office reviennent avec le PDF que la conversion en a fait ; aucune conversion n’est nécessaire après une restauration.

## Contrats et comptes retirés

Les contrats et les comptes ont quitté Docs (ils relèvent de l'ERP). Au premier démarrage après cette mise à jour, Docs a écrit tous les contrats, valeurs, comptes, écritures, rapprochements de paiement et fichiers de virement dans `removed-contracts-accounts-<date>.json` dans son dossier de données et les a retirés de la base ; les fichiers de relevé sont restés des documents. Chaque jeu de sauvegarde créé depuis contient ce fichier sous `removed/`, afin que MiniERP ou un autre programme puisse reprendre les données. Une restauration remet le fichier dans le dossier de données, afin que les jeux suivants le contiennent encore ; un jeu antérieur à la mise à jour n’importe pas ses contrats et comptes, mais écrit leurs lignes dans un tel fichier et le signale.

## Mises à jour

Avant qu’une mise à jour ne modifie la base de données, Docs crée lui-même une sauvegarde (`…_before-update-<de>-to-<à>`) ; une installation neuve et vide n’en a pas besoin. Si cette sauvegarde échoue – disque plein, dossier où Docs ne peut pas écrire –, Docs ne démarre pas et en donne la raison dans son journal ; un administrateur libère de la place ou répare le dossier (ou, seulement avec sa propre sauvegarde, démarre une fois avec `DOCS_SKIP_PRE_MIGRATION_BACKUP=1`). Cette page montre la dernière mise à jour et sa sauvegarde. Les anciens noms de réglages dans `.env` restent valables avec un avertissement dans le journal. Après une mise à jour, chacun voit une fois les **Nouveautés**.
