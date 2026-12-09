"""Version 0.3 : empaquetage (dossier, ZIP, GeoPackage unique, README, contrôle du paquet)."""
import os
import shutil
import tempfile
import unittest
import zipfile

from helpers import fresh_project, memory_points, start_qgis, write_gpkg, write_svg

from qgis.core import (QgsMarkerSymbol, QgsProject, QgsSingleSymbolRenderer, QgsSvgMarkerSymbolLayer,
                       QgsVectorFileWriter, QgsVectorLayer)

start_qgis()

from project_doctor.package.packager import CONVERTED, COPIED, DATABASE, PackageOptions, package_project  # noqa: E402


def write_shp(path, name="routes"):
    lyr = memory_points(name)
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "ESRI Shapefile"
    err = QgsVectorFileWriter.writeAsVectorFormatV3(lyr, path, QgsProject.instance().transformContext(), opts)
    assert err[0] == QgsVectorFileWriter.WriterError.NoError, err
    return path


def open_project(path):
    p = QgsProject()
    assert p.read(path), p.error()
    return p


class PackageBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pd_v03_")
        self.proj_dir = os.path.join(self.tmp, "travail", "projet")
        self.outside = os.path.join(self.tmp, "ailleurs")
        self.out = os.path.join(self.tmp, "sortie")
        for d in (self.proj_dir, self.outside, self.out):
            os.makedirs(d)
        p = fresh_project()
        os.makedirs(os.path.join(self.proj_dir, "donnees"))
        g = write_gpkg(os.path.join(self.proj_dir, "donnees", "ecoles.gpkg"), "ecoles")
        self.ecoles = QgsVectorLayer(f"{g}|layername=ecoles", "Écoles", "ogr")
        shp = write_shp(os.path.join(self.outside, "routes.shp"))
        self.routes = QgsVectorLayer(shp, "Routes", "ogr")
        self.temp = memory_points("Relevés")
        for lyr in (self.ecoles, self.routes, self.temp):
            self.assertTrue(lyr.isValid())
            p.addMapLayer(lyr)
        svg = write_svg(os.path.join(self.outside, "icones", "puits.svg"))
        sym = QgsMarkerSymbol()
        sym.changeSymbolLayer(0, QgsSvgMarkerSymbolLayer(svg))
        self.routes.setRenderer(QgsSingleSymbolRenderer(sym))
        self.project_file = os.path.join(self.proj_dir, "carte.qgs")
        self.assertTrue(p.write(self.project_file))
        self.project = p

    def tearDown(self):
        QgsProject.instance().clear()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestFolder(PackageBase):
    def test_copy_mode(self):
        res = package_project(PackageOptions(self.out), self.project)
        self.assertTrue(res.ok, res.message)
        pkg = res.path
        self.assertEqual(pkg, os.path.join(self.out, "carte"))
        # données du dossier projet : même chemin relatif ; données extérieures : data/
        self.assertTrue(os.path.isfile(os.path.join(pkg, "donnees", "ecoles.gpkg")))
        for ext in (".shp", ".shx", ".dbf", ".prj"):
            self.assertTrue(os.path.isfile(os.path.join(pkg, "data", "routes" + ext)), ext)
        self.assertTrue(os.path.isfile(os.path.join(pkg, "symbols", "puits.svg")))
        self.assertTrue(os.path.isfile(os.path.join(pkg, "README.txt")))
        status = {e.name: e.status for e in res.layers}
        self.assertEqual(status, {"Écoles": COPIED, "Routes": COPIED, "Relevés": CONVERTED})
        self.assertEqual(res.invalid_layers, [])
        self.assertEqual(res.blocking, 0, [f.title for f in res.report.findings])
        # le projet ouvert n'a pas bougé
        self.assertEqual(os.path.normpath(self.project.fileName()), os.path.normpath(self.project_file))
        self.assertEqual(self.project.mapLayer(self.temp.id()).providerType(), "memory")

    def test_package_survives_a_move(self):
        res = package_project(PackageOptions(self.out), self.project)
        self.assertTrue(res.ok, res.message)
        self.project.clear()
        shutil.rmtree(self.outside)                      # les originaux disparaissent
        moved = os.path.join(self.tmp, "autre_poste", "carte")
        shutil.move(res.path, moved)
        p = open_project(os.path.join(moved, "carte.qgs"))
        try:
            layers = {lyr.name(): lyr for lyr in p.mapLayers().values()}
            self.assertTrue(all(lyr.isValid() for lyr in layers.values()), [n for n, x in layers.items() if not x.isValid()])
            self.assertEqual(layers["Relevés"].featureCount(), 3)
            sl = layers["Routes"].renderer().symbol().symbolLayer(0)
            self.assertTrue(os.path.isfile(sl.path()), sl.path())
            self.assertTrue(sl.path().startswith(moved.replace("\\", "/")) or os.path.normcase(sl.path()).startswith(os.path.normcase(moved)))
        finally:
            p.clear()

    def test_qgz_project(self):
        qgz = os.path.join(self.proj_dir, "carte_z.qgz")
        self.assertTrue(self.project.write(qgz))
        res = package_project(PackageOptions(self.out), self.project)
        self.assertTrue(res.ok, res.message)
        self.assertTrue(os.path.isfile(os.path.join(res.path, "carte_z.qgz")))
        self.assertEqual(res.invalid_layers, [])

    def test_existing_folder_gets_suffix(self):
        os.makedirs(os.path.join(self.out, "carte"))
        res = package_project(PackageOptions(self.out), self.project)
        self.assertTrue(res.ok, res.message)
        self.assertEqual(res.path, os.path.join(self.out, "carte_2"))

    def test_single_gpkg(self):
        res = package_project(PackageOptions(self.out, single_gpkg=True), self.project)
        self.assertTrue(res.ok, res.message)
        self.assertTrue(all(e.status == CONVERTED for e in res.layers), [(e.name, e.status) for e in res.layers])
        gpkg = os.path.join(res.path, "data", "carte_layers.gpkg")
        self.assertTrue(os.path.isfile(gpkg))
        self.assertFalse(os.path.exists(os.path.join(res.path, "data", "routes.shp")))
        whole = QgsVectorLayer(gpkg, "x", "ogr")
        sub = whole.dataProvider().subLayers()
        self.assertEqual(len(sub), 3, sub)
        self.assertEqual(res.invalid_layers, [])


