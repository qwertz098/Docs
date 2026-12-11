# Contrats et comptes

Sous [Contrats et comptes](/accounts), Docs rassemble ce qui appartient à un contrat : **compte, crédit, retraite, assurance, épargne**.

- **Documents :** tout ce qui mentionne le numéro de contrat ou l’IBAN s’y rattache automatiquement ; les autres documents peuvent être liés à la main.
- **Historique :** les valeurs tirées des documents – solde de chaque relevé, retraite prévue de chaque relevé annuel, capital restant dû de chaque relevé annuel de crédit, valeur de rachat. Rien n’est calculé ; les valeurs tirées du texte sont des **propositions** (point creux dans le graphique), les soldes issus des fichiers de relevé sont confirmés tout de suite.
- **Échéances :** la date limite de résiliation et la fin du contrat vont dans le calendrier du téléphone et deviennent des rappels.

## Comptes

Les comptes sont des contrats de type « compte ». Leur valeur est le **dernier solde connu** d’après un relevé. Les opérations proviennent des **fichiers de relevé** (CAMT.053/052, MT940, CSV de la banque en ligne). Docs ne se connecte jamais à une banque.

- Après un import, Docs propose quelle opération correspond à quelle facture ouverte (montant, numéro de facture, IBAN, nom, date). **Ce ne sont que des propositions :** vous confirmez, et la facture est alors payée.
- « Sans justificatif » liste les opérations auxquelles il manque un justificatif ; liez-en un ou marquez « Pas besoin de justificatif ».
- **Virement :** cochez les factures ouvertes, vérifiez-les, créez un fichier **pain.001** et importez-le dans votre banque en ligne.
- **GiroCode :** un QR code à côté de chaque facture ouverte, pour l’app bancaire.
- **Contrôle de l’IBAN :** clé de contrôle, longueur, banque (pour les IBAN allemands, d’après le fichier des codes bancaires de la Bundesbank – le fichier TXT de bundesbank.de, qu’un administrateur téléverse sous [Paramètres › Codes bancaires](/settings/bank-codes) ; sans lui, les IBAN sont tout de même contrôlés, seuls le nom de la banque et le BIC manquent) et votre historique – Docs vous avertit quand un correspondant connu a soudain un nouvel IBAN. La vraie vérification du bénéficiaire est faite par votre banque.
