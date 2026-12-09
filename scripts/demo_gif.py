"""Fabrique docs/demo.gif : le vrai panneau Project Doctor sur un projet de démonstration cassé exprès.

Lancer avec le Python de QGIS :  python-qgis-ltr.bat scripts\\demo_gif.py
Le projet de démonstration est créé dans C:\\QGIS_demo (supprimé à la fin) pour que les chemins
affichés restent courts et neutres.
"""
import os
import shutil
import sys

os.environ.setdefault("PROJECT_DOCTOR_LANG", "en")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from qgis.core import (Qgis, QgsApplication, QgsFeature, QgsGeometry, QgsPointXY, QgsProject,  # noqa: E402
                       QgsRectangle, QgsVectorFileWriter, QgsVectorLayer, QgsCoordinateTransformContext,
                       QgsSymbol, QgsSingleSymbolRenderer)
from qgis.PyQt.QtCore import QPoint, Qt  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QMainWindow, QMessageBox, QSplitter, QVBoxLayout, QWidget  # noqa: E402

app = QgsApplication([], True)
app.initQgis()
from qgis.PyQt.QtGui import QFont  # noqa: E402
app.setFont(QFont("Segoe UI", 9))
from qgis.gui import QgsLayerTreeView, QgsMapCanvas, QgsMessageBar  # noqa: E402
from qgis.core import QgsLayerTreeModel  # noqa: E402
from project_doctor.checks import load_all  # noqa: E402
from project_doctor.ui.dock import DoctorDock  # noqa: E402

DEMO = r"C:\QGIS_demo"
OUT = os.path.join(ROOT, "docs", "demo.gif")
FRAMES = os.path.join(ROOT, "docs", "_frames")
WORLD = os.path.join(os.path.dirname(QgsApplication.pkgDataPath()), "qgis-ltr", "resources", "data", "world_map.gpkg")
if not os.path.exists(WORLD):
    WORLD = os.path.join(QgsApplication.pkgDataPath(), "resources", "data", "world_map.gpkg")

load_all()
shutil.rmtree(DEMO, ignore_errors=True)
prj_dir = os.path.join(DEMO, "Mali_survey")
os.makedirs(os.path.join(prj_dir, "data"))
os.makedirs(os.path.join(DEMO, "Downloads"))
os.makedirs(os.path.join(DEMO, "old_scripts"))


def save(layer, path):
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName = "GPKG"
    err = QgsVectorFileWriter.writeAsVectorFormatV3(layer, path, QgsCoordinateTransformContext(), o)
    assert err[0] == QgsVectorFileWriter.WriterError.NoError, err


def mem(kind, name, geoms):
    lay = QgsVectorLayer(f"{kind}?crs=EPSG:4326&field=name:string", name, "memory")
    feats = []
    for i, g in enumerate(geoms):
        f = QgsFeature(lay.fields())
        f.setGeometry(g)
        f.setAttributes([f"{name} {i + 1}"])
        feats.append(f)
    lay.dataProvider().addFeatures(feats)
    return lay


def style(layer, color, width=None, size=None, outline=None):
    sym = QgsSymbol.defaultSymbol(layer.geometryType())
    sym.setColor(QColor(color))
    if width:
        sym.symbolLayer(0).setWidth(width)
    if size:
        sym.setSize(size)
    if outline:
        sym.symbolLayer(0).setStrokeColor(QColor(outline))
    layer.setRenderer(QgsSingleSymbolRenderer(sym))


