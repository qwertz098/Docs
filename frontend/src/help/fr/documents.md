# Rechercher, filtrer, demander

[Documents](/documents) affiche d’abord vos **vues** sous forme de tuiles : d’origine *À faire, Impayés, Classés récemment, Impôts cette année, Contrats et assurances, Relevés de compte, Originaux papier, Corbeille* – plus les vôtres.

- **Recherche** en haut : mots, sens ou les deux. Si la saisie ressemble à une question, l’IA répond au-dessus des résultats, avec les sources [1], [2].
- **Mots :** chaque mot doit figurer, le dernier aussi comme début de mot (*fact* trouve *facture*), les « mots entre guillemets » exactement dans cet ordre ; majuscules et accents n’importent pas. Les meilleurs résultats viennent en premier et sont surlignés dans les titres et les extraits. Un document ouvert depuis les résultats les montre surlignés dans son texte : **Résultat suivant** passe au suivant, ✕ retire le surlignage.
- **Filtres** à gauche (téléphone : le bouton « Filtres ») : statut, groupes d’étiquettes, correspondants, types, boîtes. Plusieurs filtres se combinent.
- **Plus de filtres** (à la fin des filtres) : date du document et date d’ajout du/au, une fourchette de montants dans une devise, des étiquettes qu’un document ne porte pas, *une* au lieu de *toutes* les étiquettes choisies, des conditions sur les champs personnalisés (est, n’est pas, avant/sous, après/au-dessus, contient, vide, rempli) et l’ordre – aussi selon un champ personnalisé. Plusieurs correspondants ou types peuvent être choisis. Les vues enregistrées, l’export et *Sélectionner les N résultats* prennent les mêmes filtres.
- **Enregistrer comme vue** transforme la recherche et les filtres en une nouvelle tuile. Les tuiles peuvent être réordonnées et masquées (« Modifier les vues »).
- **Exporter en ZIP** télécharge les originaux de tous les résultats de la recherche, des filtres ou de la vue en cours dans un ZIP avec une liste (CSV). Au-delà de 5 000 documents (`DOCS_EXPORT_MAX`), le fichier contient les premiers et Docs le signale.
- Les longues listes se chargent par morceaux : **Charger plus** à la fin.

## Répondre à un courrier

Sur un courrier, **Répondre** rédige un brouillon de réponse.

1. Docs lit le courrier : qui l'a envoyé (son adresse), les références (numéro client, numéro de facture, numéro de contrat, leur référence, date du courrier), ce que le courrier demande, un délai et la langue. Tout peut être corrigé.
2. Docs demande ce qu'il ne peut pas savoir : accord ou contestation (et pourquoi), quelle date vous proposez, autre chose, s'il faut demander un accusé de réception.
3. **Rédiger le brouillon** écrit la réponse dans la langue du courrier (anglais, allemand, français, espagnol, italien, chinois, japonais) : votre adresse, lieu et date, objet avec les références, formule d'appel, texte, formule de politesse, votre nom. Chaque partie reste modifiable.
4. **PDF** télécharge la lettre en nouveau PDF (les lettres en chinois ou en japonais avec la police libre Noto Sans : un administrateur la charge une fois depuis la lettre – 8 Mo pour le chinois, 4,5 Mo pour le japonais, seul le fichier de police est récupéré ; dans le Docs propre de l’application de bureau, elle se charge toute seule ; seuls les caractères utilisés sont intégrés ; sans elle, un fichier texte) ; **Copier pour un e-mail** et **Ouvrir dans la messagerie** donnent l'objet et le texte d'un e-mail.
5. **Classer la réponse** l'enregistre comme nouveau document dans l'espace du courrier, liée à celui-ci (« Réponse à » / « Réponses » sur les deux), avec l'étiquette d'état *réponse* et, si vous le souhaitez, un rappel du délai avec un champ **À**.

Votre adresse pour les courriers se règle par espace dans [Paramètres › Général](/settings) : votre espace personnel, ou une entité où vous pouvez écrire. Elle n'est jamais envoyée à une IA.

