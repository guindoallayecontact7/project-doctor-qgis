# Project Doctor 1.0.2 checks

Levels: **must fix** (the project will not open correctly elsewhere), **warning** (risk), **information**.

## Sources (SRC)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| SRC-01 | Layer whose source is missing or unreadable | must fix | Relink to the file with the same name found in the project folder, its parent or the old folder. Several matches: pick one in a list. None: file chooser. Several layers of one folder found together elsewhere: « Relink all » in one click. A file that does not open leaves the old source in place. |
| SRC-02 | Project saved with absolute paths | warning | Switch to relative paths and save. |
| SRC-03 | Data on another drive or a network share | warning | None: copy the data next to the project (or use the Share tab). |
| SRC-04 | Temporary layer, lost when QGIS closes (warning only when it is empty) | must fix | Save to GeoPackage next to the project (cannot be undone). |
| SRC-05 | Layers from online services, empty without a connection | information | |
| SRC-06 | Database password stored in the project | warning | None in the project; the Share tab removes passwords from the package. |
| SRC-07 | Layers that open on this computer but are stored outside the project folder (Downloads, Documents, personal OneDrive…): they will be missing when the folder is shared or synchronised. One finding listing the folders | warning | None in place: the Share tab puts them in the package, or move the data into the project folder. |

## Cartography (CAR)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| CAR-01 | Font not installed (labels, rule-based labels, font markers, layout labels, scale bars and legends) | must fix | Replace with an installed font everywhere it is used. |
| CAR-02 | SVG or image not found (styles, layouts) | must fix | Relink to the file with the same name, or choose one. |
| CAR-03 | SVG or image taken from outside the project folder (QGIS library excluded) | warning | Copy into `symbols/` next to the project. |
| CAR-04 | Layout referring to a layer that is no longer in the project: map, attribute table, atlas, legend | warning | |

## CRS (SCR)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| SCR-01 | Layer without a coordinate reference system | must fix | |
| SCR-02 | Layers in another CRS than the project, reprojected on the fly | information | |
| SCR-03 | Measurements in degrees: geographic project CRS without an ellipsoid, or `area()`, `length()`, `perimeter()` expressions on a layer in a geographic CRS | warning | |

## Performance (PERF)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| PERF-01 | Raster over 25 million pixels without pyramids | warning | Build pyramids (external `.ovr` file, cannot be undone). |
| PERF-02 | File-based vector layer with at least 10,000 features and no spatial index | warning | Create a spatial index (undo for shapefiles). |
| PERF-03 | Shapefile close to the 2 GB limit (`.shp` or `.dbf` file of 1.8 GB or more): one warning per layer. Field names of 10 characters that may have been cut: one information finding for the whole project; the standard KML names `tessellate` and `visibility` are ignored | warning / information | |

## Quality (QUAL)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| QUAL-01 | Invalid geometries, among the first 5,000 features of each layer (adjustable in the Processing algorithm) | warning | No automatic repair: the explanation points to « Check validity » and « Fix geometries ». |
| QUAL-02 | Layer that opens but has no features | information | |

## Extensions (EXT)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| EXT-01 | Unknown expression function (virtual fields, default values, labels, styles) or Python module missing for an action | must fix | |
| EXT-02 | Plugin used by the project and missing from the QGIS 4 list; shown only once the list has been downloaded from the QGIS 4 tab | warning | |
| EXT-03 | Processing model of the project calling an algorithm that is not available on this computer | must fix | |

## Project (PRJ)

| Code | What is checked | Level | Repair |
|---|---|---|---|
| PRJ-01 | Project never saved, or unsaved changes | information | |
| PRJ-02 | Project variable pointing to a path on this computer | warning | None: use paths relative to `@project_folder`. |

## Adding a check

Write a function `(ctx) -> Finding…` decorated with `@check("CODE", "theme", "description")` in a module of `project_doctor/checks/`, wrap every displayed text in `tr()`, add its French translation to `project_doctor/i18n/fr.py`, then a test. `tests/test_i18n.py` fails when a translation is missing.
