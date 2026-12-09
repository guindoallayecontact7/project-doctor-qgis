"""Outils de test : QGIS sans interface et projets de test construits à la volée."""
import os
import sys

# Sans écran, Qt ne voit aucune police sous Windows : lui indiquer le dossier des polices.
if os.name == "nt":
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))

# Les tests vérifient les textes anglais, quelle que soit la langue du poste.
os.environ.setdefault("PROJECT_DOCTOR_LANG", "en")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsFeature, QgsGeometry,  # noqa: E402
                       QgsPointXY, QgsProject, QgsVectorFileWriter, QgsVectorLayer)

_APP = None


def start_qgis():
    global _APP
    if QgsApplication.instance() is None:
        _APP = QgsApplication([], False)
        _APP.initQgis()
        # arrêt propre avant la destruction de l'interpréteur : sans lui, QGIS 4 (Qt6)
        # plante à la sortie (code 139) une fois tous les tests réussis
        import atexit
        atexit.register(_stop_qgis)
    from project_doctor.checks import load_all
    load_all()


def _stop_qgis():
    QgsProject.instance().clear()
    if _APP is not None:
        _APP.exitQgis()


def memory_points(name="points", crs="EPSG:4326", n=3):
    uri = f"Point?crs={crs}&field=id:integer" if crs else "Point?field=id:integer"
    lyr = QgsVectorLayer(uri, name, "memory")
    feats = []
    for i in range(n):
        f = QgsFeature(lyr.fields())
        f.setAttributes([i])
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(-8 + i, 12 + i)))
        feats.append(f)
    lyr.dataProvider().addFeatures(feats)
    return lyr


def write_gpkg(path, name="points"):
    lyr = memory_points(name)
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = name
    err = QgsVectorFileWriter.writeAsVectorFormatV3(lyr, path, QgsProject.instance().transformContext(), opts)
    assert err[0] == QgsVectorFileWriter.WriterError.NoError, err
    return path


def fresh_project():
    p = QgsProject.instance()
    p.clear()
    p.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    return p


def some_installed_font():
    from project_doctor.fixes.fonts import suggested_font
    fam = suggested_font()
    assert fam, "aucune police installée visible par Qt"
    return fam


def write_svg(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><circle cx="5" cy="5" r="4"/></svg>')
    return path