class TestScrub(unittest.TestCase):
    def test_patterns(self):
        from project_doctor.package.packager import scrub_passwords
        for src in ("dbname='g' user='u' password='a b\\'c' sslmode=disable",  # pragma: allowlist secret (faux mot de passe de test)
                    "dbname=&apos;g&apos; password=&apos;x&apos; sslmode=disable",
                    "host=h password=plain port=5432"):
            out = scrub_passwords(src)
            self.assertNotIn("password", out, out)
            self.assertTrue(out.split()[0].startswith(("dbname", "host")))


class TestZipAndChecks(PackageBase):
    def test_zip(self):
        z = os.path.join(self.out, "livraison.zip")
        res = package_project(PackageOptions(z, as_zip=True), self.project)
        self.assertTrue(res.ok, res.message)
        self.assertEqual(res.path, z)
        with zipfile.ZipFile(z) as zf:
            names = set(zf.namelist())
        self.assertIn("carte/carte.qgs", names)
        self.assertIn("carte/README.txt", names)
        self.assertIn("carte/data/routes.dbf", names)
        self.assertIn("carte/data/carte_layers.gpkg", names)
        self.assertEqual(os.listdir(self.out), ["livraison.zip"])

    def test_unsaved_changes_refused(self):
        self.project.setDirty(True)
        res = package_project(PackageOptions(self.out), self.project)
        self.assertFalse(res.ok)
        self.assertEqual(os.listdir(self.out), [])

    def test_never_saved_refused(self):
        p = fresh_project()
        p.addMapLayer(memory_points("x"))
        res = package_project(PackageOptions(self.out), p)
        self.assertFalse(res.ok)

    def test_password_removed(self):
        uri = ("dbname='gis' host=127.0.0.1 port=1 user='agent' password='TestOnly123' connect_timeout=1 "  # pragma: allowlist secret (faux mot de passe de test)
               "sslmode=disable key='id' srid=4326 type=Point table=\"public\".\"pts\" (geom)")
        db = QgsVectorLayer(uri, "Base", "postgres")
        self.project.addMapLayer(db, True)
        self.assertTrue(self.project.write())
        res = package_project(PackageOptions(self.out), self.project)
        self.assertTrue(res.ok, res.message)
        self.assertEqual({e.name: e.status for e in res.layers}["Base"], DATABASE)
        with open(os.path.join(res.path, "carte.qgs"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("TestOnly123", text)
        with open(os.path.join(res.path, "README.txt"), encoding="utf-8") as fh:
            readme = fh.read()
        self.assertNotIn("TestOnly123", readme)
        self.assertIn("passwords were removed", readme)


if __name__ == "__main__":
    unittest.main()
