# Pile et classement

La pile est la porte d’entrée : chaque nouveau document qui n’est pas encore classé. Docs lit le texte (couche de texte, sinon reconnaissance de texte) et suggère titre, date, montant, échéance, correspondant, type et étiquettes. Chaque suggestion indique si elle a été **trouvée dans le texte** ou si elle est **à vérifier**.

## Décider

- Trois grands boutons sous le document : **Classer** reprend les suggestions sûres et classe, **Plus tard** met le document à la fin, **Corbeille** le met à la corbeille. Le document suivant est là aussitôt.
- Chaque décision peut être annulée : **Annuler** dans le message, **Z** ou Ctrl/⌘+Z ; le document revient en haut. **Plus tard** ne change rien au document, donc aucun message ne s’affiche.
- Le classement ne reprend que les valeurs trouvées avec certitude ; les suggestions « à vérifier » restent ouvertes jusqu’à ce que vous les preniez.
- **Dates :** la date du courrier est celle qui suit le lieu (« Paris, le 3 mars 2025 »), qui suit « Date : » ou qui est seule dans l’en-tête – pas une échéance, une période, une date de naissance ni « votre lettre du … ». Les noms de mois sont lus dans les sept langues, les dates chinoises et japonaises aussi. Une date comme 03/04/2025 est lue dans l’ordre de votre pays ([Paramètres › Général](/settings) › Pays : le mois d’abord aux États-Unis, le jour d’abord dans la plupart des pays d’Europe) ; tant qu’aucun pays n’y est choisi, une telle date est marquée « à vérifier ».
- **Balayer sur le téléphone** feuillette la pile et ne décide rien : vers la gauche le document suivant, vers la droite le précédent, et depuis le premier le dernier numérisé. Il n’y a pas d’animation : la carte ne bouge pas sous le doigt et l’écran ne défile pas. La première fois, une courte indication au-dessus des boutons dit quoi faire (× la ferme).
- Au clavier (la carte ou la page a le focus, pas pendant la saisie dans un champ) : **→** ou **↵** classe, **←** plus tard, **Suppr** corbeille, les chiffres **1–9** prennent une suggestion d’étiquette.

## Pourquoi ces suggestions ?

Sous les suggestions, *Pourquoi ces suggestions ?* indique pour chacune son origine : sa **règle de correspondance**, son **nom** dans le texte ou les **mots que Docs a appris** dans cet espace – avec *Afficher*, qui ouvre l’entrée dans [Paramètres › Appris](/settings/learned), où vous pouvez la supprimer. Voir [Ce que Docs a appris](/help/learned).

## Modifier les valeurs et les étiquettes

Un toucher sur une valeur (montant, échéance, type, correspondant …) reprend la suggestion ; un second toucher ou le crayon ✎ l’ouvre pour la modifier. ↵ ou quitter le champ enregistre, Échap annule. Les valeurs modifiées portent « ✎ par vous ». Le nom d’une étiquette ne fait rien au toucher : **×** à côté la retire (avec Annuler), **+ Étiquette** ou le champ *Ajouter une étiquette…* en ajoute une.

**Toujours une tuile :** correspondant, type, date et montant en ont toujours une ; sans suggestion elle est vide et en pointillés (**+ Correspondant**), et un toucher ouvre le champ – correspondant et type proposent ceux qui existent, un nouveau nom est créé. Un montant peut porter sa devise (« 120 CHF »). Au-dessus des tuiles, **Espace** déplace le document vers un autre espace où vous pouvez écrire (affiché seulement s'il y en a plusieurs ; les suggestions sont refaites pour cet espace), et **Objet** lui attribue un objet de son espace – une maison, une voiture – en posant l'étiquette de l'objet (**Aucun objet** la retire). Les deux avec Annuler. Sur un téléphone, tout cela se trouve dans la feuille *Détails*.

## Grand affichage

Un toucher sur la page affiche le document en grand dans l’application, avec toutes les pages et le zoom ; de là, il s’ouvre aussi dans un nouvel onglet ou se télécharge. Sur le téléphone, le bouton en haut à droite de la page alterne entre pleine largeur (la page se déplace alors vers le haut et le bas) et pleine hauteur.

## Pages pivotées et documents semblables

- **La page semble pivotée :** avant de lire un scan, Docs vérifie l'orientation ; s'il est sûr, il lit la page à l'endroit et demande *Pivoter* ou *Laisser* (une ligne sur la carte, les deux avec Annuler). **Pages** (dans les détails) fait pivoter n'importe quelle page à la main ou divise le document – le fichier original n'est jamais modifié.
- **Ressemble à … :** un document qui ressemble à un autre de l'espace (même expéditeur, date et montant, ou texte presque identique) le signale. *Vérifier* l'affiche : ouvrez l'autre, marquez **Pas un doublon** ou mettez celui-ci à la corbeille. Docs ne supprime jamais un doublon de lui-même.
- **Numérisation incomplète :** quand une liasse a été numérisée à nouveau parce qu'il manquait une feuille, Docs compare les pages (leur texte et leurs chiffres, ou l'image de la page sans texte) et le signale sur les deux : « toutes les pages figurent aussi dans …, là-bas en plus la page 3 ». *Supprimer l'incomplète…* montre ce qui est repris dans la complète (étiquettes, type, expéditeur, champs, ASN, note, rappels) et demande où les deux ont des valeurs différentes ; ensuite l'incomplète va à la corbeille, avec Annuler. **Pas incomplète** retire l'indication. Rien ne se fait de soi-même.

## Sur le téléphone et dans les fenêtres étroites

La page remplit le haut de la carte ; en dessous viennent le titre, une ligne avec les valeurs qui y tiennent (correspondant, date, montant, type …), les étiquettes et les étiquettes suggérées en puces, et les trois boutons. Les puces remplissent la largeur – une rangée sur le téléphone, jusqu’à deux dans une fenêtre plus large ; **×** retire une étiquette, un toucher sur une suggestion (**+ Nom**, en pointillés) la prend, les deux avec Annuler ; ce qui ne tient pas est derrière **+N**. Un toucher sur les valeurs (**Détails**), sur **+N** ou sur **+ Étiquette** ouvre tout dans un panneau : toutes les valeurs, toutes les étiquettes, les suggestions d’étiquettes et leur raison. Les titres et noms d’étiquettes longs finissent par « … ».

Les mots inconnus ne sont jamais créés en silence ; les nouvelles étiquettes n’apparaissent que si vous les prenez.

**Largeur de la page sur la carte large :** faites glisser la ligne entre la page et les champs pour élargir ou rétrécir la page (← → quand la ligne a le focus) ; un double-clic rétablit la largeur automatique. Le navigateur la retient.
