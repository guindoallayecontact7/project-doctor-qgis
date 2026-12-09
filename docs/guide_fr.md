# Project Doctor : guide d'utilisation

Project Doctor vérifie qu'un projet QGIS s'ouvrira correctement sur un autre poste, répare ce qui peut l'être, crée un paquet à partager et prépare le passage à QGIS 4. Tout se fait sur le poste : pas de compte, pas de service en ligne. Seule la liste des plugins pour QGIS 4 se télécharge, et seulement quand vous la demandez.

La langue suit celle de QGIS : français si QGIS est en français, anglais sinon.

## Ouvrir le panneau

Menu **Extensions > Project Doctor**, ou le bouton de la barre d'outils. Le panneau a trois onglets : **Diagnostic**, **Partager** et **QGIS 4**.

## Diagnostic

1. Enregistrez le projet. Plusieurs réparations et les copies de sauvegarde ont besoin d'un fichier projet.
2. Cliquez sur **Analyser le projet**. Les résultats sont classés en trois niveaux :
   - **à corriger** : le projet s'ouvrira mal ailleurs (couche introuvable, police absente, couche temporaire) ;
   - **avertissement** : le projet s'ouvre, mais avec un risque (chemins absolus, données sur un autre lecteur, mot de passe stocké) ;
   - **information** : à savoir, sans urgence.
3. Chaque résultat a une explication et, quand c'est possible, un bouton de réparation. Certaines réparations demandent un choix : un fichier parmi plusieurs, une police de remplacement, un fichier à désigner.
4. **Tout réparer sans risque** applique d'un coup les réparations sans choix à faire (relier un fichier trouvé, chemins relatifs, enregistrement des couches temporaires, index spatial).
5. **Rapport…** enregistre le résultat en HTML ou en JSON.

### Sauvegardes et annulation

Avant chaque réparation, le fichier projet enregistré est copié dans `.project_doctor_backups/` à côté du projet. Les 20 dernières copies sont gardées.

**Annuler la dernière réparation** revient en arrière sur les réparations de la session. Trois exceptions :

- l'enregistrement d'une couche temporaire ne s'annule pas ;
- les pyramides créées (fichier `.ovr`) restent : supprimez le fichier à la main après avoir fermé le projet si vous n'en voulez pas ;
- un index spatial ne s'annule que pour un shapefile (fichier `.qix` supprimé).

Les réparations changent le projet ouvert. Enregistrez-le pour les garder.

## Partager

L'onglet **Partager** (**Dossier** ou **Archive ZIP**, puis **Créer le paquet…**) crée un dossier ou un ZIP qui s'ouvre sur un autre poste. Le projet ouvert n'est pas modifié : Project Doctor relit le fichier enregistré dans un second projet et change les sources dans cette copie.

Rangement dans le paquet :

- les données du dossier du projet gardent leur chemin relatif ;
- les autres données vont dans `data/`, avec leurs fichiers compagnons (`.shx`, `.dbf`, `.prj`, `.aux.xml`…) ;
- les SVG et images pris hors du dossier du projet vont dans `symbols/` ;
- les couches temporaires sont enregistrées dans `data/<nom>_layers.gpkg`.

Options :

- **Convertir les couches vecteur dans un seul GeoPackage** (les rasters sont copiés tels quels) ;
- **Inclure les SVG et images des styles et mises en page** (coché par défaut) ;
- **Retirer les mots de passe des bases de données** (coché par défaut).

Un `README.txt` liste les couches, leur source d'origine, celles à reconnecter (bases de données, services en ligne) et les polices utilisées. Le paquet est ensuite rouvert et diagnostiqué ; le résumé donne sa taille, le nombre de fichiers et les couches qui ne s'ouvrent pas. Un paquet existant n'est jamais écrasé : le nouveau prend un suffixe `_2`, `_3`…

Pas encore fait : découpe à une emprise, inclusion des fichiers de police.

## QGIS 4

**Vérifier les extensions** compare les plugins installés et ceux que le projet utilise à la liste officielle de plugins.qgis.org pour QGIS 4.4 (ou la version 4 en cours). La liste est gardée 7 jours dans le dossier du profil et sert hors ligne ; cochez **Télécharger de nouveau la liste** pour la rafraîchir. Un plugin compte comme « utilisé par le projet » quand il range des réglages dans le projet ou dans les propriétés d'une couche.

**Analyser les scripts du profil** lit, sans les exécuter, les scripts Processing, les fonctions d'expression, `startup.py` et les macros du projet. **Analyser un dossier…** fait de même pour n'importe quel dossier. Les lignes à adapter pour Qt6 sont listées : énumérations non qualifiées, `exec_()`, types `QVariant`, imports `PyQt5`, `QRegExp`, `QDesktopWidget`, `qApp`, `QtWebKit`, fichiers Python 2.

## Boîte à outils de traitements

Le fournisseur **Project Doctor** ajoute deux algorithmes, utilisables dans un modèle, en traitement par lot ou avec `qgis_process` :

- **Diagnostiquer le projet** (`projectdoctor:diagnose`) : fichier projet (vide pour le projet en cours), nombre d'entités lues par couche pour les géométries invalides (0 pour passer), rapports HTML et JSON. L'option « Échouer s'il reste des problèmes à corriger » arrête une chaîne quand le projet n'est pas prêt. Sorties : nombre de problèmes à corriger, d'avertissements et d'informations.
- **Empaqueter le projet pour le partage** (`projectdoctor:package`) : mêmes options que l'onglet Partager, plus le dossier de destination. Sorties : chemin du paquet, problèmes restants dans le paquet, `README.txt`.

## Les contrôles

La liste complète, avec les seuils et les réparations, est dans [controles.md](controles.md).