- **IA :** Docs utilise l'IA de la tâche *Réponses aux courriers* (Paramètres › IA ; sans réglage propre, celle des suggestions). Sans IA, le brouillon vient de modèles avec les valeurs trouvées.
- Une IA **hors de votre réseau** n'est utilisée que si un administrateur l'a confirmée dans Paramètres › IA, et Docs redemande alors pour chaque courrier avant d'y envoyer son texte.
- Seules les personnes qui peuvent lire le courrier **et** écrire dans son espace peuvent répondre. Les agents peuvent préparer et rédiger des réponses ; le classement est une proposition qu'une personne confirme.

## Espaces

Chaque document se trouve dans un espace. La page du document l'affiche ; si vous pouvez écrire dans plusieurs espaces, choisissez-en un autre pour y déplacer le document. **Ranger les nouveaux documents dans** (Documents et Numériser) définit où vont les envois, les numérisations et les partages ; chaque bouton d’envoi, la zone de dépôt et le message après l’envoi l’indiquent ; le choix ne vaut que pour cette session et revient à votre propre espace à la déconnexion. **Filtres › Espaces** montre les documents d'un espace. Avec un accès en lecture seule, la page affiche le document sans formulaire et sans les boutons qui le modifient.

## Plusieurs documents à la fois

Cochez des documents dans la liste (la case dans le coin d’une vignette ; **Maj** coche tout jusqu’à la dernière case cochée, aussi avec Maj+Espace ; Échap annule). Quand tout l’affichage est coché, **Sélectionner les N résultats** prend chaque résultat de la recherche ou du filtre, même ceux pas encore chargés.

- La barre en bas les modifie ensemble : **Étiquettes** (ajouter ou retirer), **Type**, **Correspondant**, **Bien** (seuls les documents de l’espace du bien reçoivent son étiquette), **Déplacer**, **Prolonger la conservation** (seulement plus tard), **Relire**, **Supprimer** (dans la corbeille).
- **Champ** dans la barre remplit un champ personnalisé sur tous les documents cochés (ou le vide) ; par nom, c’est le champ de ce nom dans l’espace de chaque document, les documents d’un espace sans ce champ sont ignorés.
- D’abord Docs montre ce qui change : combien de documents changent, lesquels sont déjà ainsi, lesquels sont ignorés et pourquoi (pas le droit, raccourcirait la conservation, …). Puis **Modifier N documents** modifie exactement ceux-là.
- Chaque modification figure dans l’historique de son document, marquée *lot*. **Annuler** dans le message, ou **Annuler le lot** dans l’historique d’un document, rétablit chaque document du lot qui n’a pas été modifié depuis ; la nouvelle lecture du texte reste. Les grands lots tournent en arrière-plan avec leur avancement.
- Un lot compte comme une seule décision pour l’apprentissage : étiqueter 40 lettres d’un coup apprend comme une lettre, pas comme 40.
- Un agent IA utilise la même commande ; supprimer ou déplacer devient une seule proposition pour tout le groupe sous [Tâches](/tasks).

## Courriels, fichiers Office, PDF avec mot de passe

- Les **courriels** (`.eml`, Outlook `.msg`) s’affichent comme un courriel : de, à, copie, date, objet, le texte et les noms des pièces jointes. Le texte est affiché en texte brut – pas d’images, rien n’est chargé de l’extérieur, aucun script. Les valeurs de l’en-tête figurent aussi sous *Champs personnels*, et tout est consultable par la recherche. Les pièces jointes sont seulement listées ; une boîte mail ([Courrier](/help/mail)) les enregistre comme documents à part.
- Les **fichiers Office** (Word, Excel, PowerPoint, LibreOffice : docx, xlsx, pptx, odt, ods, odp) obtiennent leur texte sans service supplémentaire : les tableurs une ligne par rangée, les présentations diapositive par diapositive avec les notes.
- Les **PDF avec mot de passe** (fiches de paie, relevés bancaires, certaines factures) sont rangés tels qu’ils sont arrivés. Sur le document, saisissez le mot de passe et choisissez **Ouvrir** : Docs crée une copie générée par machine pour le texte et les pages ; elle apparaît sous *Fichiers* comme *copie déverrouillée*, est conservée durablement et figure dans chaque sauvegarde, si bien qu’après une restauration aucun mot de passe n’est nécessaire. L’original reste inchangé. Seule une personne peut le faire, pas un agent IA ; après plusieurs mots de passe erronés, Docs attend un moment.
- **Mémoriser le mot de passe** (seulement si vous cochez) : *Pour ce document uniquement* ouvre ses nouvelles versions tout seul ; *Mot de passe connu de cet espace* est essayé sur chaque nouveau PDF verrouillé de l’espace – pratique pour une banque ou un opérateur qui utilise toujours le même mot de passe. Docs l’enregistre chiffré, ne l’affiche plus jamais et n’essaie que des mots de passe enregistrés (rien n’est deviné) ; les agents IA n’en voient jamais, mais leurs envois sont aussi ouverts. Le document affiche *Mot de passe mémorisé* avec **Oublier le mot de passe** ; tous ceux d’un espace sont sous [Paramètres](/settings) › *Espaces* › *Mots de passe PDF mémorisés* (administrateurs et personnes pouvant y écrire) avec nom, dernière utilisation et documents ouverts. Un mot de passe de l’espace nouvellement mémorisé est aussi essayé une fois sur les PDF de l’espace déjà enregistrés et encore verrouillés ; le message et la liste indiquent combien il en a ouvert.

