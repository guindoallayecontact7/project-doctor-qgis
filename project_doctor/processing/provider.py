"""Fournisseur Processing : diagnostic et empaquetage depuis la boîte à outils, un modèle ou qgis_process."""

import os

from qgis.core import QgsProcessingProvider
from qgis.PyQt.QtGui import QIcon

from ..i18n import tr
from .algorithms import DiagnoseAlgorithm, PackageAlgorithm


class ProjectDoctorProvider(QgsProcessingProvider):
    def id(self):
        return "projectdoctor"

    def name(self):
        return "Project Doctor"

    def longName(self):  # noqa: N802
        return tr("Project Doctor: diagnose and package QGIS projects")

    def icon(self):
        return QIcon(os.path.join(os.path.dirname(os.path.dirname(__file__)), "icon.png"))

    def loadAlgorithms(self):  # noqa: N802
        self.addAlgorithm(DiagnoseAlgorithm())
        self.addAlgorithm(PackageAlgorithm())
