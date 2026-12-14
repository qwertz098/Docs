# OpenTodo

Si vous utilisez [OpenTodo](https://open-todo.app/) (un gestionnaire de tâches que vous hébergez vous-même), un document peut y devenir une tâche ou une note, ou être lié à une existante. La tâche appartient à OpenTodo, le document à Docs : Docs ne garde qu’une référence et affiche son titre, son échéance et son état.

## Connecter

- Sous [Paramètres › OpenTodo](/settings/opentodo), saisissez l’adresse de votre OpenTodo et votre propre **jeton d’API** (dans OpenTodo : Paramètres → Intégrations → Jetons d’API, accès *complet*). Docs le vérifie avant d’enregistrer ; le jeton est stocké chiffré et envoyé uniquement à cette adresse.
- **Vérifier la connexion** affiche le compte et la version du serveur et charge vos projets ; choisissez-en un pour les nouvelles tâches, ou la boîte de réception.
- *Terminée dans OpenTodo : l’étiquette « à faire » devient « fait »* change l’étiquette de statut d’un document dès que sa dernière tâche ouverte est terminée.
- Votre connexion et vos liens n’appartiennent qu’à vous : personne d’autre ne les voit ni ne les utilise. **Déconnecter** supprime le jeton ; les liens restent pour une connexion ultérieure.

## Tâches et notes à partir d’un document

- Sur un document, l’encadré **Tâches dans OpenTodo** propose **Créer une tâche**, **Créer une note** et **Lier…**. Une tâche est préremplie : une facture avec montant et échéance devient « Payer : partenaire montant », à son échéance ; le texte indique partenaire, montant, date et ASN et contient un lien vers le document.
- Sur la pile, **Tâche** se trouve dans les détails (sur le téléphone dans la feuille *Détails*).
- Dans la liste des documents, cochez des documents et choisissez **Tâche** dans la barre : une tâche par document, ou une pour tous (50 au plus).
- **Rappeler** sur un document peut créer une tâche à la place, à échéance du jour choisi.
- Dans les automatisations, l’étape **créer une tâche dans OpenTodo** en crée une avec la connexion de la personne qui a agi, sinon celle de l’auteur ; elle est ignorée si aucun n’est connecté ou si une tâche ouverte est déjà liée.

## Lier une tâche existante

**Lier…** cherche vos tâches et notes par mots, ou prend un lien copié dans OpenTodo (ou son identifiant). **×** supprime seulement le lien dans Docs (avec Annuler) ; la tâche reste dans OpenTodo.

## Terminée, supprimée, chiffrée

- Terminée ou supprimée revient par **webhook**. Docs le configure dans OpenTodo quand il le peut ; OpenTodo n’envoie vers le réseau local que si son propriétaire l’autorise (*Autoriser les cibles du réseau privé*). Sinon, les paramètres affichent l’adresse à saisir dans OpenTodo et acceptent son secret. Sans webhook, l’état est récupéré à l’ouverture d’un document.
- Avec un compte OpenTodo **chiffré de bout en bout**, la création et l’état fonctionnent, mais Docs ne peut ni lire les titres ni chercher : collez plutôt le lien de la tâche.
- Les agents (MCP) agissent avec vos droits : ils peuvent créer et lier, mais vous seul connectez ou déconnectez.

## Pour les administrateurs : OpenTodo à côté de Docs

Avec le profil Compose `opentodo`, l’image officielle d’OpenTodo tourne dans son propre conteneur à côté de Docs (README › OpenTodo › In the Compose file). Définissez `DOCS_OPENTODO_URL=http://opentodo:8080` et `DOCS_OPENTODO_PUBLIC_URL` (l’adresse que les personnes ouvrent, via Caddy avec `DOCS_TODO_SITE=on` ou son propre port dans le réseau domestique) : l’adresse dans Paramètres › OpenTodo est alors fixe, chacun saisit seulement son jeton et le webhook vers Docs se configure tout seul. Le premier compte demande le code de configuration de `docker compose logs opentodo`. Les sauvegardes emportent les données d’OpenTodo ; restaurez-les avec `opentodo restore` pendant qu’OpenTodo est arrêté (`opentodo/README.txt` dans la sauvegarde).
