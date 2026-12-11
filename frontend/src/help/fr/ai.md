# IA et agent (abonnement)

Sous [Paramètres › IA](/settings/ai), vous choisissez un service pour chaque tâche : **suggestions, questions, reconnaissance de texte, recherche sémantique**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service.
- **Agent (abonnement) :** Claude Code, Codex ou OpenCode avec votre abonnement au lieu d’une clé API. Installez-le et connectez-vous directement dans les paramètres (terminal avec un lien cliquable). L’agent n’a ni shell ni fichiers ; avec les outils de Docs, il agit comme la personne qui pose la question, ne voit que ce qu’elle peut voir et ne modifie que par proposition. Un abonnement est personnel.
- **Son propre conteneur :** avec Compose, l’agent tourne dans le conteneur `agent` (ajoutez le profil `agent` à `COMPOSE_PROFILES`), sans les données, la base de données ni le `.env` de Docs. Docs n’y lance que les commandes prévues (exécuter, installer, se connecter, se déconnecter, état) ; avec les outils de Docs activés, l’agent ne les atteint qu’avec un jeton de courte durée. Sans Compose (pour essayer, Windows), il tourne dans le processus de Docs, à côté de ses données – la page des paramètres l’indique.
- Les services hors de votre réseau ne fonctionnent qu’après avoir confirmé que le contenu des documents y est envoyé.
## Outils d’IA sur cet ordinateur (application de bureau)

Le Docs propre à l’application de bureau n’apporte aucun modèle d’IA : au choix, les fournisseurs extérieurs, votre propre service (un Ollama ou LM Studio que vous faites tourner vous-même, comme *service propre*) et les agents de votre abonnement – les services Compose n’y sont pas proposés.

Avec l’[application de bureau](/help/desktop) en mode *Seulement cet ordinateur*, les outils d’IA locaux atteignent Docs via MCP à l’adresse `http://127.0.0.1:<port>/mcp` avec une clé. L’application montre l’adresse, la clé et des réglages prêts à l’emploi pour Claude Code (`claude mcp add …`), Claude Desktop et d’autres clients MCP sous *Cet ordinateur › Connecter des outils d’IA* ; **Renouveler le jeton** exclut l’ancienne clé. La clé ouvre tous les documents de ce Docs – gardez-la comme un mot de passe.

Les agents de votre abonnement (Claude Code, Codex, OpenCode) tournent dans ce mode à l’intérieur de Docs et ont besoin de **Node.js** sur l’ordinateur ; l’application ne le fournit pas. S’il manque, [Réglages › IA](/settings/ai) l’indique – installez-le depuis [nodejs.org](https://nodejs.org/).