# --- données
countries_path = os.path.join(prj_dir, "data", "countries.gpkg")
shutil.copy(WORLD, countries_path)
roads = mem("LineString", "roads", [
    QgsGeometry.fromPolylineXY([QgsPointXY(-8.0, 12.65), QgsPointXY(-6.0, 13.4), QgsPointXY(-4.2, 14.5), QgsPointXY(-3.0, 16.8)]),
    QgsGeometry.fromPolylineXY([QgsPointXY(-8.0, 12.65), QgsPointXY(-9.5, 13.9), QgsPointXY(-11.4, 14.45)]),
    QgsGeometry.fromPolylineXY([QgsPointXY(-4.2, 14.5), QgsPointXY(-1.6, 15.3), QgsPointXY(0.05, 16.27)]),
])
roads_path = os.path.join(prj_dir, "data", "roads.gpkg")
save(roads, roads_path)
villages = mem("Point", "villages", [QgsGeometry.fromPointXY(QgsPointXY(x, y)) for x, y in
                                     [(-7.2, 12.9), (-5.5, 13.1), (-6.4, 11.4), (-3.9, 13.6), (-8.9, 12.3), (-4.8, 12.1)]])
villages_path = os.path.join(DEMO, "Downloads", "villages.gpkg")
save(villages, villages_path)

prj = QgsProject.instance()
prj.clear()
prj.setCrs(prj.crs().fromEpsgId(4326))
prj.setEllipsoid("EPSG:7030")
c = QgsVectorLayer(f"{countries_path}|layername=countries", "countries", "ogr")
assert c.isValid(), WORLD
style(c, "#efe9dc", outline="#9a9a9a")
r = QgsVectorLayer(f"{roads_path}|layername=roads", "roads", "ogr")
style(r, "#c0392b", width=0.8)
v = QgsVectorLayer(f"{villages_path}|layername=villages", "villages", "ogr")
style(v, "#2c3e50", size=2.6)
for lay in (c, r, v):
    prj.addMapLayer(lay)
prj.setFilePathStorage(Qgis.FilePathType.Absolute)
prj_file = os.path.join(prj_dir, "Mali_survey.qgz")
assert prj.write(prj_file)

# la couche des routes a été rangée ailleurs depuis : le projet ne la trouve plus
os.makedirs(os.path.join(prj_dir, "archive"))
del r
prj.clear()
shutil.move(roads_path, os.path.join(prj_dir, "archive", "roads.gpkg"))
prj.read(prj_file)
survey = mem("Point", "survey_points", [QgsGeometry.fromPointXY(QgsPointXY(x, y)) for x, y in
                                       [(-7.6, 12.4), (-6.9, 12.0), (-5.9, 12.6), (-7.1, 13.3)]])
style(survey, "#e67e22", size=3.2)
prj.addMapLayer(survey)
prj.write()

# un vieux script Qt5 pour l'onglet QGIS 4
with open(os.path.join(DEMO, "old_scripts", "export_maps.py"), "w", encoding="utf-8") as fh:
    fh.write("from PyQt5.QtCore import Qt, QVariant\nfrom qgis.core import QgsField\n"
             "f = QgsField('pop', QVariant.Int)\nalign = Qt.AlignLeft\ndlg.exec_()\n")

# --- fenêtre façon QGIS
win = QMainWindow()
win.setWindowTitle("QGIS")
split = QSplitter()
tree = QgsLayerTreeView()
model = QgsLayerTreeModel(prj.layerTreeRoot())
tree.setModel(model)
tree.expandAll()
print("tree rows:", model.rowCount())
center = QWidget()
cl = QVBoxLayout(center)
cl.setContentsMargins(0, 0, 0, 0)
bar = QgsMessageBar()
canvas = QgsMapCanvas()
canvas.setCanvasColor(QColor("#cfe3f0"))
canvas.setDestinationCrs(prj.crs())
cl.addWidget(bar)
cl.addWidget(canvas, 1)


class Iface:
    def messageBar(self):  # noqa: N802
        return bar

    def layerTreeView(self):  # noqa: N802
        return tree


dock = DoctorDock(Iface())
split.addWidget(tree)
split.addWidget(center)
split.addWidget(dock)
split.setSizes([210, 560, 500])
win.setCentralWidget(split)
win.resize(1270, 720)
win.show()


