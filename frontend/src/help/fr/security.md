# Sécurité et accès

- **Bac à sable (facultatif) :** vérifie et lit chaque fichier venant de l’extérieur dans son propre conteneur, sans internet, base de données ni stockage. S’il ne répond pas, le fichier part en quarantaine.
- **Seul le port de dépôt public (facultatif) :** de l’extérieur, seul le dépôt est joignable ; l’app elle-même reste sur le réseau domestique.
- **L’app complète en déplacement :** via un VPN (Fritzbox, WireGuard, Tailscale) – rien d’autre n’est alors public.
- Les originaux ne sont jamais modifiés ; chaque modification figure dans le journal (avec une chaîne de sommes de contrôle).
