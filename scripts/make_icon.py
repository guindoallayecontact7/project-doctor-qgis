"""Dessine l'icône (feuille de projet et ligne de pouls). Lancer avec le Python de QGIS."""
import os
import sys

from qgis.PyQt.QtCore import QPointF, QRectF, Qt
from qgis.PyQt.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath, QPen

app = QGuiApplication.instance() or QGuiApplication(sys.argv)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "project_doctor", "icon.png")
S = 128
img = QImage(S, S, QImage.Format.Format_ARGB32)
img.fill(Qt.GlobalColor.transparent)
p = QPainter(img)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QColor("#2a6f97"))
p.drawRoundedRect(QRectF(14, 6, 100, 116), 14, 14)
p.setBrush(QColor("#ffffff"))
p.drawRoundedRect(QRectF(26, 20, 76, 88), 6, 6)
pen = QPen(QColor("#3a8f5c"), 9)
pen.setCapStyle(Qt.PenCapStyle.RoundCap)
pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
p.setPen(pen)
path = QPainterPath(QPointF(32, 68))
for x, y in [(48, 68), (56, 46), (66, 88), (76, 58), (82, 68), (96, 68)]:
    path.lineTo(QPointF(x, y))
p.drawPath(path)
p.end()
img.save(OUT)
print(OUT)
