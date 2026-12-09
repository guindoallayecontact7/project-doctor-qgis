"""Version 1.0 : contrôles SCR-02/03, CAR-04, PERF, QUAL, EXT, PRJ-02 et réparations de performance."""
import os
import shutil
import tempfile
import unittest

from helpers import fresh_project, memory_points, start_qgis

from qgis.core import (QgsAction, QgsCoordinateReferenceSystem, QgsFeature, QgsField, QgsGeometry, QgsLayoutItemMap,
                       QgsPointXY, QgsPrintLayout, QgsProject, QgsRasterLayer, QgsVectorFileWriter, QgsVectorLayer,
                       Qgis)
from qgis.PyQt.QtCore import QMetaType

start_qgis()

from project_doctor.core.context import LayerInfo, ProjectContext, build_context  # noqa: E402
from project_doctor.core.registry import all_checks  # noqa: E402
from project_doctor.core.runner import run_checks  # noqa: E402
from project_doctor.i18n import set_language  # noqa: E402


def run(ctx, code):
    spec = next(s for s in all_checks() if s.code == code)
    return list(spec.func(ctx) or [])


def codes(project, code):
    return [f for f in run_checks(build_context(project), codes=[code]).findings]


def big_tiff(path, w=6000, h=5000):
    from osgeo import gdal
    ds = gdal.GetDriverByName("GTiff").Create(path, w, h, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
    ds.SetGeoTransform([0, 1, 0, 0, 0, -1])
    ds.GetRasterBand(1).Fill(7)
    ds = None
    return path


class Base(unittest.TestCase):
    def setUp(self):
        set_language("en")
        self.tmp = tempfile.mkdtemp(prefix="pd_v10_")
        self.p = fresh_project()

    def tearDown(self):
        self.p.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestCrs(Base):
    def test_reprojected(self):
        a = memory_points("a")
        b = memory_points("b", crs="EPSG:3857")
        for lyr, crs in ((a, "EPSG:4326"), (b, "EPSG:3857")):
            self.p.addMapLayer(lyr)
            lyr.setCrs(QgsCoordinateReferenceSystem(crs))
        found = codes(self.p, "SCR-02")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].objects, [b.id()])

    def test_degrees(self):
        self.p.setEllipsoid("NONE")
        self.assertEqual(len(codes(self.p, "SCR-03")), 1)
        self.p.setEllipsoid("EPSG:7030")
        self.assertEqual(codes(self.p, "SCR-03"), [])
        lyr = memory_points("pts")
        self.p.addMapLayer(lyr)
        lyr.addExpressionField("length(make_line($geometry, make_point(0, 0)))", QgsField("len", QMetaType.Type.Double))
        found = codes(self.p, "SCR-03")
        self.assertEqual(len(found), 1)
        self.assertIn("length(", found[0].detail)


class TestLayouts(Base):
    def layout_with(self, lyr):
        layout = QgsPrintLayout(self.p)
        layout.initializeDefaults()
        layout.setName("A4")
        m = QgsLayoutItemMap(layout)
        m.setKeepLayerSet(True)
        m.setLayers([lyr])
        layout.addLayoutItem(m)
        self.p.layoutManager().addLayout(layout)
        return layout

    def test_legend_and_scalebar_fonts(self):
        # régression 1.0.1 : le format du style de légende pointait dans un objet déjà libéré
        # (plantage sur le projet Rotocu)
        import gc
        from qgis.core import QgsLayoutItemLegend, QgsLayoutItemScaleBar
        lyr = memory_points("routes")
        self.p.addMapLayer(lyr)
        layout = self.layout_with(lyr)
        for cls in (QgsLayoutItemLegend, QgsLayoutItemScaleBar):
            item = cls(layout)
            layout.addLayoutItem(item)
        for _ in range(3):
            ctx = build_context(self.p)
            gc.collect()
            fams = [f.family for f in ctx.fonts]
            self.assertTrue(all(fams), fams)
            self.assertTrue(any("légende" in f.where or "legend" in f.where for f in ctx.fonts))

    def test_reference_in_file(self):
        lyr = memory_points("routes")
        self.p.addMapLayer(lyr)
        self.layout_with(lyr)
        path = os.path.join(self.tmp, "l.qgs")
        self.assertTrue(self.p.write(path))
        self.assertEqual(codes(self.p, "CAR-04"), [])
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(f">{lyr.id()}</Layer>", text)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace(f">{lyr.id()}</Layer>", ">ghost_layer_id</Layer>"))
        p2 = QgsProject()
        self.assertTrue(p2.read(path))
        try:
            found = run_checks(build_context(p2), codes=["CAR-04"]).findings
            self.assertEqual(len(found), 1)
            self.assertIn("no longer in the project", found[0].detail)
        finally:
            p2.clear()

    def test_atlas_without_coverage(self):
        lyr = memory_points("communes")
        self.p.addMapLayer(lyr)
        layout = self.layout_with(lyr)
        layout.atlas().setCoverageLayer(lyr)
        layout.atlas().setEnabled(True)
        self.assertEqual(codes(self.p, "CAR-04"), [])
        path = os.path.join(self.tmp, "a.qgs")
        self.assertTrue(self.p.write(path))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(f'coverageLayer="{lyr.id()}"', text)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace(f'coverageLayer="{lyr.id()}"', 'coverageLayer="ghost"'))
        p2 = QgsProject()
        self.assertTrue(p2.read(path))
        try:
            found = run_checks(build_context(p2), codes=["CAR-04"]).findings
            self.assertEqual(len(found), 1)
        finally:
            p2.clear()


