# IA et agent (abonnement)

Sous [Paramètres › IA](/settings/ai), vous choisissez un service pour chaque tâche : **suggestions, questions, reconnaissance de texte, recherche sémantique**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service.
- **Agent (abonnement) :** Claude Code, Codex ou OpenCode avec votre abonnement au lieu d’une clé API. Installez-le et connectez-vous directement dans les paramètres (terminal avec un lien cliquable). L’agent n’a ni shell ni fichiers ; avec les outils de Docs, il agit comme la personne qui pose la question, ne voit que ce qu’elle peut voir et ne modifie que par proposition. Un abonnement est personnel.
- **Son propre conteneur :** avec Compose, l’agent tourne dans le conteneur `agent` (ajoutez le profil `agent` à `COMPOSE_PROFILES`), sans les données, la base de données ni le `.env` de Docs. Docs n’y lance que les commandes prévues (exécuter, installer, se connecter, se déconnecter, état) ; avec les outils de Docs activés, l’agent ne les atteint qu’avec un jeton de courte durée. Sans Compose (pour essayer, Windows), il tourne dans le processus de Docs, à côté de ses données – la page des paramètres l’indique.
- Les services hors de votre réseau ne fonctionnent qu’après avoir confirmé que le contenu des documents y est envoyé.
