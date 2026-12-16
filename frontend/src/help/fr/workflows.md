# Automatisations et tâches

Les automatisations sont une boîte à outils : **quand** quelque chose se produit **et** que des conditions sont remplies, **alors** des actions s’exécutent. Configurez-les sous [Paramètres › Automatisations](/settings/workflows). Avec plusieurs personnes, les administrateurs modifient les automatisations communes.

- **Déclencheurs :** un document arrive, est classé, une étiquette est ajoutée, une date approche, un rythme (chaque jour, chaque semaine, chaque mois), un bouton, une **valeur change** (au choix : étiquettes, type, correspondant, montant, une date, un champ propre… ; réenregistrer les mêmes valeurs n’est pas un changement, et le propre changement d’un flux ne le relance jamais).
- **Conditions :** type, étiquettes, correspondant, montant, échéance, statut, voie d’entrée (*source*), **boîte mail** (le nom de la boîte d’où vient un courriel, p. ex. *Envoyés*), texte et champs propres. À l’*arrivée d’un document*, le type n’est souvent que suggéré – pour « boîte mail est Envoyés et type est facture », prenez *est classé*.
- **Actions :** ajouter ou retirer des étiquettes, renseigner un champ (par exemple today, today+14, la suggestion), rappeler (avec un champ **À** : personnes, un espace, un groupe ou l'espace du document, voir [Rappels](/help/reminders)), noter dans le journal.
- Les **boutons** (par exemple « Payé ») apparaissent sur chaque document auquel leurs conditions s’appliquent – aussi sous forme de lien dans les rappels.
- Modèles d’origine : *Reconnaître une facture, Rappeler avant l’échéance, Payé* ; désactivés : *Documents non traités* et *Détruire le papier*.
- **Appliquer aux documents existants** (sur un flux enregistré) exécute ses actions sur les documents déjà présents qui remplissent ses conditions : d’abord un aperçu, puis un lot que l’on peut annuler ; aucun message n’est envoyé pour les anciens documents, une étape de rappel pose seulement son étiquette de tâche.
