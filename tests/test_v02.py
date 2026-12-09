"""Tests de la version 0.2 : polices, images, liaison de dossiers, choix, annulations, sauvegardes."""
import os
import shutil
import tempfile
import unittest

from helpers import fresh_project, some_installed_font, start_qgis, write_gpkg, write_svg

start_qgis()

from qgis.core import (QgsFontMarkerSymbolLayer, QgsLayoutItemLabel, QgsLayoutItemPicture,  # noqa: E402
                       QgsLayoutItemScaleBar, QgsMarkerSymbol, QgsPalLayerSettings, QgsPrintLayout, QgsProject,
                       QgsRuleBasedLabeling, QgsSingleSymbolRenderer, QgsSvgMarkerSymbolLayer, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtGui import QFont  # noqa: E402

from project_doctor.core import backup  # noqa: E402
from project_doctor.core.context import build_context  # noqa: E402
from project_doctor.core.runner import run_checks  # noqa: E402

MISSING = "Police Inexistante PD"


def analyse():
    return run_checks(build_context(QgsProject.instance()))


def find(rep, code):
    return [f for f in rep.findings if f.code == code]


class Base(unittest.TestCase):
    def setUp(self):
        # un niveau de plus : la recherche de candidats remonte au dossier parent,
        # qui doit rester propre au test (pas tout %TEMP%)
        self.root = tempfile.mkdtemp(prefix="pd02_")
        self.tmp = os.path.join(self.root, "w")
        os.makedirs(self.tmp)
        self.project = fresh_project()

    def tearDown(self):
        QgsProject.instance().clear()
        shutil.rmtree(self.root, ignore_errors=True)

    def save_and_reload(self, name="test.qgz"):
        path = os.path.join(self.tmp, name)
        self.project.setFileName(path)
        self.assertTrue(self.project.write(), self.project.error())
        self.project.clear()
        self.assertTrue(self.project.read(path))
        return path

    def gpkg_layer(self, name="pts", folder=None):
        folder = folder or self.tmp
        os.makedirs(folder, exist_ok=True)
        gp = write_gpkg(os.path.join(folder, f"{name}.gpkg"), name)
        lyr = QgsVectorLayer(f"{gp}|layername={name}", name, "ogr")
        self.assertTrue(lyr.isValid())
        return lyr


class TestFonts(Base):
    def build(self):
        lyr = self.gpkg_layer()
        s = QgsPalLayerSettings()
        s.fieldName = "id"
        fmt = QgsTextFormat()
        fmt.setFont(QFont(MISSING))
        s.setFormat(fmt)
        lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
        lyr.setLabelsEnabled(True)
        sym = QgsMarkerSymbol()
        sym.changeSymbolLayer(0, QgsFontMarkerSymbolLayer(MISSING, "A"))
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        self.project.addMapLayer(lyr)
        lay = QgsPrintLayout(self.project)
        lay.initializeDefaults()
        lay.setName("A3")
        lab = QgsLayoutItemLabel(lay)
        tf = QgsTextFormat()
        tf.setFont(QFont(MISSING))
        lab.setTextFormat(tf)
        lay.addLayoutItem(lab)
        sb = QgsLayoutItemScaleBar(lay)
        sb.setTextFormat(tf)
        lay.addLayoutItem(sb)
        self.project.layoutManager().addLayout(lay)

    def test_original_name_after_reload_then_replace_and_undo(self):
        self.build()
        self.save_and_reload()
        found = find(analyse(), "CAR-01")
        self.assertEqual(len(found), 1, [f.title for f in found])
        f = found[0]
        self.assertIn(MISSING, f.title)                      # nom d'origine, pas la police de secours
        self.assertIn("scale bar", f.detail)
        new = some_installed_font()
        self.assertEqual(f.fix.choice.kind, "font")
        res = f.fix.apply(new)
        self.assertTrue(res.ok, res.message)
        self.assertIn("4 element(s)", res.message)           # étiquettes, marqueur, étiquette et barre d'échelle
        self.assertEqual(find(analyse(), "CAR-01"), [])
        lyr = list(QgsProject.instance().mapLayers().values())[0]
        self.assertEqual(lyr.labeling().settings().format().font().family(), new)
        self.assertEqual(lyr.renderer().symbol().symbolLayer(0).fontFamily(), new)
        res.undo()
        self.assertEqual(len(find(analyse(), "CAR-01")), 1)

    def test_rule_based_labels(self):
        lyr = self.gpkg_layer()
        s = QgsPalLayerSettings()
        s.fieldName = "id"
        fmt = QgsTextFormat()
        fmt.setFont(QFont(MISSING))
        s.setFormat(fmt)
        root = QgsRuleBasedLabeling.Rule(None)
        root.appendChild(QgsRuleBasedLabeling.Rule(QgsPalLayerSettings(s)))
        lyr.setLabeling(QgsRuleBasedLabeling(root))
        lyr.setLabelsEnabled(True)
        self.project.addMapLayer(lyr)
        f = find(analyse(), "CAR-01")[0]
        self.assertTrue(f.fix.apply(some_installed_font()).ok)
        self.assertEqual(find(analyse(), "CAR-01"), [])

    def test_refuses_font_not_installed(self):
        self.build()
        f = find(analyse(), "CAR-01")[0]
        self.assertFalse(f.fix.apply("Autre Police Absente").ok)


class TestAssets(Base):
    def svg_layer(self, svg_path):
        lyr = self.gpkg_layer()
        sym = QgsMarkerSymbol()
        sym.changeSymbolLayer(0, QgsSvgMarkerSymbolLayer(svg_path))
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        self.project.addMapLayer(lyr)
        return lyr

    def test_missing_svg_relinked_and_undone(self):
        lyr = self.svg_layer(os.path.join(self.tmp, "old", "pompe.svg"))
        new = write_svg(os.path.join(self.tmp, "icons", "pompe.svg"))
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        f = find(analyse(), "CAR-02")[0]
        self.assertTrue(f.fix.safe_for_batch)
        res = f.fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertEqual(os.path.normcase(os.path.normpath(lyr.renderer().symbol().symbolLayer(0).path())),
                         os.path.normcase(new))
        self.assertEqual(find(analyse(), "CAR-02"), [])
        res.undo()
        self.assertEqual(len(find(analyse(), "CAR-02")), 1)

    def test_svg_outside_project_copied(self):
        outside = tempfile.mkdtemp(prefix="pd02_out_")
        try:
            svg = write_svg(os.path.join(outside, "pompe.svg"))
            lyr = self.svg_layer(svg)
            lay = QgsPrintLayout(self.project)
            lay.initializeDefaults()
            pic = QgsLayoutItemPicture(lay)
            pic.setPicturePath(svg)
            lay.addLayoutItem(pic)
            self.project.layoutManager().addLayout(lay)
            proj_dir = os.path.join(self.tmp, "projet")
            os.makedirs(proj_dir)
            self.project.setFileName(os.path.join(proj_dir, "p.qgz"))
            self.project.write()
            f = find(analyse(), "CAR-03")[0]
            res = f.fix.apply()
            self.assertTrue(res.ok, res.message)
            copy = os.path.join(proj_dir, "symbols", "pompe.svg")
            self.assertTrue(os.path.isfile(copy))
            self.assertEqual(os.path.normcase(os.path.normpath(lyr.renderer().symbol().symbolLayer(0).path())),
                             os.path.normcase(copy))
            self.assertEqual(os.path.normcase(os.path.normpath(pic.picturePath())), os.path.normcase(copy))
            self.assertEqual(find(analyse(), "CAR-03"), [])
        finally:
            shutil.rmtree(outside, ignore_errors=True)

    def test_library_svg_not_flagged_outside(self):
        self.svg_layer("gpsicons/plane.svg")
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        rep = analyse()
        self.assertEqual(find(rep, "CAR-02") + find(rep, "CAR-03"), [])


class TestRelinkMore(Base):
    def test_folder_relink_and_undo(self):
        data = os.path.join(self.tmp, "data")
        a, b = self.gpkg_layer("roads", data), self.gpkg_layer("rivers", data)
        self.project.addMapLayers([a, b])
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        path = self.project.fileName()
        self.project.clear()
        shutil.move(data, os.path.join(self.tmp, "donnees_2026"))
        self.project.read(path)
        rep = analyse()
        src = find(rep, "SRC-01")
        self.assertEqual(len(src), 1, [x.title for x in src])
        self.assertEqual(len(src[0].objects), 2)
        res = src[0].fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertTrue(all(lyr.isValid() for lyr in QgsProject.instance().mapLayers().values()))
        res.undo()
        self.assertFalse(any(lyr.isValid() for lyr in QgsProject.instance().mapLayers().values()))

    def test_several_candidates_choice(self):
        lyr = self.gpkg_layer("pts")
        self.project.addMapLayer(lyr)
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        path = self.project.fileName()
        self.project.clear()
        for d in ("v1", "v2"):
            os.makedirs(os.path.join(self.tmp, d))
            shutil.copy(os.path.join(self.tmp, "pts.gpkg"), os.path.join(self.tmp, d, "pts.gpkg"))
        os.remove(os.path.join(self.tmp, "pts.gpkg"))
        self.project.read(path)
        f = find(analyse(), "SRC-01")[0]
        self.assertEqual(f.fix.choice.kind, "option")
        self.assertEqual(len(f.fix.choice.options), 2)
        self.assertTrue(f.fix.apply(f.fix.choice.options[1]).ok)
        self.assertEqual(find(analyse(), "SRC-01"), [])

    def test_wrong_file_keeps_old_source(self):
        lyr = self.gpkg_layer("pts")
        self.project.addMapLayer(lyr)
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        path = self.project.fileName()
        self.project.clear()
        os.remove(os.path.join(self.tmp, "pts.gpkg"))
        self.project.read(path)
        lyr = list(QgsProject.instance().mapLayers().values())[0]
        before = lyr.source()
        bad = os.path.join(self.tmp, "notes.txt")
        open(bad, "w").close()
        f = find(analyse(), "SRC-01")[0]
        self.assertEqual(f.fix.choice.kind, "file")
        res = f.fix.apply(bad)
        self.assertFalse(res.ok)
        self.assertEqual(lyr.source(), before)


class TestBackups(unittest.TestCase):
    def test_prune_keeps_20_and_other_projects(self):
        d = tempfile.mkdtemp(prefix="pd02_bk_")
        try:
            proj = os.path.join(d, "a.qgz")
            other = os.path.join(d, "a_b.qgz")
            open(proj, "w").close()
            open(other, "w").close()
            backup.backup_project(other)
            for _ in range(25):
                backup.backup_project(proj)
            files = os.listdir(os.path.join(d, backup.BACKUP_DIR))
            self.assertEqual(sum(1 for f in files if f.startswith("a_2")), 20)
            self.assertEqual(sum(1 for f in files if f.startswith("a_b_")), 1)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestPathsUndo(Base):
    def test_relative_paths_undo(self):
        from qgis.core import Qgis
        self.project.addMapLayer(self.gpkg_layer())
        self.project.setFilePathStorage(Qgis.FilePathType.Absolute)
        self.project.setFileName(os.path.join(self.tmp, "p.qgz"))
        self.project.write()
        res = find(analyse(), "SRC-02")[0].fix.apply()
        self.assertTrue(res.ok)
        self.assertTrue(res.undo().ok)
        self.assertEqual(QgsProject.instance().filePathStorage(), Qgis.FilePathType.Absolute)


if __name__ == "__main__":
    unittest.main()
