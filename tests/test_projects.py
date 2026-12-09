"""Tests d'intégration : projets de test construits, enregistrés, cassés puis réparés."""
import os
import shutil
import tempfile
import unittest

from helpers import fresh_project, memory_points, start_qgis, write_gpkg

start_qgis()

from qgis.core import (Qgis, QgsCoordinateReferenceSystem, QgsLayoutItemLabel, QgsPrintLayout, QgsMarkerSymbol, QgsPalLayerSettings,  # noqa: E402
                       QgsProject, QgsSingleSymbolRenderer, QgsSvgMarkerSymbolLayer, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtGui import QFont  # noqa: E402

from project_doctor.core.context import build_context  # noqa: E402
from project_doctor.core.model import Severity  # noqa: E402
from project_doctor.core.runner import run_checks  # noqa: E402


def codes(rep):
    return sorted({f.code for f in rep.findings})


def analyse():
    return run_checks(build_context(QgsProject.instance()))


class Base(unittest.TestCase):
    def setUp(self):
        # dossier imbriqué : la recherche de candidats remonte au parent, qui doit rester propre au test
        self.root = tempfile.mkdtemp(prefix="pd_test_")
        self.tmp = os.path.join(self.root, "w")
        os.makedirs(self.tmp)
        self.project = fresh_project()

    def tearDown(self):
        QgsProject.instance().clear()
        shutil.rmtree(self.root, ignore_errors=True)

    def save(self, name="test.qgz"):
        path = os.path.join(self.tmp, name)
        self.project.setFileName(path)
        self.assertTrue(self.project.write(), self.project.error())
        return path


class TestHealthyProject(Base):
    def test_no_blocking_on_clean_project(self):
        gpkg = write_gpkg(os.path.join(self.tmp, "data.gpkg"))
        lyr = QgsVectorLayer(f"{gpkg}|layername=points", "points", "ogr")
        self.assertTrue(lyr.isValid())
        self.project.addMapLayer(lyr)
        self.save()
        rep = analyse()
        self.assertEqual(rep.count(Severity.BLOCKING), 0, [f.title for f in rep.findings])
        self.assertEqual(rep.checks_failed, [])


class TestMissingSource(Base):
    def test_missing_file_found_and_relinked(self):
        gpkg = write_gpkg(os.path.join(self.tmp, "routes.gpkg"))
        self.project.addMapLayer(QgsVectorLayer(f"{gpkg}|layername=points", "routes", "ogr"))
        path = self.save()
        self.project.clear()                      # libère le fichier avant de le déplacer
        moved = os.path.join(self.tmp, "archive", "2026")
        os.makedirs(moved)
        shutil.move(gpkg, os.path.join(moved, "routes.gpkg"))
        self.assertTrue(QgsProject.instance().read(path))
        lyr = list(QgsProject.instance().mapLayers().values())[0]
        self.assertFalse(lyr.isValid())
        rep = analyse()
        f = next(x for x in rep.findings if x.code == "SRC-01")
        self.assertEqual(f.severity, Severity.BLOCKING)
        self.assertIsNotNone(f.fix, f.detail)
        res = f.fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertTrue(lyr.isValid())
        self.assertIn("Backup", res.message)
        self.assertNotIn("SRC-01", codes(analyse()))


class TestPaths(Base):
    def test_absolute_paths_fixed(self):
        gpkg = write_gpkg(os.path.join(self.tmp, "data.gpkg"))
        self.project.addMapLayer(QgsVectorLayer(f"{gpkg}|layername=points", "points", "ogr"))
        self.project.setFilePathStorage(Qgis.FilePathType.Absolute)
        self.save()
        f = next(x for x in analyse().findings if x.code == "SRC-02")
        self.assertTrue(f.fix.apply().ok)
        self.assertEqual(QgsProject.instance().filePathStorage(), Qgis.FilePathType.Relative)
        self.assertNotIn("SRC-02", codes(analyse()))
        backups = os.listdir(os.path.join(self.tmp, ".project_doctor_backups"))
        self.assertEqual(len(backups), 1)


class TestMemoryLayer(Base):
    def test_memory_layer_saved(self):
        lyr = memory_points("temp points")
        self.project.addMapLayer(lyr)
        self.save()
        f = next(x for x in analyse().findings if x.code == "SRC-04")
        res = f.fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertEqual(lyr.providerType(), "ogr")
        self.assertEqual(lyr.featureCount(), 3)
        self.assertNotIn("SRC-04", codes(analyse()))


class TestCrs(Base):
    def test_layer_without_crs(self):
        lyr = memory_points("no crs", crs=None)
        self.project.addMapLayer(lyr)
        lyr.setCrs(QgsCoordinateReferenceSystem())   # SCR inconnu, comme une couche sans .prj
        self.assertIn("SCR-01", codes(analyse()))


class TestCartography(Base):
    def test_missing_font_in_labels_and_layout(self):
        lyr = memory_points()
        s = QgsPalLayerSettings()
        s.fieldName = "id"
        fmt = QgsTextFormat()
        fmt.setFont(QFont("Police Inexistante PD"))
        s.setFormat(fmt)
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
        self.project.addMapLayer(lyr)
        layout = QgsPrintLayout(self.project)
        layout.initializeDefaults()
        layout.setName("A3 report")
        lab = QgsLayoutItemLabel(layout)
        lab.setText("Title")
        tf = QgsTextFormat()
        tf.setFont(QFont("Police Inexistante PD"))
        lab.setTextFormat(tf)
        layout.addLayoutItem(lab)
        self.project.layoutManager().addLayout(layout)
        f = next(x for x in analyse().findings if x.code == "CAR-01")
        self.assertIn("Police Inexistante PD", f.title)
        self.assertIn("A3 report", f.detail)
        self.assertIn("(labels)", f.detail)

    def test_missing_svg(self):
        lyr = memory_points()
        sym = QgsMarkerSymbol()
        sym.changeSymbolLayer(0, QgsSvgMarkerSymbolLayer(os.path.join(self.tmp, "pompe_absente.svg")))
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        self.project.addMapLayer(lyr)
        f = next(x for x in analyse().findings if x.code == "CAR-02")
        self.assertIn("pompe_absente.svg", f.detail)

    def test_library_svg_is_found(self):
        lyr = memory_points()
        sym = QgsMarkerSymbol()
        sym.changeSymbolLayer(0, QgsSvgMarkerSymbolLayer("gpsicons/plane.svg"))
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        self.project.addMapLayer(lyr)
        self.assertNotIn("CAR-02", codes(analyse()))


if __name__ == "__main__":
    unittest.main()
