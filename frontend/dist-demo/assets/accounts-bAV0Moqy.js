var e=`# Contrats et comptes

Sous [Contrats et comptes](/accounts), Docs rassemble ce qui appartient à un contrat\xA0: **compte, crédit, retraite, assurance, épargne**.

- **Documents\xA0:** tout ce qui mentionne le numéro de contrat ou l’IBAN s’y rattache automatiquement\xA0; les autres documents peuvent être liés à la main.
- **Historique\xA0:** les valeurs tirées des documents – solde de chaque relevé, retraite prévue de chaque relevé annuel, capital restant dû de chaque relevé annuel de crédit, valeur de rachat. Rien n’est calculé\xA0; les valeurs tirées du texte sont des **propositions** (point creux dans le graphique), les soldes issus des fichiers de relevé sont confirmés tout de suite.
- **Échéances\xA0:** la date limite de résiliation et la fin du contrat vont dans le calendrier du téléphone et deviennent des rappels.

## Comptes

Les comptes sont des contrats de type «\xA0compte\xA0». Leur valeur est le **dernier solde connu** d’après un relevé. Les opérations proviennent des **fichiers de relevé** (CAMT.053/052, MT940, CSV de la banque en ligne). Docs ne se connecte jamais à une banque.

- Après un import, Docs propose quelle opération correspond à quelle facture ouverte (montant, numéro de facture, IBAN, nom, date). **Ce ne sont que des propositions\xA0:** vous confirmez, et la facture est alors payée.
- «\xA0Sans justificatif\xA0» liste les opérations auxquelles il manque un justificatif\xA0; liez-en un ou marquez «\xA0Pas besoin de justificatif\xA0».
- **Virement\xA0:** cochez les factures ouvertes, vérifiez-les, créez un fichier **pain.001** et importez-le dans votre banque en ligne.
- **GiroCode\xA0:** un QR code à côté de chaque facture ouverte, pour l’app bancaire.
- **Contrôle de l’IBAN\xA0:** clé de contrôle, longueur, banque (avec la liste des codes bancaires de la Bundesbank) et votre historique – Docs vous avertit quand un correspondant connu a soudain un nouvel IBAN. La vraie vérification du bénéficiaire est faite par votre banque.
`;export{e as default};