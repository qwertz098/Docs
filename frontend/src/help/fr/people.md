# Personnes, espaces, administration

Chaque personne a un **espace personnel** ; les **entités** (foyer, entreprise) ont des membres. Chaque espace peut être partagé en lecture ou en écriture, et chaque document appartient à un espace. Paramètres : [Général](/settings).

## Connexion

- **Sans connexion** (`DOCS_AUTH=none`, configuration `examples/single.env`) : Docs fonctionne pour une seule personne, sur cette machine seulement.
- **Avec connexion** (`DOCS_AUTH=local`) : chaque personne a un identifiant et un mot de passe. `DOCS_ADMIN_LOGIN` et `DOCS_ADMIN_PASSWORD` dans `.env` créent le premier administrateur (une seule fois ; changez ensuite le mot de passe dans Docs). Sans eux, Docs ne démarre pas avec connexion.
- Mot de passe oublié : `docker compose exec docs python -m app.auth set-password <login>`.

## Administration

Les administrateurs voient le groupe **Administration** dans les paramètres : [Personnes](/settings/people) (créer, rôle, actif), [IA](/settings/ai), [Sauvegardes](/settings/backup) et [Import](/settings/import). Ils reçoivent les messages sur les sauvegardes et l’intégrité. Il reste toujours au moins un administrateur actif.
