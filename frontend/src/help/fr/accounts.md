# Contrats et comptes

Sous [Contrats et comptes](/accounts), Docs rassemble ce qui appartient à un contrat : **compte, crédit, retraite, assurance, épargne**.

- **Documents :** tout ce qui mentionne le numéro de contrat ou l’IBAN s’y rattache automatiquement ; les autres documents peuvent être liés à la main.
- **Historique :** les valeurs tirées des documents – solde de chaque relevé, retraite prévue de chaque relevé annuel, capital restant dû de chaque relevé annuel de crédit, valeur de rachat. Rien n’est calculé ; les valeurs tirées du texte sont des **propositions** (point creux dans le graphique), les soldes issus des fichiers de relevé sont confirmés tout de suite.
- **Échéances :** la date limite de résiliation et la fin du contrat vont dans le calendrier du téléphone et deviennent des rappels.

## Comptes

Les comptes sont des contrats de type « compte ». Leur valeur est le **dernier solde connu** d’après un relevé. Les opérations proviennent de **fichiers de relevé** (CAMT.053/052, MT940, CSV de la banque en ligne). Docs ne se connecte jamais à une banque.

- Après un import, Docs propose quelle opération correspond à quelle facture ouverte (montant et devise, numéro de facture, référence de paiement, IBAN, nom, date). **Uniquement des propositions :** vous confirmez, puis la facture est payée.
- « Sans justificatif » liste les opérations sans reçu ; liez-en un ou marquez « n’a pas besoin de justificatif ».
- **Virement :** cochez des factures ouvertes, vérifiez-les, créez un fichier **pain.001** et chargez-le dans votre banque en ligne. Les fichiers SEPA sont **uniquement en euros**.
- **Vérifié avant que vous ne le receviez :** chaque fichier pain.001 (version 09 ou 03, comptabilisation unitaire ou groupée, instantané) est contrôlé selon les règles du schéma ISO 20022 et les règles SEPA de l’EPC et des banques allemandes – ordre des éléments, format IBAN et BIC, montants, longueurs de texte, jeu de caractères SEPA, euro, sommes. Un fichier qui échoue n’est pas proposé. Les fichiers XSD officiels ne peuvent pas être redistribués avec Docs ; un administrateur peut les placer dans le dossier `DOCS_PAIN_XSD_DIR` (par défaut `xsd` dans le dossier de données), et Docs valide aussi par rapport à eux. Un test avec une vraie banque reste à faire – vérifiez le premier fichier dans votre banque en ligne avant de l’envoyer.
- **Schémas officiels** (à télécharger vous-même, puis dans `DOCS_PAIN_XSD_DIR`) : le [catalogue des messages ISO 20022](https://www.iso20022.org/iso-20022-message-definitions) pour pain.001.001.09, l’[archive des messages ISO 20022](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive) pour pain.001.001.03, les [guides du virement SEPA](https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook) (EPC132-08) et du [virement instantané SEPA](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp) (EPC122-16) de l’EPC, et l’[Anlage 3 de l’accord DFÜ](https://www.ebics.de/de/datenformate) des banques allemandes. [Paramètres › Codes bancaires](/settings/bank-codes) affiche les mêmes liens et les fichiers de schéma que Docs a trouvés.
- **Code QR** à côté de chaque facture ouverte pour l’application bancaire : le **GiroCode** pour les paiements en euros, la **QR-facture suisse** pour CHF ou EUR vers un IBAN suisse ou liechtensteinois (adresse du bénéficiaire et référence QR ou RF saisies une fois sur la facture). **Lire le code QR** reprend dans le bloc de paiement une QR-facture ou un GiroCode imprimé sur la facture scannée.
- **Vérification de l’IBAN** pour tous les pays IBAN, hors ligne : longueur, structure et chiffres de contrôle ; pour 13 pays (p. ex. France, Italie, Espagne, Belgique, Pologne) aussi la clé du numéro de compte. Le nom de la banque et le BIC proviennent de l’annuaire bancaire intégré (Allemagne, Autriche, Suisse, France, Italie, Espagne, Pays-Bas, Belgique, Royaume-Uni et d’autres). Pour les IBAN allemands, un administrateur peut charger le fichier des codes bancaires de la Bundesbank (TXT de bundesbank.de) sous [Réglages › Codes bancaires](/settings/bank-codes) ; il prime et ajoute la localité. Docs vérifie aussi votre historique et avertit quand un correspondant connu a soudain un nouvel IBAN. La vraie vérification du bénéficiaire est faite par votre banque.

## Devises

Chaque compte et chaque contrat a une **devise** (EUR, CHF, GBP, …). Les montants s’affichent avec leur devise au format de votre langue. Les opérations gardent la devise du relevé.

## CSV de n’importe quelle banque

Chaque banque écrit son CSV différemment. Docs reconnaît les formats courants d’Allemagne, d’Autriche, de Suisse, de France, des Pays-Bas, d’Italie et d’Espagne. Pour un format inconnu, il affiche les premières lignes et demande une fois quelle colonne est la date, le montant (ou débit et crédit), le nom, l’IBAN, le libellé et la référence, comment dates et montants sont écrits, le séparateur et la ligne d’en-tête. Docs **mémorise les colonnes par compte** ; « Oublier les colonnes CSV » si la banque change son export.

## Pays et année fiscale

Sous [Réglages](/settings) › Pays, vous indiquez où vous déclarez vos impôts (sans réglage, Docs le déduit de votre langue). Les vues « Impôts année dernière » et « Impôts cette année » suivent son **année fiscale** : Royaume-Uni à partir du 6 avril, Australie à partir du 1er juillet, Nouvelle-Zélande, Inde et Hong Kong à partir du 1er avril, Afrique du Sud à partir du 1er mars, partout ailleurs l’année civile.

## Séparateur décimal et format de date

Docs lit le séparateur décimal et le format de date dans les données, même pour une mise en page inconnue, et les renseigne. Un montant doit correspondre au séparateur décimal : l'autre signe ne peut que grouper les milliers par trois (`1.044,70` avec une virgule décimale, `1,044.70` avec un point décimal) ; tout le reste est refusé, si bien qu'un mauvais réglage n'enregistre jamais un mauvais montant. Les valeurs lisibles de deux façons (`1.044` seul) et les dates qui correspondent à deux formats (`01/02/2026`) sont signalées dans l'aperçu, et l'import attend que vous confirmiez le séparateur décimal ou le format de date ; un modèle de pays les tranche.