class TestPerformance(Base):
    def test_pyramids(self):
        tif = big_tiff(os.path.join(self.tmp, "ortho.tif"))
        r = QgsRasterLayer(tif, "ortho")
        self.assertTrue(r.isValid())
        self.p.addMapLayer(r)
        found = codes(self.p, "PERF-01")
        self.assertEqual(len(found), 1)
        res = found[0].fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertTrue(os.path.isfile(tif + ".ovr"))
        self.assertEqual(codes(self.p, "PERF-01"), [])

    def test_small_raster_ignored(self):
        r = QgsRasterLayer(big_tiff(os.path.join(self.tmp, "s.tif"), 200, 200), "s")
        self.p.addMapLayer(r)
        self.assertEqual(codes(self.p, "PERF-01"), [])

    def test_spatial_index(self):
        src = QgsVectorLayer("Point?crs=EPSG:4326&field=id:integer", "big", "memory")
        feats = []
        for i in range(10050):
            f = QgsFeature(src.fields())
            f.setAttributes([i])
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(i % 100, i // 100)))
            feats.append(f)
        src.dataProvider().addFeatures(feats)
        shp = os.path.join(self.tmp, "big.shp")
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = "ESRI Shapefile"
        err = QgsVectorFileWriter.writeAsVectorFormatV3(src, shp, QgsProject.instance().transformContext(), opts)
        self.assertEqual(err[0], QgsVectorFileWriter.WriterError.NoError)
        if os.path.exists(os.path.join(self.tmp, "big.qix")):
            os.remove(os.path.join(self.tmp, "big.qix"))
        lyr = QgsVectorLayer(shp, "big", "ogr")
        self.p.addMapLayer(lyr)
        found = codes(self.p, "PERF-02")
        self.assertEqual(len(found), 1)
        res = found[0].fix.apply()
        self.assertTrue(res.ok, res.message)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "big.qix")))
        self.assertEqual(codes(self.p, "PERF-02"), [])

    def test_shapefile_limits(self):
        def shp(i, name, fields, size=0):
            return LayerInfo(str(i), name, "ogr", True, True, True, path=f"C:/d/{name}.shp", kind="vector",
                             field_names=fields, file_size=size)
        kml = ["Name", "descriptio", "altitudeMo", "tessellate", "visibility"]
        ctx = ProjectContext(layers=[shp(1, "parcelles", ["id", "superficie", "proprietai"], 1_900_000_000),
                                     shp(2, "reseau_a", kml), shp(3, "reseau_b", kml),
                                     shp(4, "kml_ok", ["Name", "tessellate", "visibility"])])
        found = run(ctx, "PERF-03")
        size = [f for f in found if "2 GB" in f.title]
        self.assertEqual(len(size), 1)
        self.assertIn("1.9 GB", size[0].detail)
        names = [f for f in found if f not in size]
        self.assertEqual(len(names), 1, "un seul constat pour tous les noms de champ")
        self.assertEqual(sorted(names[0].objects), ["1", "2", "3"])       # kml_ok : noms KML normaux ignorés
        self.assertIn("superficie", names[0].detail)
        self.assertNotIn("tessellate", names[0].detail)