## Pages : pivoter, diviser, fusionner

- **Pages** sur un document affiche toutes les pages : ↺ ↻ font pivoter une page à l'affichage (images, aperçu, grande vue ; une page lue par reconnaissance de texte est relue), ✂ entre deux pages marque une division, **Diviser en N** crée de nouveaux documents à partir de copies des pages. **Aux feuilles de séparation** divise une numérisation par lots aux feuilles de séparation de Docs.
- **Fusionner :** cochez deux documents ou plus dans la liste et choisissez **Fusionner** dans la barre ; ordonnez-les avec ↑ ↓ – un nouveau document est créé à partir de copies de leurs pages (tous du même espace).
- Les originaux ne sont jamais modifiés : ils restent tels quels, quittent la pile et sont liés aux nouveaux documents (*Divisé en*, *Pages de*, *Fusionné à partir de*). Les pages copiées ne sont pas réencodées ; les pages de PDF et d'images JPEG et PNG peuvent être copiées.
- **Les e-mails et les fichiers Office** ne peuvent être ni divisés ni fusionnés (ils n'ont pas de pages à copier), pas plus que les **PDF protégés par mot de passe** tant qu'ils ne sont pas ouverts – ensuite seulement si la protection du PDF permet d'en extraire des pages ; la rotation fonctionne toujours une fois ouvert. Les documents d'**une autre application** (ERP) sont ici en lecture seule : c'est l'application qui modifie leurs pages.
- **Filtres › Statut › Doublons possibles** liste les documents qui ressemblent à un autre de leur espace (même expéditeur, date et montant, ou texte presque identique). Rien n'est jamais supprimé de soi-même ; **Pas un doublon** sur le document retire l'indication.
- **Filtres › Statut › Numérisations incomplètes** liste les documents dont toutes les pages figurent aussi dans un autre document de leur espace qui en a plus (une liasse numérisée à nouveau avec la feuille manquante). L'indication sur le document reprend ce qui était saisi et met l'incomplète à la corbeille ; jamais de soi-même. Quand un agent IA le propose, **Accepter…** sous [Tâches](/tasks) montre la même vérification et demande où les deux ont des valeurs différentes.

## Versions du fichier et envoi par e-mail

- **Versions :** sous *Versions du fichier*, la page du document liste chaque version de son fichier – date, taille, le début de sa somme de contrôle et qui l’a enregistrée ; l’actuelle est marquée, chacune s’ouvre ou se télécharge. **Nouvelle version** enregistre un fichier corrigé ou plus récent ; les anciennes versions restent inchangées, le texte, les pages et les suggestions suivent la nouvelle. Les documents d’une autre application (l’ERP) reçoivent leurs versions de cette application.
- **Envoyer par e-mail :** sur un document, ou pour des documents cochés dans la liste (jusqu’à 50), **Envoyer par e-mail** envoie les originaux à l’adresse que vous saisissez – au choix aussi la copie déverrouillée d’un PDF protégé et le texte lu – via le serveur de messagerie de cette installation. Docs n’envoie jamais rien de lui-même ; un agent IA peut seulement le proposer ([Tâches](/tasks)). L’historique de chaque document nomme le destinataire, jamais le contenu. Un e-mail prend jusqu’à 20 Mo, une personne envoie jusqu’à 20 e-mails par heure (un administrateur peut modifier les deux).