def refresh_map():
    canvas.setLayers([lay for lay in prj.mapLayers().values() if lay.isValid()][::-1])
    canvas.setExtent(QgsRectangle(-10.8, 10.3, -1.2, 17.6))
    canvas.refreshAllLayers()
    for _ in range(200):
        app.processEvents()
        if not canvas.isDrawing():
            break
        canvas.waitWhileRendering()
    for _ in range(20):
        app.processEvents()


shutil.rmtree(FRAMES, ignore_errors=True)
os.makedirs(FRAMES)
frames = []


def shot(caption, ms, button=None):
    refresh_map()
    img = win.grab()
    path = os.path.join(FRAMES, f"{len(frames):02d}.png")
    img.save(path)
    box = None
    if button is not None:
        p = button.mapTo(win, QPoint(0, 0))
        box = (p.x(), p.y(), p.x() + button.width(), p.y() + button.height())
    frames.append((path, caption, ms, box))


QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
QMessageBox.information = staticmethod(lambda *a, **k: None)

shot("A QGIS project that will not open cleanly on another computer", 2600)
shot("1. Analyse the project", 900, dock.b_run)
dock.analyse()
print("findings:", [(f.code, f.severity.name, bool(f.fix), f.fix and f.fix.safe_for_batch) for f in dock.report.findings])
shot("1. 24 checks: what must be fixed, what to watch", 4000)
shot("2. Repair all safe items", 900, dock.b_all)
dock.repair_all()
bar.clearWidgets()
prj.write()          # l'utilisateur enregistre le projet réparé
dock.analyse()
print("after:", [(f.code, f.severity.name) for f in dock.report.findings])
shot("2. Repairs in one click, with a backup and undo", 4000, dock.b_undo)
dock.tabs.setCurrentIndex(1)
shot("3. Package the project to share it", 1300, dock.share.b_make)
os.makedirs(os.path.join(DEMO, "To_send"))
dock.share._destination = lambda _p: os.path.join(DEMO, "To_send")
bar.clearWidgets()
dock.share.make_package()
bar.clearWidgets()
shot("3. A package that opens on another computer, checked after it is made", 4200)
dock.tabs.setCurrentIndex(2)
bar.clearWidgets()
from project_doctor.migration.scripts import python_files, scan_files  # noqa: E402
files = python_files(os.path.join(DEMO, "old_scripts"))
dock.qgis4.show_issues(scan_files(files), f"{len(files)} file(s) in {os.path.join(DEMO, 'old_scripts')}")
shot("4. Get ready for QGIS 4: the script lines Qt6 no longer accepts", 4600)

win.close()
prj.clear()
app.exitQgis()

# --- assemblage : bandeau de sous-titres anglais sous chaque image, cadre orange sur le bouton cliqué
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
WIDTH, BAND = 960, 54
font = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "segoeuib.ttf"), 20)
images, durations = [], []
for path, caption, ms, box in frames:
    im = Image.open(path).convert("RGB")
    if box:
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = box
        d.rounded_rectangle((x0 - 4, y0 - 4, x1 + 4, y1 + 4), radius=6, outline="#f39c12", width=4)
    scale = WIDTH / im.width
    im = im.resize((WIDTH, round(im.height * scale)), Image.LANCZOS)
    out = Image.new("RGB", (WIDTH, im.height + BAND), "#1f2a33")
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    w = d.textlength(caption, font=font)
    d.text(((WIDTH - w) / 2, im.height + (BAND - 26) / 2), caption, font=font, fill="white")
    images.append(out.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    durations.append(ms)
images[0].save(OUT, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=True)
shutil.rmtree(FRAMES, ignore_errors=True)
shutil.rmtree(DEMO, ignore_errors=True)
print("gif:", OUT, os.path.getsize(OUT) // 1024, "Ko,", len(images), "images,", sum(durations) / 1000, "s")