class TestQuality(Base):
    def test_invalid_and_empty(self):
        poly = QgsVectorLayer("Polygon?crs=EPSG:4326", "zones", "memory")
        f = QgsFeature()
        f.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0, 1 1, 1 0, 0 1, 0 0))"))     # papillon
        g = QgsFeature()
        g.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0, 1 0, 1 1, 0 0))"))
        poly.dataProvider().addFeatures([f, g])
        empty = QgsVectorLayer("Point?crs=EPSG:4326", "vide", "memory")
        self.p.addMapLayers([poly, empty])
        bad = codes(self.p, "QUAL-01")
        self.assertEqual(len(bad), 1)
        self.assertIn("1 of 2", bad[0].detail)
        # une couche temporaire vide relève de SRC-04, pas de QUAL-02
        self.assertEqual(codes(self.p, "QUAL-02"), [])
        temp = [f for f in codes(self.p, "SRC-04") if f.objects == [empty.id()]]
        self.assertEqual(len(temp), 1)
        self.assertEqual(temp[0].severity.name, "WARNING")
        self.assertIn("empty temporary layer", temp[0].title)
        full = [f for f in codes(self.p, "SRC-04") if f.objects == [poly.id()]]
        self.assertEqual(full[0].severity.name, "BLOCKING")
        ctx = build_context(self.p, geometry_limit=0)
        self.assertEqual(run(ctx, "QUAL-01"), [])


class TestOutsideFolder(Base):
    def test_outside_project(self):
        from helpers import write_gpkg
        proj = os.path.join(self.tmp, "projet")
        ailleurs = os.path.join(self.tmp, "Telechargements")
        os.makedirs(os.path.join(proj, "donnees"))
        os.makedirs(ailleurs)
        inside = QgsVectorLayer(write_gpkg(os.path.join(proj, "donnees", "a.gpkg"), "a") + "|layername=a", "dedans", "ogr")
        out1 = QgsVectorLayer(write_gpkg(os.path.join(ailleurs, "b.gpkg"), "b") + "|layername=b", "dehors1", "ogr")
        out2 = QgsVectorLayer(write_gpkg(os.path.join(ailleurs, "c.gpkg"), "c") + "|layername=c", "dehors2", "ogr")
        tmp_layer = memory_points("temp")
        for lyr in (inside, out1, out2, tmp_layer):
            self.p.addMapLayer(lyr)
        self.assertTrue(self.p.write(os.path.join(proj, "p.qgz")))
        found = codes(self.p, "SRC-07")
        self.assertEqual(len(found), 1)
        self.assertEqual(sorted(found[0].objects), sorted([out1.id(), out2.id()]))
        self.assertIn("Telechargements", found[0].detail)
        self.assertIn("(2)", found[0].detail)

    def test_unsaved_project_ignored(self):
        self.p.addMapLayer(memory_points("temp"))
        self.assertEqual(codes(self.p, "SRC-07"), [])


class TestPackageSummary(unittest.TestCase):
    def test_plural_and_failure(self):
        from project_doctor.package.packager import COPIED, LayerEntry, PackageResult, summary
        set_language("fr")
        try:
            ok = PackageResult(True, "", path="C:/p", layers=[LayerEntry(str(i), COPIED, "") for i in range(3)])
            self.assertIn("3 copiée(s)", summary(ok))
            bad = PackageResult(False, "Dossier introuvable : C:/x")
            self.assertEqual(summary(bad), "Dossier introuvable : C:/x")
        finally:
            set_language("en")


