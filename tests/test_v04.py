"""Version 0.4 : plugins face au flux QGIS 4, analyse des scripts."""
import os
import shutil
import tempfile
import unittest

from helpers import fresh_project, memory_points, start_qgis

from qgis.core import QgsSettings

start_qgis()

from project_doctor.migration import feed as feedmod  # noqa: E402
from project_doctor.migration.plugins import (CORE, LOCAL_QT6, NOT_PUBLISHED, PUBLISHED, UNKNOWN,  # noqa: E402
                                              assess, installed_plugins, plugins_used_by_project)
from project_doctor.migration.scripts import project_macros, scan_source  # noqa: E402

FEED = b"""<?xml version='1.0' encoding='UTF-8'?>
<plugins>
  <pyqgis_plugin name="Quick Tool" version="2.0" plugin_id="1">
    <file_name>quicktool.2.0.zip</file_name><experimental>False</experimental><deprecated>False</deprecated>
  </pyqgis_plugin>
  <pyqgis_plugin name="Quick Tool" version="2.1b" plugin_id="1">
    <file_name>quicktool.2.1b.zip</file_name><experimental>True</experimental><deprecated>False</deprecated>
  </pyqgis_plugin>
  <pyqgis_plugin name="Other" version="1.0" plugin_id="2">
    <file_name>Other_Plugin.1.0.zip</file_name><experimental>False</experimental><deprecated>True</deprecated>
  </pyqgis_plugin>
</plugins>"""


