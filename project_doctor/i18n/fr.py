"""Traduction française. Clé : texte anglais du code ; valeur : texte français (mêmes champs {nom}).

Les espaces avant « : ; ? ! » et à l'intérieur des guillemets sont insécables (ajoutées par _nbsp).
"""

import re

_FR = {
    # ---------------------------------------------------------------- niveaux et thèmes
    "Information": "Information",
    "Warning": "Avertissement",
    "Must fix": "À corriger",
    "Data sources": "Sources de données",
    "Cartography": "Cartographie",
    "Coordinate reference systems": "Systèmes de coordonnées",
    "Performance": "Performance",
    "Data quality": "Qualité des données",
    "Plugins and processing": "Extensions et traitements",
    "Project": "Projet",

    # ---------------------------------------------------------------- panneau
    "A backup copy of the project file is made before each repair.":
        "Une copie de sauvegarde du fichier projet est faite avant chaque réparation.",
    "Analyse project": "Analyser le projet",
    "Apply {n} repair(s)?": "Appliquer {n} réparation(s) ?",
    "Diagnosis": "Diagnostic",
    "No problem found.": "Aucun problème trouvé.",
    "QGIS 4": "QGIS 4",
    "Repair all safe items": "Tout réparer sans risque",
    "Repair failed: {e}": "La réparation a échoué : {e}",
    "Report…": "Rapport…",
    "Save report": "Enregistrer le rapport",
    "Share": "Partager",
    "Undo failed: {e}": "L'annulation a échoué : {e}",
    "Undo last repair": "Annuler la dernière réparation",
    "Undo this repair?": "Annuler cette réparation ?",
    "checks passed": "contrôles réussis",
    "must fix": "à corriger",
    "warnings": "avertissements",
    "{n} check(s) could not run; see the Project Doctor log.":
        "{n} contrôle(s) n'ont pas pu s'exécuter ; voir le journal Project Doctor.",
    "All files (*)": "Tous les fichiers (*)",
    "Check the project for missing data, fonts, symbols and paths":
        "Vérifier les données, polices, symboles et chemins manquants du projet",

    # ---------------------------------------------------------------- SRC
    "Anyone who receives the project file can read it. Use a QGIS authentication configuration instead "
    "(Layer properties > Source).":
        "Toute personne qui reçoit le fichier projet peut le lire. Utilisez plutôt une configuration "
        "d'authentification QGIS (Propriétés de la couche > Source).",
    "Its {n} feature(s) are not saved anywhere and will be lost when QGIS closes.":
        "Ses {n} entité(s) ne sont enregistrées nulle part et seront perdues à la fermeture de QGIS.",
    "Missing file: {path}. A file with the same name was found: {found}.":
        "Fichier manquant : {path}. Un fichier du même nom a été trouvé : {found}.",
    "Missing file: {path}. No file with the same name near the project.":
        "Fichier manquant : {path}. Aucun fichier du même nom près du projet.",
    "Missing file: {path}. {n} files with the same name were found; choose one.":
        "Fichier manquant : {path}. {n} fichiers du même nom ont été trouvés ; choisissez-en un.",
    "Missing folder: {old}. Files with the same names were found in {new}: {layers}.":
        "Dossier manquant : {old}. Des fichiers de mêmes noms ont été trouvés dans {new} : {layers}.",
    "New file for « {name} »": "Nouveau fichier pour « {name} »",
    "Provider {provider}.": "Fournisseur {provider}.",
    "Provider {provider}. The file {path} exists but QGIS cannot read it.":
        "Fournisseur {provider}. Le fichier {path} existe mais QGIS ne peut pas le lire.",
    "Relink all": "Tout relier",
    "Same type (*{ext});;All files (*)": "Même type (*{ext});;Tous les fichiers (*)",
    "Save to GeoPackage": "Enregistrer en GeoPackage",
    "The project stores absolute paths": "Le projet enregistre des chemins absolus",
    "The {provider} source does not answer or rejects the connection.":
        "La source {provider} ne répond pas ou refuse la connexion.",
    "Use relative paths": "Passer en chemins relatifs",
    "Which file should « {name} » use?": "Quel fichier « {name} » doit-elle utiliser ?",
    "{names}. They will be empty without an Internet connection.": "{names}. Elles seront vides sans connexion Internet.",
    "{n} layer(s) come from online services": "{n} couche(s) viennent de services en ligne",
    "{n} layer(s) point to full paths such as {path}. The project will not find them if the folder is moved or "
    "copied to another computer.":
        "{n} couche(s) pointent vers des chemins complets comme {path}. Le projet ne les trouvera plus si le dossier "
        "est déplacé ou copié sur un autre poste.",
    "{n} layers from the same folder cannot be opened": "{n} couches du même dossier ne s'ouvrent pas",
    "{path}. A relative path is impossible between two drives; copy the data next to the project before sharing it.":
        "{path}. Un chemin relatif est impossible entre deux lecteurs ; copiez les données à côté du projet avant "
        "de le partager.",
    "{path}. Computers without access to this share will not open it.":
        "{path}. Les postes sans accès à ce partage ne pourront pas l'ouvrir.",
    "« {name} » cannot be opened": "« {name} » ne s'ouvre pas",
    "« {name} » is a temporary layer": "« {name} » est une couche temporaire",
    "« {name} » is on a network share": "« {name} » est sur un partage réseau",
    "« {name} » is on another drive": "« {name} » est sur un autre lecteur",
    "« {name} » stores a database password in the project":
        "« {name} » enregistre un mot de passe de base de données dans le projet",
    "Relink": "Relier",
    "Choose…": "Choisir…",
    "Choose file…": "Choisir un fichier…",

    # ---------------------------------------------------------------- CAR
    "A file with the same name was found: {found}.": "Un fichier du même nom a été trouvé : {found}.",
    "Copy into project": "Copier dans le projet",
    "Font « {font} » is not installed": "La police « {font} » n'est pas installée",
    "Layout « {layout} » uses layers that are missing": "La mise en page « {layout} » utilise des couches absentes",
    "Replace « {font} » with": "Remplacer « {font} » par",
    "Replacement for {file}": "Remplacement de {file}",
    "Replace…": "Remplacer…",
    "Symbol image « {file} » is outside the project folder": "L'image de symbole « {file} » est hors du dossier du projet",
    "Symbol image « {file} » not found": "Image de symbole « {file} » introuvable",
    "Used by {n} element(s): {places}. QGIS draws these texts with another font. Install the font, or replace it "
    "everywhere in the project.":
        "Utilisée par {n} élément(s) : {places}. QGIS dessine ces textes avec une autre police. Installez la "
        "police, ou remplacez-la partout dans le projet.",
    "Which file should replace {file}?": "Quel fichier doit remplacer {file} ?",
    "{n} files with the same name were found; choose one.": "{n} fichiers du même nom ont été trouvés ; choisissez-en un.",
    "{path}, used by {places}.": "{path}, utilisée par {places}.",
    "{path}, used by {places}. It will be missing on another computer.":
        "{path}, utilisée par {places}. Elle manquera sur un autre poste.",
    "{problems}. The map, legend, table or atlas will be empty or incomplete when exported.":
        "{problems}. La carte, la légende, la table ou l'atlas seront vides ou incomplets à l'export.",
    "layer « {name} » (font marker)": "couche « {name} » (symbole de police)",
    "layer « {name} » (labels)": "couche « {name} » (étiquettes)",
    "layer « {name} » (style)": "couche « {name} » (style)",
    "layout « {name} »": "mise en page « {name} »",
    "layout « {name} » ({what})": "mise en page « {name} » ({what})",
    "legend": "légende",
    "scale bar": "barre d'échelle",
    "an attribute table has no layer": "une table attributaire n'a plus de couche",
    "the atlas has no coverage layer": "l'atlas n'a plus de couche de couverture",
    "layer « {layer} » is no longer in the project": "la couche « {layer} » n'est plus dans le projet",

    # ---------------------------------------------------------------- SCR
    "Measurements are made in degrees": "Les mesures sont faites en degrés",
    "QGIS cannot place it correctly with the other layers or measure it. Set it in Layer properties > Source.":
        "QGIS ne peut ni la placer correctement avec les autres couches ni la mesurer. Définissez-le dans "
        "Propriétés de la couche > Source.",
    "QGIS reprojects them on the fly, which is correct but slower for large layers and can shift data slightly "
    "when a datum transformation is involved: {layers}.":
        "QGIS les reprojette à la volée : le résultat est juste, mais plus lent pour les grosses couches, et un "
        "léger décalage est possible quand un changement de datum intervient : {layers}.",
    "The layer is in a geographic CRS ({crs}) and these expressions use area(), length() or perimeter(), which "
    "work in layer units: {exprs}. Use $area, $length or a projected CRS.":
        "La couche est dans un SCR géographique ({crs}) et ces expressions utilisent area(), length() ou "
        "perimeter(), qui travaillent dans l'unité de la couche : {exprs}. Utilisez $area, $length ou un SCR "
        "projeté.",
    "The project uses a geographic CRS ({crs}) without an ellipsoid: the measure tool, $area and $length give "
    "degrees. Choose an ellipsoid in Project properties > General.":
        "Le projet utilise un SCR géographique ({crs}) sans ellipsoïde : l'outil de mesure, $area et $length "
        "donnent des degrés. Choisissez un ellipsoïde dans Propriétés du projet > Général.",
    "{n} layer(s) use another CRS than the project ({crs})": "{n} couche(s) utilisent un autre SCR que le projet ({crs})",
    "« {name} » computes areas or lengths in degrees": "« {name} » calcule des surfaces ou longueurs en degrés",
    "« {name} » has no coordinate reference system": "« {name} » n'a pas de système de coordonnées",

    # ---------------------------------------------------------------- PERF
    "Build pyramids": "Créer les pyramides",
    "Create spatial index": "Créer l'index spatial",
    "This raster has {mp} million pixels. Without pyramids (overviews), QGIS reads the full resolution at every "
    "zoom level and the map is slow to draw.":
        "Ce raster compte {mp} millions de pixels. Sans pyramides, QGIS lit la pleine résolution à chaque "
        "niveau de zoom et la carte est lente à dessiner.",
    "{n} features are read in full each time the map moves. A spatial index makes drawing and selections faster.":
        "{n} entités sont lues en entier à chaque déplacement de la carte. Un index spatial accélère l'affichage "
        "et les sélections.",
    "« {name} » has no pyramids": "« {name} » n'a pas de pyramides",
    "« {name} » has no spatial index": "« {name} » n'a pas d'index spatial",
    "Pyramids built for « {name} » in {file}. To remove them, delete this file after closing the project.":
        "Pyramides créées pour « {name} » dans {file}. Pour les retirer, supprimez ce fichier après avoir fermé le projet.",
    "Pyramids built for « {name} ».": "Pyramides créées pour « {name} ».",
    "QGIS could not build the pyramids: {error}": "QGIS n'a pas pu créer les pyramides : {error}",
    "QGIS could not create the spatial index of « {name} ».": "QGIS n'a pas pu créer l'index spatial de « {name} ».",
    "Spatial index created for « {name} » ({file}).": "Index spatial créé pour « {name} » ({file}).",
    "Spatial index created for « {name} ». This repair cannot be undone.":
        "Index spatial créé pour « {name} ». Cette réparation ne peut pas être annulée.",
    "{file} deleted: « {name} » is back as it was.": "{file} supprimé : « {name} » est revenue à son état d'avant.",
    "{file} no longer exists.": "{file} n'existe plus.",

    # ---------------------------------------------------------------- QUAL
    "The layer opens but contains no features. Check the source or the filter.":
        "La couche s'ouvre mais ne contient aucune entité. Vérifiez la source ou le filtre.",
    "{bad} of the first {n} features checked": "{bad} sur les {n} premières entités vérifiées",
    "{bad} of {n} features": "{bad} sur {n} entités",
    "{part}. Some analyses (intersection, dissolve, area) may fail or give wrong results. Use Vector > Geometry "
    "Tools > Check Validity to locate them and the « Fix geometries » algorithm to repair a copy.":
        "{part}. Certaines analyses (intersection, regroupement, surface) peuvent échouer ou donner des résultats "
        "faux. Utilisez Vecteur > Outils de géométrie > Vérifier la validité pour les repérer, et l'algorithme "
        "« Réparer les géométries » pour corriger une copie.",
    "« {name} » has invalid geometries": "« {name} » a des géométries invalides",
    "« {name} » is empty": "« {name} » est vide",

    # ---------------------------------------------------------------- EXT
    "Model « {model} » cannot run": "Le modèle « {model} » ne peut pas s'exécuter",
    "Python module {m}": "module Python {m}",
    "These algorithms are not available on this computer: {algs}. Install or enable the plugin or provider that "
    "supplies them.":
        "Ces algorithmes ne sont pas disponibles sur ce poste : {algs}. Installez ou activez l'extension ou le "
        "fournisseur qui les apporte.",
    "{items}. They usually come from a plugin that is not installed or not enabled on this computer; the "
    "expressions or actions that use them will fail.":
        "{items}. Elles viennent en général d'une extension absente ou désactivée sur ce poste ; les expressions "
        "ou actions qui les utilisent échoueront.",
    "{names}. See the QGIS 4 tab for details and alternatives (list saved by the last « Check plugins »).":
        "{names}. Voir l'onglet QGIS 4 pour le détail et les alternatives (liste enregistrée lors du dernier "
        "« Vérifier les extensions »).",
    "{n} plugin(s) used by this project are not published for QGIS {v}":
        "{n} extension(s) utilisée(s) par ce projet ne sont pas publiées pour QGIS {v}",
    "« {name} » uses functions that are not available": "« {name} » utilise des fonctions indisponibles",
    "default value of {field}": "valeur par défaut de {field}",
    "labels": "étiquettes",
    "style": "style",
    "style rule": "règle de style",
    "virtual field {field}": "champ virtuel {field}",
    "{module} (action « {action} »)": "{module} (action « {action} »)",

    # ---------------------------------------------------------------- PRJ
    "Backups made before a repair copy the last saved version.":
        "Les sauvegardes faites avant une réparation copient la dernière version enregistrée.",
    "Expressions, styles or layouts that use them will look for files that may not exist elsewhere: {vars}. Use "
    "paths relative to @project_folder.":
        "Les expressions, styles ou mises en page qui les utilisent chercheront des fichiers qui peuvent manquer "
        "ailleurs : {vars}. Utilisez des chemins relatifs à @project_folder.",
    "Paths, backups and some repairs need a saved project file.":
        "Les chemins, les sauvegardes et certaines réparations demandent un fichier projet enregistré.",
    "The project has never been saved": "Le projet n'a jamais été enregistré",
    "The project has unsaved changes": "Le projet a des modifications non enregistrées",
    "{n} project variable(s) point to paths on this computer": "{n} variable(s) de projet pointent vers des chemins de ce poste",

    # ---------------------------------------------------------------- réparations
    "Absolute paths restored and project saved.": "Chemins absolus rétablis et projet enregistré.",
    "Backup: {file}": "Sauvegarde : {file}",
    "File not found: {file}": "Fichier introuvable : {file}",
    "No missing layer could be opened from {folder}.": "Aucune couche manquante n'a pu être ouverte depuis {folder}.",
    "QGIS could not open {path} as « {name} » (different format or layer name?).":
        "QGIS n'a pas pu ouvrir {path} comme « {name} » (format ou nom de couche différent ?).",
    "Save the project first: the GeoPackage is created next to it.":
        "Enregistrez d'abord le projet : le GeoPackage est créé à côté.",
    "Save the project once before changing how paths are stored.":
        "Enregistrez une fois le projet avant de changer la façon dont les chemins sont stockés.",
    "The GeoPackage was written but QGIS could not reopen it.": "Le GeoPackage a été écrit mais QGIS n'a pas pu le rouvrir.",
    "The layer is no longer in the project.": "La couche n'est plus dans le projet.",
    "The project could not be saved: {error}": "Le projet n'a pas pu être enregistré : {error}",
    "The project now stores relative paths and has been saved.":
        "Le projet enregistre maintenant des chemins relatifs et a été enregistré.",
    "Writing the GeoPackage failed: {error}": "L'écriture du GeoPackage a échoué : {error}",
    "{n} layer(s) point again to {folder}.": "{n} couche(s) pointent de nouveau vers {folder}.",
    "{n} layer(s) relinked to {folder}. Save the project to keep it.":
        "{n} couche(s) reliées à {folder}. Enregistrez le projet pour le garder.",
    "« {name} » now reads {path}. Save the project to keep it.":
        "« {name} » lit maintenant {path}. Enregistrez le projet pour le garder.",
    "« {name} » points again to {path}.": "« {name} » pointe de nouveau vers {path}.",
    "« {name} » saved in {file}. Save the project to keep the link. This repair cannot be undone, the data stays "
    "in the GeoPackage.":
        "« {name} » enregistrée dans {file}. Enregistrez le projet pour garder le lien. Cette réparation ne peut "
        "pas être annulée ; les données restent dans le GeoPackage.",
    "Copied to {file} ({n} reference(s)). Save the project to keep it.":
        "Copiée dans {file} ({n} référence(s)). Enregistrez le projet pour le garder.",
    "No style or layout uses this image any more.": "Plus aucun style ni mise en page n'utilise cette image.",
    "Original path restored ({n} reference(s)); the copy {file} was kept.":
        "Chemin d'origine rétabli ({n} référence(s)) ; la copie {file} a été gardée.",
    "Previous path restored ({n} reference(s)).": "Chemin précédent rétabli ({n} référence(s)).",
    "Save the project first: images are copied next to it.": "Enregistrez d'abord le projet : les images sont copiées à côté.",
    "{n} reference(s) now use {file}. Save the project to keep it.":
        "{n} référence(s) utilisent maintenant {file}. Enregistrez le projet pour le garder.",
    "Font « {font} » is not installed either.": "La police « {font} » n'est pas installée non plus.",
    "No element uses « {font} » any more.": "Plus aucun élément n'utilise « {font} ».",
    "No replacement font chosen.": "Aucune police de remplacement choisie.",
    "« {font} » restored in {n} element(s).": "« {font} » rétablie dans {n} élément(s).",
    "« {old} » replaced by « {new} » in {n} element(s). Save the project to keep it.":
        "« {old} » remplacée par « {new} » dans {n} élément(s). Enregistrez le projet pour le garder.",

    # ---------------------------------------------------------------- Partager
    "A README.txt in the package lists the layers, their original sources and the fonts used.":
        "Un README.txt dans le paquet liste les couches, leurs sources d'origine et les polices utilisées.",
    "Check of the package: {b} problem(s) to fix, {w} warning(s).":
        "Contrôle du paquet : {b} problème(s) à corriger, {w} avertissement(s).",
    "Copy the project with its data, SVG and images into a folder or a ZIP file that opens on another computer. "
    "The open project is not changed.":
        "Copie le projet avec ses données, SVG et images dans un dossier ou un fichier ZIP qui s'ouvre sur un "
        "autre poste. Le projet ouvert n'est pas modifié.",
    "Create package…": "Créer le paquet…",
    "Create the package anyway?": "Créer le paquet quand même ?",
    "Folder": "Dossier",
    "Folder where the package folder will be created": "Dossier où le dossier du paquet sera créé",
    "Include SVG and images used by styles and layouts": "Inclure les SVG et images des styles et mises en page",
    "Package created: {path}": "Paquet créé : {path}",
    "Rasters are copied as they are. Temporary layers are always saved to a GeoPackage.":
        "Les rasters sont copiés tels quels. Les couches temporaires sont toujours enregistrées dans un GeoPackage.",
    "Save package as": "Enregistrer le paquet sous",
    "Show package": "Afficher le paquet",
    "The package could not be created: {error}": "Le paquet n'a pas pu être créé : {error}",
    "The project has unsaved changes. Save it now?": "Le projet a des modifications non enregistrées. L'enregistrer maintenant ?",
    "Warnings:": "Avertissements :",
    "ZIP archive": "Archive ZIP",
    "{n} problem(s) must be fixed for the project to open correctly elsewhere:":
        "{n} problème(s) sont à corriger pour que le projet s'ouvre correctement ailleurs :",
    "Convert vector layers into a single GeoPackage": "Convertir les couches vecteur dans un seul GeoPackage",
    "Remove database passwords": "Retirer les mots de passe des bases de données",  # pragma: allowlist secret (libellé de case à cocher)
    "    original source: {original}": "    source d'origine : {original}",
    "Checking the package…": "Contrôle du paquet…",
    "Compressing…": "Compression…",
    "Copying SVG and images…": "Copie des SVG et images…",
    "Copying data…": "Copie des données…",
    "Created on {date} with QGIS {qgis} and Project Doctor {version}.":
        "Créé le {date} avec QGIS {qgis} et Project Doctor {version}.",
    "Database passwords were removed from the package: QGIS will ask for them.":
        "Les mots de passe des bases de données ont été retirés du paquet : QGIS les demandera.",
    "Folder not found: {destination}": "Dossier introuvable : {destination}",
    "Fonts used by labels, symbols and layouts (install them if they are missing):":
        "Polices utilisées par les étiquettes, symboles et mises en page (installez-les si elles manquent) :",
    "Image not found, not included: {stored} ({where})": "Image introuvable, non incluse : {stored} ({where})",
    "Layers": "Couches",
    "Layers that need a connection on the receiving computer:": "Couches qui demandent une connexion sur le poste qui reçoit le paquet :",
    "No destination chosen.": "Aucune destination choisie.",
    "Open {file} in QGIS. All paths are relative: keep the folder structure as it is.":
        "Ouvrez {file} dans QGIS. Tous les chemins sont relatifs : gardez l'organisation des dossiers telle quelle.",
    "Package created: {path} ({files} files, {size}). Layers: {layers}.":
        "Paquet créé : {path} ({files} fichiers, {size}). Couches : {layers}.",
    "Project package: {name}": "Paquet du projet : {name}",
    "QGIS could not read {src}: {error}": "QGIS n'a pas pu lire {src} : {error}",
    "Reading the saved project…": "Lecture du projet enregistré…",
    "Save the project first: the package is made from the saved file.":
        "Enregistrez d'abord le projet : le paquet est fait à partir du fichier enregistré.",
    "The packaged project could not be written: {error}": "Le projet du paquet n'a pas pu être écrit : {error}",
    "The packaged project opens without broken layers.": "Le projet du paquet s'ouvre sans couche cassée.",
    "The project has unsaved changes. Save it first.": "Le projet a des modifications non enregistrées. Enregistrez-le d'abord.",
    "Warnings": "Avertissements",
    "Writing the project…": "Écriture du projet…",
    "converted to GeoPackage": "convertie en GeoPackage",
    "copied": "copiée",
    "database, not copied": "base de données, non copiée",
    "error: {error}": "erreur : {error}",
    "not copied": "non copiée",
    "online service, not copied": "service en ligne, non copié",
    "source not found, not included": "source introuvable, non incluse",
    "{n} layer(s) do not open in the package: {layers}.": "{n} couche(s) ne s'ouvrent pas dans le paquet : {layers}.",
    "« {name} » was copied but QGIS could not reopen the copy.":
        "« {name} » a été copiée mais QGIS n'a pas pu rouvrir la copie.",

    # ---------------------------------------------------------------- QGIS 4
    ", including {n} used by this project": ", dont {n} utilisée(s) par ce projet",
    "Change needed": "Modification à faire",
    "Check plugins": "Vérifier les extensions",
    "Checks whether the plugins of this computer and of this project are published for QGIS {target}, and which "
    "scripts need changes for Qt6.":
        "Vérifie si les extensions du poste et du projet sont publiées pour QGIS {target}, et quels scripts "
        "doivent être adaptés à Qt6.",
    "Download the list again": "Télécharger de nouveau la liste",
    "Downloads the official list of plugins from plugins.qgis.org (about 5 MB) and keeps it for 7 days. Nothing "
    "is sent about your computer.":
        "Télécharge la liste officielle des extensions depuis plugins.qgis.org (environ 5 Mo) et la garde 7 jours. "
        "Rien n'est envoyé sur votre poste.",
    "File": "Fichier",
    "Folder with Python scripts or plugins": "Dossier de scripts Python ou d'extensions",
    "Line": "Ligne",
    "Note": "Remarque",
    "Only plugins used by this project or enabled": "Seulement les extensions utilisées par ce projet ou activées",
    "Plugin": "Extension",
    "Processing scripts, expression functions, startup.py and the project macros.":
        "Scripts de traitement, fonctions d'expression, startup.py et macros du projet.",
    "QGIS {target}": "QGIS {target}",
    "Save the project to see which plugins it uses.": "Enregistrez le projet pour voir quelles extensions il utilise.",
    "Scan a folder…": "Analyser un dossier…",
    "Scan profile scripts": "Analyser les scripts du profil",
    "Scanned {what}: nothing to change was found.": "Analysé : {what}. Rien à modifier.",
    "Scanned {what}: {n} line(s) to change in {files} file(s).":
        "Analysé : {what}. {n} ligne(s) à modifier dans {files} fichier(s).",
    "Source: {origin}.": "Source : {origin}.",
    "and the project macros": "et les macros du projet",
    "used": "utilisée",
    "{id} (not enabled)": "{id} (désactivée)",
    "{n} enabled or used plugin(s) not published for QGIS {v}":
        "{n} extension(s) activée(s) ou utilisée(s) non publiée(s) pour QGIS {v}",
    "{n} file(s) in {folder}": "{n} fichier(s) dans {folder}",
    "{n} profile script(s)": "{n} script(s) du profil",
    "(download failed: {error})": "(échec du téléchargement : {error})",
    "list of plugins for QGIS {v} downloaded today from plugins.qgis.org":
        "liste des extensions pour QGIS {v} téléchargée aujourd'hui depuis plugins.qgis.org",
    "list of plugins for QGIS {v} saved on {day}": "liste des extensions pour QGIS {v} enregistrée le {day}",
    "the list of plugins for QGIS {v} could not be downloaded ({error})":
        "la liste des extensions pour QGIS {v} n'a pas pu être téléchargée ({error})",
    "(experimental)": "(expérimentale)",
    "Use the Share tab of Project Doctor or the « Package layers » Processing algorithm.":
        "Utilisez l'onglet Partager de Project Doctor ou l'algorithme de traitement « Empaqueter des couches ».",
    "Use the Share tab of Project Doctor, or Project Packager, QPackageQGZ or Geopacker, which are published for "
    "QGIS 4.":
        "Utilisez l'onglet Partager de Project Doctor, ou Project Packager, QPackageQGZ ou Geopacker, publiés "
        "pour QGIS 4.",
    "Use « Change Data Source… » in the layer context menu (built into QGIS) or the relink repairs of the "
    "Diagnosis tab.":
        "Utilisez « Changer la source de données… » dans le menu contextuel de la couche (fonction de QGIS) ou "
        "les réparations de l'onglet Diagnostic.",
    "installed {version}, update it before migrating": "version installée {version}, à mettre à jour avant la migration",
    "its metadata does not declare Qt6 support": "ses métadonnées ne déclarent pas la prise en charge de Qt6",
    "its metadata limits it to QGIS {v}": "ses métadonnées la limitent à QGIS {v}",
    "marked deprecated": "marquée obsolète",
    "not on plugins.qgis.org, declares Qt6 support": "absente de plugins.qgis.org, déclare Qt6",
    "not published": "non publiée",
    "published": "publiée",
    "ships with QGIS": "fournie avec QGIS",
    "unknown": "inconnu",
    "version {version} for QGIS {v}": "version {version} pour QGIS {v}",
    "QDesktopWidget no longer exists in Qt6: use QScreen (QApplication.primaryScreen()).":
        "QDesktopWidget n'existe plus dans Qt6 : utilisez QScreen (QApplication.primaryScreen()).",
    "QRegExp no longer exists in Qt6: use QRegularExpression.": "QRegExp n'existe plus dans Qt6 : utilisez QRegularExpression.",
    "QRegExpValidator no longer exists in Qt6: use QRegularExpressionValidator.":
        "QRegExpValidator n'existe plus dans Qt6 : utilisez QRegularExpressionValidator.",
    "QVariant.{attr}: field and value types are written QMetaType.Type.{attr} in QGIS 4.":
        "QVariant.{attr} : les types de champ et de valeur s'écrivent QMetaType.Type.{attr} dans QGIS 4.",
    "Qt WebKit is not available in QGIS 4: use QtWebEngine or open the page in a browser.":
        "Qt WebKit n'est pas disponible dans QGIS 4 : utilisez QtWebEngine ou ouvrez la page dans un navigateur.",
    "QtXmlPatterns no longer exists in Qt6.": "QtXmlPatterns n'existe plus dans Qt6.",
    "The file cannot be opened ({e}).": "Le fichier ne peut pas être ouvert ({e}).",
    "The file cannot be read as Python 3 ({msg}).": "Le fichier n'est pas lisible en Python 3 ({msg}).",
    "exec_() no longer exists in PyQt6: use exec().": "exec_() n'existe plus dans PyQt6 : utilisez exec().",
    "from {module} import …: import from {module2} instead, which works with Qt5 and Qt6.":
        "from {module} import … : importez plutôt depuis {module2}, qui fonctionne avec Qt5 et Qt6.",
    "import {name}: import from qgis.PyQt instead, which works with Qt5 and Qt6.":
        "import {name} : importez plutôt depuis qgis.PyQt, qui fonctionne avec Qt5 et Qt6.",
    "print_() no longer exists in PyQt6: use print().": "print_() n'existe plus dans PyQt6 : utilisez print().",
    "qApp no longer exists in PyQt6: use QApplication.instance() or QgsApplication.instance().":
        "qApp n'existe plus dans PyQt6 : utilisez QApplication.instance() ou QgsApplication.instance().",
    "{base}.{attr} does not exist in this version of QGIS (Qt6).": "{base}.{attr} n'existe pas dans cette version de QGIS (Qt6).",
    "{base}.{attr}: write {base}.{ename}.{attr} (Qt6 needs the enumeration name).":
        "{base}.{attr} : écrivez {base}.{ename}.{attr} (Qt6 demande le nom de l'énumération).",

    # ---------------------------------------------------------------- Processing
    "Copies a saved project with its data, SVG and images into a folder (or a ZIP file in that folder), writes a "
    "README and checks that the packaged project opens. The original project is not changed.":
        "Copie un projet enregistré avec ses données, SVG et images dans un dossier (ou un fichier ZIP dans ce "
        "dossier), écrit un README et vérifie que le projet du paquet s'ouvre. Le projet d'origine n'est pas modifié.",
    "Create a ZIP file": "Créer un fichier ZIP",
    "Destination folder": "Dossier de destination",
    "Diagnose project": "Diagnostiquer le projet",
    "Fail if problems must be fixed": "Échouer s'il reste des problèmes à corriger",
    "Features checked per layer for invalid geometries (0: skip)":
        "Entités vérifiées par couche pour les géométries invalides (0 : aucune)",
    "HTML report": "Rapport HTML",
    "Include SVG and images": "Inclure les SVG et images",
    "JSON report": "Rapport JSON",
    "Package": "Paquet",
    "Package project for sharing": "Empaqueter le projet pour le partage",
    "Problems to fix": "Problèmes à corriger",
    "Problems to fix in the package": "Problèmes à corriger dans le paquet",
    "Project file (leave empty for the current project)": "Fichier projet (vide : projet en cours)",
    "Project read: {file}": "Projet lu : {file}",
    "QGIS could not read {file}: {error}": "QGIS n'a pas pu lire {file} : {error}",
    "README file": "Fichier README",
    "Runs all Project Doctor checks on a project file or on the current project and writes an HTML and a JSON "
    "report. Nothing is repaired. With « Fail if problems must be fixed », the algorithm ends in error when a "
    "blocking problem is found, which is useful in scripts.":
        "Lance tous les contrôles de Project Doctor sur un fichier projet ou sur le projet en cours et écrit un "
        "rapport HTML et JSON. Rien n'est réparé. Avec « Échouer s'il reste des problèmes à corriger », "
        "l'algorithme se termine en erreur dès qu'un problème bloquant est trouvé, ce qui sert dans les scripts.",
    "{n} problem(s) must be fixed.": "{n} problème(s) à corriger.",
    "Project Doctor: diagnose and package QGIS projects": "Project Doctor : diagnostic et empaquetage de projets QGIS",
    # 1.0.2 (retours du test sur le projet Rotocu)
    "{n} shapefile(s) have field names that may have been shortened":
        "{n} shapefile(s) ont des noms de champ peut-être tronqués",
    "The format limits field names to 10 characters; these names have exactly 10 and may have been cut when the file was written: {fields}. Layers: {layers}. Check the expressions, labels and joins that use the full names, or save the layers as GeoPackage.":
        "Le format limite les noms de champ à 10 caractères ; ces noms en ont exactement 10 et ont pu être coupés à l'écriture du fichier : {fields}. Couches : {layers}. Vérifiez les expressions, étiquettes et jointures qui utilisent les noms complets, ou enregistrez les couches en GeoPackage.",
    "« {name} » is close to the 2 GB limit of the shapefile format":
        "« {name} » approche la limite de 2 Go du format shapefile",
    "Its .shp or .dbf file weighs {gb:.1f} GB. Beyond 2 GB the file is damaged. A GeoPackage has no such limit.":
        "Son fichier .shp ou .dbf pèse {gb:.1f} Go. Au-delà de 2 Go, le fichier est endommagé. Un GeoPackage n'a pas cette limite.",
    "{n} layer(s) are stored outside the project folder":
        "{n} couche(s) sont rangées hors du dossier du projet",
    "They open on this computer, but they will be missing if the project folder is shared, synchronised or copied elsewhere. Folders: {folders}. Use the Share tab to build a package that includes them, or move the data into the project folder.":
        "Elles s'ouvrent sur ce poste, mais manqueront si le dossier du projet est partagé, synchronisé ou copié ailleurs. Dossiers : {folders}. Utilisez l'onglet Partager pour créer un paquet qui les contient, ou déplacez les données dans le dossier du projet.",
    "« {name} » is an empty temporary layer": "« {name} » est une couche temporaire vide",
    "It contains no features and will disappear from the project when QGIS closes. Remove it if it is no longer needed, or save it to keep its structure.":
        "Elle ne contient aucune entité et disparaîtra du projet à la fermeture de QGIS. Supprimez-la si elle ne sert plus, ou enregistrez-la pour garder sa structure.",
    "{n} copied": "{n} copiée(s)",
    "{n} converted to GeoPackage": "{n} convertie(s) en GeoPackage",
    "{n} online service(s), not copied": "{n} service(s) en ligne, non copié(s)",
    "{n} from a database, not copied": "{n} venant d'une base de données, non copiée(s)",
    "{n} with a missing source, not included": "{n} à la source introuvable, non incluse(s)",
    "{n} not copied": "{n} non copiée(s)",
}


def _nbsp(text: str) -> str:
    """Espaces insécables de la typographie française."""
    text = text.replace("« ", "« ").replace(" »", " »")
    return re.sub(r" ([:;?!])(?=\s|$)", " \\1", text)


FR = {k: _nbsp(v) for k, v in _FR.items()}