class TestExtensions(Base):
    def test_unknown_function_and_module(self):
        lyr = memory_points("pts")
        self.p.addMapLayer(lyr)
        lyr.addExpressionField("pd_missing_function(1)", QgsField("x", QMetaType.Type.Int))
        lyr.actions().addAction(QgsAction(Qgis.AttributeActionType.GenericPython, "Open",
                                          "import pd_missing_module_xyz\npd_missing_module_xyz.run()"))
        found = codes(self.p, "EXT-01")
        self.assertEqual(len(found), 1)
        self.assertIn("pd_missing_function", found[0].detail)
        self.assertIn("pd_missing_module_xyz", found[0].detail)
        lyr2 = memory_points("ok")
        self.p.addMapLayer(lyr2)
        lyr2.addExpressionField("upper('a')", QgsField("y", QMetaType.Type.QString))
        self.assertEqual(len(codes(self.p, "EXT-01")), 1)

    def test_qgis4_and_models(self):
        ctx = ProjectContext(plugins_not_for_qgis4=["Old Tool"], qgis4_target="4.4",
                             model_missing_algs=[("Bassins", "saga:fillsinks"), ("Bassins", "x:y")])
        e2 = run(ctx, "EXT-02")
        self.assertEqual(len(e2), 1)
        self.assertIn("Old Tool", e2[0].detail)
        e3 = run(ctx, "EXT-03")
        self.assertEqual(len(e3), 1)
        self.assertIn("saga:fillsinks", e3[0].detail)
        self.assertEqual(run(ProjectContext(), "EXT-02"), [])


class TestProject(Base):
    def test_local_variables(self):
        self.p.setCustomVariables({"donnees": "D:/SIG/donnees", "reseau": "\\\\serveur\\partage", "n": "3",
                                   "url": "https://example.org/x"})
        found = codes(self.p, "PRJ-02")
        self.assertEqual(len(found), 1)
        self.assertIn("@donnees", found[0].detail)
        self.assertIn("@reseau", found[0].detail)
        self.assertNotIn("@url", found[0].detail)


class TestProcessing(Base):
    @classmethod
    def setUpClass(cls):
        from qgis.core import QgsApplication
        from project_doctor.processing.provider import ProjectDoctorProvider
        reg = QgsApplication.processingRegistry()
        if reg.providerById("projectdoctor") is None:
            cls.provider = ProjectDoctorProvider()
            reg.addProvider(cls.provider)

    def run_alg(self, alg_id, params):
        from qgis.core import QgsApplication, QgsProcessingContext, QgsProcessingFeedback
        alg = QgsApplication.processingRegistry().createAlgorithmById(alg_id)
        self.assertIsNotNone(alg, alg_id)
        ctx = QgsProcessingContext()
        ctx.setProject(self.p)
        return alg.run(params, ctx, QgsProcessingFeedback())

    def saved_project(self):
        from helpers import write_gpkg
        g = write_gpkg(os.path.join(self.tmp, "d.gpkg"), "d")
        self.p.addMapLayer(QgsVectorLayer(f"{g}|layername=d", "d", "ogr"))
        self.p.addMapLayer(memory_points("temp"))
        absent = QgsVectorLayer(os.path.join(self.tmp, "absent.shp"), "absent", "ogr")
        self.p.addMapLayer(absent, True)
        path = os.path.join(self.tmp, "proj.qgz")
        self.assertTrue(self.p.write(path))
        return path

    def test_diagnose_file(self):
        path = self.saved_project()
        html = os.path.join(self.tmp, "r.html")
        js = os.path.join(self.tmp, "r.json")
        res, ok = self.run_alg("projectdoctor:diagnose", {"PROJECT": path, "OUTPUT_HTML": html, "OUTPUT_JSON": js})
        self.assertTrue(ok)
        self.assertGreaterEqual(res["BLOCKING"], 1)            # fichier « absent.shp » introuvable
        self.assertTrue(os.path.isfile(html) and os.path.isfile(js))
        res, ok = self.run_alg("projectdoctor:diagnose", {"PROJECT": path, "FAIL_ON_BLOCKING": True,
                                                          "OUTPUT_HTML": html})
        self.assertFalse(ok)

    def test_package_current_project(self):
        self.saved_project()
        out = os.path.join(self.tmp, "out")
        res, ok = self.run_alg("projectdoctor:package", {"OUTPUT": out, "AS_ZIP": True})
        self.assertTrue(ok, res)
        self.assertTrue(res["PACKAGE"].endswith("proj.zip") and os.path.isfile(res["PACKAGE"]))


if __name__ == "__main__":
    unittest.main()
