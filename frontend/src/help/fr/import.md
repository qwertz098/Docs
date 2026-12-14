# Importer depuis Paperless-ngx et Papra

Sous [Administration › Import](/admin/import) (administrateurs), vous reprenez des documents depuis Paperless-ngx, Papra ou une sauvegarde Docs – avec étiquettes, correspondants, types, texte, ASN, notes et champs personnels. Les fichiers restent identiques bit pour bit, le texte existant est repris (pas de seconde reconnaissance de texte). Ce qui est déjà ici est ignoré, si bien qu’une deuxième exécution n’ajoute que les nouveautés. Les documents importés comptent comme classés ; les automatisations ne se déclenchent pas pour eux.

D’abord **Vérifier** (compte ce qui est présent), puis **Lancer l’import**. L’import tourne en arrière-plan et peut être arrêté.

## Paperless-ngx : export (recommandé)

1. Exportez dans Paperless : `docker compose exec webserver document_exporter ../export` (sans `--passphrase` ; `--zip` fonctionne aussi).
2. Dans le `.env` de Docs : `PAPERLESS_IMPORT_DIR=/path/to/paperless/export` – Docs voit le dossier en lecture seule sous `/import/paperless`.
3. Import › Paperless-ngx : export, choisissez le dossier, Vérifier, Lancer.

Sont repris : titre, contenu, date, correspondant, type, étiquettes avec leur règle de correspondance et leur couleur, ASN, notes et champs personnalisés. Les documents portant l’étiquette de boîte de réception de Paperless arrivent sur la pile. La corbeille seulement si la case est cochée.

## Paperless-ngx : API

L’adresse et un jeton API (Paperless : profil › jeton d’authentification API). Le jeton ne sert que pour cette exécution et n’est pas stocké. Pratique quand Paperless tourne sur une autre machine.

## Papra : dossier de données

Papra n’a pas d’export propre ; Docs lit directement son dossier de données :

1. Dans le `.env` de Docs : `PAPRA_IMPORT_DIR=/path/to/papra/app-data` (le dossier avec `db/` et `documents/`).
2. Import › Papra : dossier de données, Vérifier, Lancer.

Les fichiers que Papra garde chiffrés ne passent que par l’API.

## Papra : API

L’adresse et une clé API avec les permissions `organizations:read`, `documents:read` et `tags:read` (Papra : paramètres › clés API). Toutes les organisations du compte sont reprises.

## Sauvegarde Docs

Un jeu de sauvegarde sous `/import` ou dans le dossier de sauvegarde – pour passer d’une installation à une autre ou en fusionner deux.
