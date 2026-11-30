# Lilo Connect – ancien modèle (Home Assistant)

Intégration personnalisée minimale pour les Lilo Connect utilisant le service BLE historique `53e11631-b840-4b21-93ce-081726ddc739`.

## Fonction incluse

Crée deux entités :
- `select` **Mode lumineux** : Photo (`01`), Printemps (`02`), Été (`03`).
- `switch` **Alimentation** : extinction (`00`) et rallumage en restaurant le dernier mode choisi (`01`, `02` ou `03`).

Le protocole historique définit `00=Off`, `01=Photo`, `02=Spring`, `03=Summer`. Il ne documente pas de commande de variation de luminosité. Les commandes utilisent `53e11632-b840-4b21-93ce-081726ddc739`.

## Installation manuelle

1. Décompresser l'archive.
2. Copier le dossier `custom_components/lilo_legacy` dans le dossier `config/custom_components/` de Home Assistant.
3. Redémarrer Home Assistant.
4. Aller dans **Paramètres → Appareils et services → Ajouter une intégration**.
5. Rechercher **Lilo Connect (ancien modèle)**.
6. Saisir l'adresse MAC Bluetooth du Lilo. Pour l'appareil testé dans ce guide : `FE:A7:B3:BC:8F:C8`.

## Important

- Fermer complètement l'application mobile Prêt à Pousser avant d'utiliser l'intégration : le Lilo n'accepte qu'une connexion BLE à la fois.
- Cette version pilote les trois préréglages et l'extinction/rallumage. La variation de luminosité n'est pas documentée par le protocole ancien ; elle n'est donc pas exposée dans Home Assistant.
- La connexion BLE est ouverte uniquement lors de la lecture initiale ou d'un changement de mode ; elle est ensuite fermée.
- L'adresse MAC peut être différente si le Lilo est réinitialisé ou si un autre exemplaire est utilisé.
- Si la lecture initiale échoue mais que les écritures manuelles fonctionnent, les commandes de sélection peuvent néanmoins marcher ; l'entité affichera alors un état inconnu jusqu'au prochain changement.
