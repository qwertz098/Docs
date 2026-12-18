# Payer et fichiers bancaires

Les contrats et l’argent relèvent de l’ERP : Docs est l’endroit où se trouvent les papiers. Un document est rattaché à un contrat par une **étiquette** (par exemple « Assurance auto ») ; Docs ne tient ni contrats, ni comptes, ni écritures. Ce qui appartient au document reste dans Docs.

## Payer une facture

- **Reconnu dans le document :** échéance, montant, IBAN et bénéficiaire sont lus et proposés comme suggestions sur la pile ; les délais peuvent devenir des [rappels](/help/reminders).
- **Code QR pour l’application bancaire** à côté de chaque facture ouverte : le **GiroCode** pour les paiements en euros, la **QR-facture suisse** pour CHF ou EUR vers un IBAN suisse ou liechtensteinois (l’adresse du bénéficiaire et la référence QR ou RF se saisissent une fois sur la facture). Bénéficiaire, IBAN, montant et motif se modifient dans l’encadré ; le code suit aussitôt. **Lire le code QR** reprend dans l’encadré une QR-facture ou un GiroCode imprimé sur la facture numérisée.
- **Contrôle de l’IBAN** pour tous les pays IBAN, hors ligne : longueur, structure et chiffres de contrôle ; pour 13 pays (p. ex. France, Italie, Espagne, Belgique, Pologne) aussi la clé du numéro de compte. Le nom de la banque et le BIC viennent de l’annuaire bancaire intégré (Allemagne, Autriche, Suisse, France, Italie, Espagne, Pays-Bas, Belgique, Royaume-Uni et d’autres). Pour les IBAN allemands, un administrateur peut charger le fichier des codes bancaires de la Bundesbank (TXT de bundesbank.de) sous [Administration › Codes bancaires](/admin/bank-codes) ; il prime et ajoute la ville.
- **Vérification légère du bénéficiaire :** Docs compare avec les bénéficiaires de vos propres factures et avertit quand un correspondant connu a soudain un nouvel IBAN, ou un IBAN connu un autre nom. La vraie vérification du bénéficiaire est faite par votre banque.

Docs ne paie rien et ne comptabilise rien : vous payez dans votre application bancaire, et l’étiquette « payé » (ou le bouton de workflow « Payé ») marque la facture.

## Les fichiers bancaires sont des documents

Les relevés et fichiers de paiement en provenance ou à destination de la banque restent dans Docs comme documents :

- **Relevé de compte :** camt.053 et camt.052 (XML), MT940 (`.sta`) et CSV de la banque en ligne (les formats courants des banques allemandes, autrichiennes, suisses, françaises, néerlandaises, italiennes et espagnoles).
- **Fichier de paiement :** pain.001 (virements SEPA), par exemple produit par l’ERP.

Docs les reconnaît à l’enregistrement et fixe le type de document avec le **compte (IBAN)**, la **période** ou la **date d’exécution**, le **total** (un par devise, jamais additionnés) et le **nombre d’opérations** – recherchables et étiquetables comme tout autre document. Ouverts, ils s’affichent sous forme de **tableau** (date, montant, contrepartie, libellé) au lieu de XML ou de CSV ; le fichier d’origine reste à un clic. Un CSV dont Docs ne connaît pas le format reste un document CSV ordinaire. Docs ne comptabilise rien et ne rapproche rien.

## Factures électroniques

Une **facture électronique** – une XRechnung (XML) ou un PDF auquel les données de la facture sont jointes (ZUGFeRD, Factur-X) – apporte ses valeurs : numéro, date de facture, échéance, montants TTC, HT et de TVA avec la devise, le vendeur avec son n° TVA et son IBAN, les références acheteur et commande, et s'il s'agit d'une facture ou d'un avoir. Docs les propose comme valeurs **de la facture électronique**, avant ce qu'il lit dans le texte : le classement sur la pile les reprend, et sur le document **Reprendre** remplit ce qui est encore vide – une valeur que vous avez saisie vous-même reste toujours. Une XRechnung sans PDF s'affiche sous forme de **tableau** de ses lignes, taxes et totaux ; un PDF garde ses pages et affiche les données de la facture électronique en dessous. Des remarques comme « Le montant HT plus la TVA ne donne pas le montant TTC » apparaissent sur le document, dans votre langue. Docs ne comptabilise rien. Pour l’affichage, le téléchargement et l’envoi, Docs met en page une XRechnung sans PDF sous forme de **PDF** lisible : vendeur, destinataire, lignes, taxes, totaux, paiement et remarques. Chaque page indique que Docs l’a créée à partir du XML ; le fichier XML reste l’original et c’est la facture qui fait foi (**Original** le télécharge).

## Devises

Chaque facture garde sa **devise** (EUR, CHF, GBP, …) ; les montants s’affichent avec elle au format de votre langue. Le GiroCode est réservé à l’euro ; la QR-facture suisse accepte CHF et EUR.

## Pays et année fiscale

Sous [Paramètres](/settings) › Pays, vous indiquez où vous déclarez vos impôts (sans réglage, Docs le déduit de votre langue). Les vues « Impôts année dernière » et « Impôts cette année » suivent son **année fiscale** : Royaume-Uni à partir du 6 avril, Australie à partir du 1er juillet, Nouvelle-Zélande, Inde et Hong Kong à partir du 1er avril, Afrique du Sud à partir du 1er mars, partout ailleurs l’année civile. Un IBAN d’un autre pays reçoit la mention « compte à l’étranger ».
