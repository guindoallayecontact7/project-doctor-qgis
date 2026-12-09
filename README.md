# Project Doctor

Extension QGIS qui vérifie qu'un projet s'ouvrira correctement sur un autre poste, répare ce qui peut l'être, l'empaquette pour le partage et prépare le passage à QGIS 4.

Version : **1.0.3**. Testée sous QGIS 3.40, 3.44 (Windows et Linux) et 4.4 (Linux).

![Démonstration : analyse d'un projet cassé, réparations, paquet à partager et onglet QGIS 4](docs/demo.gif)

- Guide d'utilisation : [docs/guide_fr.md](docs/guide_fr.md) (English: [docs/guide_en.md](docs/guide_en.md))
- Liste des contrôles : [docs/controles.md](docs/controles.md) (English: [docs/checks.md](docs/checks.md))

## Ce que fait la 1.0

- **Diagnostic** : 24 contrôles en sept thèmes (sources, cartographie, SCR, performance, qualité, extensions, projet), avec une réparation en un clic quand c'est possible. Copie de sauvegarde avant chaque réparation (20 gardées par projet) et annulation des dernières réparations.
- **Partager** : dossier ou ZIP avec données, SVG et images ; GeoPackage unique en option ; mots de passe retirés ; `README.txt` ; paquet rouvert et diagnostiqué. Le projet ouvert n'est pas modifié.
- **QGIS 4** : plugins du poste et du projet comparés à la liste officielle pour QGIS 4.4 (gardée 7 jours, utilisable hors ligne) ; analyse statique des scripts pour Qt6.
- **Traitements** : algorithmes `projectdoctor:diagnose` et `projectdoctor:package`, utilisables dans un modèle ou avec `qgis_process`.
- **Langues** : anglais et français, selon la langue de QGIS.

## Structure

```
project_doctor/
  core/       model.py (résultats), registry.py (@check), context.py et details.py (instantané du projet),
              runner.py, backup.py
  checks/     sources.py, cartography.py, crs.py, performance.py, quality.py, extensions.py, project.py
  fixes/      relink.py, fonts.py, assets.py, performance.py (pyramides, index spatial),
              actions.py (réparations avec sauvegarde et annulation)
  migration/  feed.py (liste QGIS 4 et cache), plugins.py, scripts.py (analyse Qt6)
  package/    packager.py (dossier, ZIP, GeoPackage unique, README, contrôle du paquet)
  processing/ provider.py, algorithms.py
  i18n/       __init__.py (tr, N_), fr.py (catalogue français)
  report/     html.py (rapport HTML et JSON)
  ui/         dock.py, share.py, qgis4.py
tests/        test_core.py, test_projects.py, test_v02.py, test_v03.py, test_v04.py, test_v10.py,
              test_i18n.py, gui_smoke.py
scripts/      check_release.bat, build_zip.py, check_qt6_enums.py, make_icon.py
docs/         guide_fr.md, guide_en.md, controles.md, checks.md
```

## Traduction

Les textes de l'interface sont écrits en anglais et passent par `tr()` (ou `N_()` pour les constantes traduites à l'affichage). La traduction française est un dictionnaire Python dans `i18n/fr.py`, sans fichier `.ts` ni `.qm`. Les espaces insécables avant « : ; ? ! » et dans les guillemets sont ajoutées automatiquement. `PROJECT_DOCTOR_LANG=fr` ou `en` force une langue. `tests/test_i18n.py` vérifie que chaque texte a sa traduction, avec les mêmes champs `{…}`.

## Développer

```
run_tests.bat                      tests avec le Python de QGIS 3.44 (sans écran)
scripts\check_release.bat          Flake8, Bandit, detect-secrets, énumérations Qt6
python scripts\build_zip.py        zip dans dist/
python-qgis-ltr.bat scripts\demo_gif.py   GIF de démonstration docs/demo.gif
```

L'intégration continue (`.github/workflows/tests.yml`) lance les tests sur les images Docker QGIS 3.40, 3.44 et 4.4.

## Pas encore fait

Analyse en tâche de fond (QgsTask), test de joignabilité des services en ligne (SRC-05), page de réglages, aide en ligne, découpe du paquet à une emprise, inclusion des fichiers de police, essai sur QGIS 4.

---

## English

Project Doctor is a QGIS plugin that checks whether a project will open correctly on another computer, repairs what it can, packages the project for sharing and prepares the move to QGIS 4. Version 1.0.3 has 24 checks, one-click repairs with backup and undo, a Share tab (folder or ZIP), a QGIS 4 tab (plugin availability and Qt6 script scan), two Processing algorithms and an English and French interface. See [docs/guide_en.md](docs/guide_en.md) and [docs/checks.md](docs/checks.md).

Licence GPL v2 ou ultérieure / GPL v2 or later.
