# Carnet du chasseur

Bestiaire et statistiques pour **Way of the Hunter** (PC), lus directement dans la sauvegarde du jeu.
L'outil lit `SaveData.sav` sans jamais la modifier et crée une page `carnet_du_chasseur.html`.

- Bestiaire des 60 espèces du jeu, rangées par DLC (28 dans le jeu de base, 32 dans les DLC) : prises, mâles/femelles, records, poids total, tirs mortels, armes enregistrées, et logo du meilleur trophée gardé en taxidermie (ou « Manquant »), pelages rares compris
- Animaux vivants : tous ceux de la carte en cours, avec âge, qualité et zone (vallée des Nez-Percés ; nom de la carte ailleurs), une carte où ils sont placés, et les zones où chercher les ★★★★★ ; les fourrures rares en premier
- Charte des scores de trophée : score exact selon la qualité et l'âge, et rang de chaque trophée
- Prédit ou réel : le carnet note le trophée prédit de chaque mâle vivant (`predictions.json`), le compare quand tu le prélèves et affine ses estimations
- Trophées : taxidermies (avec l'animal exposé), progression par carte, grille des trophées, albinos et animaux rares
- Panthéon de la honte : trophées abandonnés, mâles tués trop jeunes, carnages et animaux percutés en voiture
- Carte de chasse : le résumé d'un jour exporté en PNG, avec la plus belle tuerie du jour et une médaille si elle bat un record
- La plus belle tuerie : plus gros combo de prises en 1, 5 et 10 minutes, avec le détail
- Statistiques, prises d'un jour précis (résumé ou détail) et journal de chasse complet
- Cartes à collectionner : chaque prise donne un booster de famille, ou celui du DLC où tu chasses (photos chargées depuis Wikipédia)
- Extension ultra secrète : 20 personnages de jeux vidéo par famille (image chargée depuis Wikipédia, les wikis des jeux ou les sites officiels, sinon pixel art), à tirer une fois toutes les cartes classiques de la famille trouvées
- Mode direct pendant que tu joues (`--watch`)

## Utilisation

Télécharge la version prête à l'emploi (Python inclus), décompresse-la, puis lance
`Jouer avec le carnet.bat` ou `Voir mes stats.bat`. Voir `LISEZMOI.txt`.

Le carnet se met à jour tout seul au lancement à partir de `woth_stats.py` sur la branche `main`.
Pour publier une nouvelle version, augmente `VERSION` dans `woth_stats.py`.

## Développement

`template.html` est la page ; elle est intégrée dans `woth_stats.py` (`TEMPLATE = r'''...'''`).
Après toute modification de la page, réintègre-la dans le script.
Dépendance : `pip install pyooz` (décompression Oodle).

Logos de secours : [game-icons.net](https://game-icons.net) (CC BY 3.0).
