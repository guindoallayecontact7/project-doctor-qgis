"""Test rapide du panneau avec une interface factice (lancer avec le Python de QGIS, sans écran)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from qgis.core import QgsApplication, QgsProject  # noqa: E402

app = QgsApplication([], True)
app.initQgis()
from helpers import memory_points  # noqa: E402
from project_doctor.checks import load_all  # noqa: E402
from project_doctor.ui.dock import DoctorDock  # noqa: E402


class Bar:
    def pushMessage(self, *a):  # noqa: N802
        print("message:", a[1])


class FakeIface:
    def messageBar(self):  # noqa: N802
        return Bar()

    def layerTreeView(self):  # noqa: N802
        return None


load_all()
QgsProject.instance().addMapLayer(memory_points("temp"))
dock = DoctorDock(FakeIface())
dock.analyse()
rep = dock.report
print("findings:", [(f.code, f.title) for f in rep.findings])
print("tree groups:", dock.tree.topLevelItemCount(), "buttons:", dock.b_all.isEnabled(), dock.b_report.isEnabled())
assert dock.tree.topLevelItemCount() >= 1 and dock.b_report.isEnabled()

# onglet Partager : projet enregistré sans problème bloquant, destination imposée
import shutil  # noqa: E402
import tempfile  # noqa: E402
from helpers import write_gpkg  # noqa: E402
from qgis.core import QgsVectorLayer  # noqa: E402
tmp = tempfile.mkdtemp(prefix="pd_gui_")
prj = QgsProject.instance()
prj.clear()
os.makedirs(os.path.join(tmp, "projet"))
g = write_gpkg(os.path.join(tmp, "projet", "d.gpkg"), "d")
prj.addMapLayer(QgsVectorLayer(f"{g}|layername=d", "d", "ogr"))
assert prj.write(os.path.join(tmp, "projet", "p.qgz"))
os.makedirs(os.path.join(tmp, "out"))
assert dock.tabs.count() == 3 and dock.tabs.tabText(1) == "Share"
dock.share._destination = lambda _p: os.path.join(tmp, "out")
dock.share.make_package()
print("share:", dock.share.result.text()[:160])
assert os.path.isfile(os.path.join(tmp, "out", "p", "p.qgz")) and dock.share.last_path

# onglet QGIS 4 : flux factice, cache dans le dossier temporaire
from project_doctor.migration import feed as feedmod  # noqa: E402
assert dock.tabs.count() == 3 and dock.tabs.tabText(2) == "QGIS 4"
feedmod.cache_path = lambda v: os.path.join(tmp, "feed.xml")
dock.qgis4.fetch = lambda url: b"<plugins><pyqgis_plugin name='X' version='1'><file_name>x.1.zip</file_name></pyqgis_plugin></plugins>"
dock.qgis4.c_used.setChecked(False)
dock.qgis4.check_plugins()
print("qgis4:", dock.qgis4.plugins.topLevelItemCount(), "plugin rows;", dock.qgis4.l_plugins.text()[:120])
assert dock.qgis4.plugins.topLevelItemCount() > 0
dock.qgis4.scan_profile()
print("scripts:", dock.qgis4.l_scripts.text())
prj.clear()
shutil.rmtree(tmp, ignore_errors=True)
print("GUI OK")
app.exitQgis()
