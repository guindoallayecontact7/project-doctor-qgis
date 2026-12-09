# Contrôles de Project Doctor 1.0.2

Niveaux : **à corriger** (le projet s'ouvrira mal ailleurs), **avertissement** (risque), **information**.

## Sources (SRC)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| SRC-01 | Couche dont la source est introuvable ou illisible | à corriger | Relier au fichier de même nom trouvé dans le dossier du projet, son parent ou l'ancien dossier. Plusieurs fichiers trouvés : choix dans une liste. Aucun : sélecteur de fichier. Plusieurs couches d'un même dossier retrouvées ensemble : « Tout relier » en un clic. Un fichier qui ne s'ouvre pas laisse l'ancienne source en place. |
| SRC-02 | Projet enregistré en chemins absolus | avertissement | Passer en chemins relatifs et enregistrer. |
| SRC-03 | Données sur un autre lecteur ou un partage réseau | avertissement | Aucune : copier les données près du projet (ou utiliser l'onglet Partager). |
| SRC-04 | Couche temporaire, perdue à la fermeture de QGIS (avertissement seulement si elle est vide) | à corriger | Enregistrer en GeoPackage à côté du projet (ne s'annule pas). |
| SRC-05 | Couches de services en ligne, vides sans connexion | information | |
| SRC-06 | Mot de passe de base de données stocké dans le projet | avertissement | Aucune dans le projet ; l'onglet Partager retire les mots de passe du paquet. |
| SRC-07 | Couches qui s'ouvrent sur ce poste mais sont rangées hors du dossier du projet (Téléchargements, Documents, OneDrive personnel…) : elles manqueront si le dossier est partagé ou synchronisé. Un seul constat, avec les dossiers concernés | avertissement | Aucune sur place : l'onglet Partager les met dans le paquet, ou déplacer les données dans le dossier du projet. |

## Cartographie (CAR)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| CAR-01 | Police non installée (étiquettes, étiquettes par règles, symboles de police, étiquettes, barres d'échelle et légendes des mises en page) | à corriger | Remplacer par une police installée partout où elle sert. |
| CAR-02 | SVG ou image introuvable (styles, mises en page) | à corriger | Relier au fichier de même nom trouvé, ou en choisir un. |
| CAR-03 | SVG ou image pris hors du dossier du projet (hors bibliothèque QGIS) | avertissement | Copier dans `symbols/` à côté du projet. |
| CAR-04 | Mise en page qui renvoie à une couche absente du projet : carte, table attributaire, atlas, légende | avertissement | |

## SCR

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| SCR-01 | Couche sans système de coordonnées | à corriger | |
| SCR-02 | Couches dans un autre SCR que le projet, reprojetées à la volée | information | |
| SCR-03 | Mesures en degrés : projet en SCR géographique sans ellipsoïde, ou expressions `area()`, `length()`, `perimeter()` sur une couche en SCR géographique | avertissement | |

## Performance (PERF)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| PERF-01 | Raster de plus de 25 millions de pixels sans pyramides | avertissement | Créer les pyramides (fichier `.ovr` externe, ne s'annule pas). |
| PERF-02 | Couche vecteur fichier d'au moins 10 000 entités sans index spatial | avertissement | Créer l'index spatial (annulable pour un shapefile). |
| PERF-03 | Shapefile proche de la limite de 2 Go (fichier `.shp` ou `.dbf` d'au moins 1,8 Go) : avertissement par couche. Noms de champ de 10 caractères, peut-être tronqués : un seul constat d'information pour tout le projet ; les noms KML standard `tessellate` et `visibility` sont ignorés | avertissement / information | |

## Qualité (QUAL)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| QUAL-01 | Géométries invalides, sur les 5 000 premières entités de chaque couche (réglable dans l'algorithme de traitement) | avertissement | Aucune automatique : l'explication renvoie à « Vérifier la validité » et à « Réparer les géométries ». |
| QUAL-02 | Couche qui s'ouvre mais ne contient aucune entité | information | |

## Extensions (EXT)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| EXT-01 | Fonction d'expression inconnue (champs virtuels, valeurs par défaut, étiquettes, styles) ou module Python absent d'une action | à corriger | |
| EXT-02 | Plugin utilisé par le projet et absent de la liste QGIS 4 ; ne s'affiche qu'une fois la liste téléchargée depuis l'onglet QGIS 4 | avertissement | |
| EXT-03 | Modèle de traitement du projet qui appelle un algorithme indisponible sur le poste | à corriger | |

## Projet (PRJ)

| Code | Ce qui est vérifié | Niveau | Réparation |
|---|---|---|---|
| PRJ-01 | Projet jamais enregistré, ou modifications non enregistrées | information | |
| PRJ-02 | Variable de projet qui pointe vers un chemin de ce poste | avertissement | Aucune : utiliser des chemins relatifs à `@project_folder`. |

## Ajouter un contrôle

Écrire une fonction `(ctx) -> Finding…` décorée par `@check("CODE", "thème", "description")` dans un module de `project_doctor/checks/`, passer chaque texte affiché par `tr()`, ajouter sa traduction dans `project_doctor/i18n/fr.py`, puis un test. `tests/test_i18n.py` échoue si une traduction manque.