def make_plugin(folder, pid, name, version="1.0", extra=""):
    d = os.path.join(folder, pid)
    os.makedirs(d)
    open(os.path.join(d, "__init__.py"), "w").close()
    with open(os.path.join(d, "metadata.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"[general]\nname={name}\nversion={version}\nqgisMinimumVersion=3.0\n{extra}")


class TestFeed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pd_v04_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_parse(self):
        f = feedmod.parse_feed(FEED)
        self.assertEqual(set(f), {"quicktool", "other_plugin"})
        self.assertEqual(f["quicktool"].version, "2.0")        # la version stable passe avant l'expérimentale
        self.assertTrue(f["other_plugin"].deprecated)

    def test_cache_and_offline(self):
        cache = os.path.join(self.tmp, "c", "feed.xml")
        calls = []

        def ok(url):
            calls.append(url)
            return FEED

        def down(url):
            raise IOError("no network")

        plugins, origin = feedmod.load_feed("4.4", fetch=ok, cache_file=cache)
        self.assertIn("quicktool", plugins)
        self.assertEqual(calls, ["https://plugins.qgis.org/plugins/plugins.xml?qgis=4.4"])
        plugins, origin = feedmod.load_feed("4.4", fetch=ok, cache_file=cache)     # cache récent : pas de téléchargement
        self.assertEqual(len(calls), 1)
        self.assertIn("saved on", origin)
        plugins, origin = feedmod.load_feed("4.4", refresh=True, fetch=down, cache_file=cache)
        self.assertIn("quicktool", plugins)
        self.assertIn("download failed", origin)
        none, origin = feedmod.load_feed("4.4", fetch=down, cache_file=os.path.join(self.tmp, "absent.xml"))
        self.assertIsNone(none)

    def test_bad_download_keeps_cache(self):
        cache = os.path.join(self.tmp, "feed.xml")
        feedmod.load_feed("4.4", fetch=lambda u: FEED, cache_file=cache)
        plugins, origin = feedmod.load_feed("4.4", refresh=True, fetch=lambda u: b"<html>error", cache_file=cache)
        self.assertIn("quicktool", plugins)
        with open(cache, "rb") as fh:
            self.assertEqual(fh.read(), FEED)


class TestPlugins(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pd_v04_")
        self.user = os.path.join(self.tmp, "user")
        self.system = os.path.join(self.tmp, "system")
        make_plugin(self.user, "quicktool", "Quick Tool")
        make_plugin(self.user, "oldtool", "Old Tool", extra="qgisMaximumVersion=3.99\n")
        make_plugin(self.user, "changeDataSource", "changeDataSource")
        make_plugin(self.user, "teamtool", "Team Tool", extra="supportsQt6=True\n")
        make_plugin(self.system, "processing", "Processing")
        os.makedirs(os.path.join(self.user, "notaplugin"))
        self.settings = QgsSettings()
        self.settings.setValue("PythonPlugins/quicktool", True)
        self.settings.setValue("PythonPlugins/oldtool", False)

    def tearDown(self):
        for k in ("quicktool", "oldtool"):
            self.settings.remove(f"PythonPlugins/{k}")
        fresh_project()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_installed(self):
        inst = {p.id: p for p in installed_plugins([self.user], self.system, self.settings)}
        self.assertEqual(set(inst), {"quicktool", "oldtool", "changeDataSource", "teamtool", "processing"})
        self.assertTrue(inst["processing"].core)
        self.assertTrue(inst["quicktool"].enabled)
        self.assertFalse(inst["oldtool"].enabled)
        self.assertTrue(inst["teamtool"].supports_qt6)

    def test_assess(self):
        inst = installed_plugins([self.user], self.system, self.settings)
        st = {s.id: s for s in assess(inst, {"oldtool"}, feedmod.parse_feed(FEED), "4.4")}
        self.assertEqual(st["quicktool"].status, PUBLISHED)
        self.assertIn("installed 1.0", st["quicktool"].detail)
        self.assertEqual(st["processing"].status, CORE)
        self.assertEqual(st["teamtool"].status, LOCAL_QT6)
        self.assertEqual(st["oldtool"].status, NOT_PUBLISHED)
        self.assertIn("3.99", st["oldtool"].detail)
        self.assertIn("Change Data Source", st["changeDataSource"].alternative)
        ordered = assess(inst, {"oldtool"}, feedmod.parse_feed(FEED), "4.4")
        self.assertEqual(ordered[0].id, "oldtool")              # plugin utilisé et non publié en tête
        unknown = {s.id: s.status for s in assess(inst, set(), None, "4.4")}
        self.assertEqual(unknown["quicktool"], UNKNOWN)

    def test_used_by_project(self):
        p = fresh_project()
        p.writeEntry("quicktool", "/zoom", "3")
        lyr = memory_points("x")
        lyr.setCustomProperty("teamtool/form", "a")
        p.addMapLayer(lyr)
        for ext in (".qgs", ".qgz"):
            path = os.path.join(self.tmp, "p" + ext)
            self.assertTrue(p.write(path))
            inst = installed_plugins([self.user], self.system, self.settings)
            self.assertEqual(plugins_used_by_project(path, inst), {"quicktool", "teamtool"}, ext)
        self.assertEqual(plugins_used_by_project("", inst), set())


class TestScripts(unittest.TestCase):
    def messages(self, src):
        return [(i.line, i.message) for i in scan_source(src)]

    def test_rules(self):
        src = "\n".join([
            "from PyQt5.QtCore import Qt, QVariant, QRegExp",          # 1
            "from qgis.PyQt.QtWidgets import QMessageBox",              # 2
            "from qgis.core import QgsField",                           # 3
            "f = QgsField('a', QVariant.Int)",                          # 4
            "a = Qt.AlignLeft",                                         # 5
            "b = Qt.AlignmentFlag.AlignLeft",                           # 6
            "QMessageBox().exec_()",                                    # 7
            "import PyQt5.QtWebKit",                                    # 8
        ])
        found = self.messages(src)
        lines = {ln for ln, _ in found}
        self.assertTrue({1, 4, 5, 7, 8} <= lines, found)
        self.assertNotIn(6, lines)
        self.assertNotIn(2, lines)
        self.assertTrue(any("QRegularExpression" in m for _, m in found))
        self.assertTrue(any("Qt.AlignmentFlag.AlignLeft" in m for _, m in found))
        self.assertTrue(any("QMetaType.Type.Int" in m for _, m in found))

    def test_clean_and_broken(self):
        self.assertEqual(self.messages("from qgis.PyQt.QtCore import Qt\nx = Qt.AlignmentFlag.AlignTop\n"), [])
        bad = self.messages("print 'hello'\n")
        self.assertEqual(len(bad), 1)
        self.assertIn("Python 3", bad[0][1])

    def test_project_macros(self):
        p = fresh_project()
        p.writeEntry("Macros", "/pythonCode", "def openProject():\n    d.exec_()\n")
        tmp = tempfile.mkdtemp(prefix="pd_v04_")
        try:
            path = os.path.join(tmp, "m.qgs")
            self.assertTrue(p.write(path))
            from project_doctor.migration.plugins import project_xml
            code = project_macros(project_xml(path))
            self.assertIn("exec_", code)
            self.assertEqual(len(scan_source(code, "macros")), 1)
        finally:
            fresh_project()
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
