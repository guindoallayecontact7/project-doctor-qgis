# Project Doctor user guide

Project Doctor checks that a QGIS project will open correctly on another computer, repairs what it can, builds a package to share and prepares the move to QGIS 4. Everything runs locally: no account, no online service. Only the list of plugins for QGIS 4 is downloaded, and only when you ask for it.

The interface follows the QGIS language: French when QGIS is in French, English otherwise.

## Opening the panel

**Plugins > Project Doctor** menu, or the toolbar button. The panel has three tabs: **Diagnosis**, **Share** and **QGIS 4**.

## Diagnosis

1. Save the project. Several repairs and the backups need a project file.
2. Click **Analyse project**. Results have three levels:
   - **must fix**: the project will not open correctly elsewhere (missing layer, missing font, temporary layer);
   - **warning**: the project opens, with a risk (absolute paths, data on another drive, stored password);
   - **information**: worth knowing, not urgent.
3. Each result has an explanation and, when possible, a repair button. Some repairs ask for a choice: one file among several, a replacement font, a file to pick.
4. **Repair all safe items** applies at once the repairs that need no choice (relink a found file, relative paths, save temporary layers, spatial index).
5. **Report…** saves the result as HTML or JSON.

### Backups and undo

Before each repair, the saved project file is copied into `.project_doctor_backups/` next to the project. The last 20 copies are kept.

**Undo last repair** goes back through the repairs of the session, with three exceptions:

- saving a temporary layer cannot be undone;
- pyramids (`.ovr` file) stay: delete the file yourself after closing the project if you do not want them;
- a spatial index can be undone for shapefiles only (the `.qix` file is deleted).

Repairs change the open project. Save it to keep them.

## Share

The **Share** tab (**Folder** or **ZIP archive**, then **Create package…**) builds a folder or a ZIP file that opens on another computer. The open project is not changed: Project Doctor reads the saved file into a second project and changes the sources in that copy.

Package layout:

- data inside the project folder keep their relative path;
- other data go to `data/`, with their sidecar files (`.shx`, `.dbf`, `.prj`, `.aux.xml`…);
- SVG and images taken from outside the project folder go to `symbols/`;
- temporary layers are saved in `data/<name>_layers.gpkg`.

Options:

- **Convert vector layers into a single GeoPackage** (rasters are copied as they are);
- **Include SVG and images used by styles and layouts** (on by default);
- **Remove database passwords** (on by default).

A `README.txt` lists the layers, their original source, the ones to reconnect (databases, online services) and the fonts used. The package is then reopened and checked; the summary gives its size, the number of files and the layers that do not open. An existing package is never overwritten: the new one gets a `_2`, `_3`… suffix.

Not done yet: clipping to an extent, including font files.

## QGIS 4

**Check plugins** compares the installed plugins and those used by the project with the official plugins.qgis.org list for QGIS 4.4 (or the running QGIS 4 version). The list is kept 7 days in the profile folder and works offline; tick **Download the list again** to refresh it. A plugin counts as « used by the project » when it stores settings in the project or in layer properties.

**Scan profile scripts** reads, without running them, Processing scripts, expression functions, `startup.py` and the project macros. **Scan a folder…** does the same for any folder. Lines to adapt for Qt6 are listed: unscoped enums, `exec_()`, `QVariant` types, `PyQt5` imports, `QRegExp`, `QDesktopWidget`, `qApp`, `QtWebKit`, Python 2 files.

## Processing toolbox

The **Project Doctor** provider adds two algorithms, usable in models, batch mode or `qgis_process`:

- **Diagnose project** (`projectdoctor:diagnose`): project file (empty for the current project), features read per layer for invalid geometries (0 to skip), HTML and JSON reports. « Fail if problems must be fixed » stops a chain when the project is not ready. Outputs: number of problems to fix, warnings and information.
- **Package project for sharing** (`projectdoctor:package`): same options as the Share tab, plus the destination folder. Outputs: package path, problems left in the package, `README.txt`.

## Checks

The full list, with thresholds and repairs, is in [checks.md](checks.md).
