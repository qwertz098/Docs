# Objets

Un **objet** est quelque chose dont les papiers et les coûts vont ensemble : une maison, un appartement, une voiture. Sous [Objets](/objects), chaque objet regroupe ses documents par sa **propre étiquette** et suit ses coûts dans les grandes lignes – volontairement simple : pas de location, pas de locataires, pas de comptabilité.

## Créer un objet

**Nouvel objet :** choisissez le type (**Bien immobilier** ou **Véhicule** ; un administrateur peut en ajouter d’autres), un nom, l’espace auquel il appartient, l’adresse (bien) ou l’immatriculation (véhicule) et, pour un bien, la surface habitable en m². Docs crée l’étiquette en même temps (ou reprend une étiquette existante de ce nom). Qui peut lire ou écrire dans l’espace peut lire ou modifier l’objet – groupes compris.

Tout document de cet espace portant l’étiquette appartient à l’objet : étiquetez-le sur la pile, par une [règle de classement](/help/filing), un [workflow](/help/workflows) ou `#étiquette` dans un e-mail transféré.

## Coûts

De chaque document étiqueté, Docs lit :

- le **montant**,
- la **période** – une période de facturation dans le courrier (« période du 01.07.2025 au 30.06.2026 », « pour l’année 2026 »), sinon la date du document,
- la **catégorie de coût** – bien : électricité, gaz, eau/assainissement, chauffage, ordures ménagères, nettoyage des rues, taxe foncière, assurance, réparation/entretien ; véhicule : carburant/recharge, assurance, taxe sur les véhicules, garage/entretien, contrôle technique, pneus, stationnement/péages, financement/leasing,
- pour un véhicule, le **kilométrage** (les factures de garage l’indiquent souvent).

Ce sont des **propositions** : vérifiez-les sous *Coûts à confirmer*, corrigez ce qui est faux et **Confirmez** – ou indiquez qu’un document n’est **Pas un coût** (un contrat, une lettre). Seuls les coûts confirmés comptent. Retirer l’étiquette d’un document (ou le déplacer dans un autre espace) met son coût confirmé de côté – ni compté ni affiché – et remettre l’étiquette le fait revenir tel quel ; un coût que personne n’a encore confirmé est simplement relu. Un avoir est proposé comme coût négatif (argent remboursé), un rappel de paiement sans montant, car il reprend une facture – saisissez les frais de rappel s’ils doivent compter.

## Coûts par année

La page de l’objet affiche les coûts **par année et par catégorie** sous forme de tableau et de graphique, l’évolution par rapport à l’année précédente et – lorsque la référence est connue – les coûts **par m²** (surface habitable) ou **aux 100 km** (kilomètres parcourus dans l’année d’après les relevés). Un coût dont la période couvre deux années est réparti entre elles au prorata des jours. **CSV (tableau)** et **CSV (tous les coûts)** téléchargent les chiffres pour un tableur, dans votre langue. Les montants dans des devises différentes ne sont jamais additionnés : les totaux, par m² et par 100 km sont dans la devise de la plupart des coûts, et les coûts dans une autre devise ont leur propre total (aussi dans la liste des objets et dans le CSV).

## Apprendre les catégories

Docs reconnaît une catégorie à ses mots-clés et apprend de ce que vous confirmez – par espace, comme pour les étiquettes : après quelques factures d’eau confirmées du même fournisseur, la suivante est proposée comme eau même si le mot n’y figure pas. Ce qui a été appris figure sous [Paramètres › Appris](/settings/learned) (*Catégories de coût des objets*), où vous pouvez le supprimer. Rien de ce qui est appris dans un espace n’apparaît dans un autre.

## Pour d’autres programmes

Les objets, leurs documents et les coûts lus sont accessibles par l’API et MCP avec les mêmes droits. Une application de gestion locative ou l’ERP peut faire davantage (locataires, loyers, décompte de charges) et utiliser Docs pour les papiers.
