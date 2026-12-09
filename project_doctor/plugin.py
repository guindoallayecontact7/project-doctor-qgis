"""Point d'entrée QGIS : action de barre d'outils et panneau."""

import os

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .checks import load_all
from .i18n import tr

HERE = os.path.dirname(__file__)


class ProjectDoctorPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dock = None
        self.provider = None
        load_all()

    def initProcessing(self):  # noqa: N802 (nom imposé par QGIS)
        if self.provider is not None:          # QGIS l'appelle aussi seul (qgis_process)
            return
        from qgis.core import QgsApplication
        from .processing.provider import ProjectDoctorProvider
        self.provider = ProjectDoctorProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):  # noqa: N802 (nom imposé par QGIS)
        self.initProcessing()
        self.action = QAction(QIcon(os.path.join(HERE, "icon.png")), "Project Doctor", self.iface.mainWindow())
        self.action.setToolTip(tr("Check the project for missing data, fonts, symbols and paths"))
        self.action.setCheckable(True)
        self.action.triggered.connect(self.toggle)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("Project Doctor", self.action)

    def unload(self):
        if self.provider is not None:
            from qgis.core import QgsApplication
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None
        if self.dock is not None:
            self.iface.removeDockWidget(self.dock)
            self.dock.deleteLater()
            self.dock = None
        if self.action is not None:
            self.iface.removePluginMenu("Project Doctor", self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action = None

    def toggle(self, checked):
        if self.dock is None:
            from .ui.dock import DoctorDock
            self.dock = DoctorDock(self.iface, self.iface.mainWindow())
            self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)
            self.dock.visibilityChanged.connect(self.action.setChecked)
        self.dock.setVisible(checked)
        if checked and self.dock.report is None:
            self.dock.analyse()
