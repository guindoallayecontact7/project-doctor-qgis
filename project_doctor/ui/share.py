"""Onglet Partager : crée un dossier ou un ZIP qui s'ouvre sur un autre poste."""

import html
import os

from qgis.core import Qgis, QgsApplication, QgsMessageLog, QgsProject
from qgis.PyQt.QtCore import Qt, QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.PyQt.QtWidgets import (QButtonGroup, QCheckBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
                                 QPushButton, QRadioButton, QVBoxLayout, QWidget)

from ..core.context import build_context
from ..core.model import Severity
from ..core.runner import run_checks
from ..i18n import tr
from ..package.packager import PackageOptions, package_project

TAG = "Project Doctor"


class SharePanel(QWidget):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.last_path = ""
        lay = QVBoxLayout(self)

        intro = QLabel(tr('Copy the project with its data, SVG and images into a folder or a ZIP file that opens on another computer. The open project is not changed.'))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        row = QHBoxLayout()
        self.r_folder = QRadioButton(tr('Folder'))
        self.r_zip = QRadioButton(tr('ZIP archive'))
        self.r_folder.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.r_folder)
        grp.addButton(self.r_zip)
        row.addWidget(self.r_folder)
        row.addWidget(self.r_zip)
        row.addStretch(1)
        lay.addLayout(row)

        self.c_gpkg = QCheckBox(tr('Convert vector layers into a single GeoPackage'))
        self.c_assets = QCheckBox(tr('Include SVG and images used by styles and layouts'))
        self.c_assets.setChecked(True)
        self.c_pwd = QCheckBox(tr('Remove database passwords'))
        self.c_pwd.setChecked(True)
        self.c_gpkg.setToolTip(tr('Rasters are copied as they are. Temporary layers are always saved to a GeoPackage.'))
        for c in (self.c_gpkg, self.c_assets, self.c_pwd):
            lay.addWidget(c)

        self.b_make = QPushButton(tr('Create package…'))
        lay.addWidget(self.b_make)

        self.result = QLabel("")
        self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.result)
        self.b_show = QPushButton(tr('Show package'))
        self.b_show.setVisible(False)
        lay.addWidget(self.b_show)
        lay.addStretch(1)

        self.b_make.clicked.connect(self.make_package)
        self.b_show.clicked.connect(self.show_package)

    # ------------------------------------------------------------------ étapes
    def _ready(self, project) -> bool:
        if not project.fileName():
            QMessageBox.information(self, TAG, tr('Save the project first: the package is made from the saved file.'))
            return False
        if project.isDirty():
            r = QMessageBox.question(self, TAG, tr('The project has unsaved changes. Save it now?'))
            if r != QMessageBox.StandardButton.Yes:
                return False
            if not project.write():
                QMessageBox.warning(self, TAG, tr('The project could not be saved: {error}', error=project.error()))
                return False
        rep = run_checks(build_context(project))
        blocking = [f for f in rep.findings if f.severity == Severity.BLOCKING]
        if blocking:
            r = QMessageBox.question(self, TAG, tr("{n} problem(s) must be fixed for the project to open correctly "
                                                   "elsewhere:", n=len(blocking)) + "\n\n" +
                                     "\n".join(f"• {f.title}" for f in blocking[:8]) + "\n\n" +
                                     tr("Create the package anyway?"))
            if r != QMessageBox.StandardButton.Yes:
                return False
        return True

    def _destination(self, project):
        base = os.path.splitext(os.path.basename(project.fileName()))[0]
        start = os.path.dirname(os.path.dirname(project.fileName()))
        if self.r_zip.isChecked():
            path, _ = QFileDialog.getSaveFileName(self, tr('Save package as'), os.path.join(start, base + ".zip"), "ZIP (*.zip)")
            if path and not path.lower().endswith(".zip"):
                path += ".zip"
            return path
        return QFileDialog.getExistingDirectory(self, tr('Folder where the package folder will be created'), start)

    def make_package(self):
        project = QgsProject.instance()
        if not self._ready(project):
            return
        dest = self._destination(project)
        if not dest:
            return
        opts = PackageOptions(dest, as_zip=self.r_zip.isChecked(), single_gpkg=self.c_gpkg.isChecked(),
                              include_assets=self.c_assets.isChecked(), strip_passwords=self.c_pwd.isChecked())
        QgsApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            res = package_project(opts, project, progress=self._progress)
        except Exception as e:  # le panneau doit rester utilisable
            QgsMessageLog.logMessage(f"package: {type(e).__name__}: {e}", TAG, Qgis.MessageLevel.Critical)
            res = None
            self.result.setText(tr('The package could not be created: {error}', error=html.escape(str(e))))
        finally:
            QgsApplication.restoreOverrideCursor()
        if res is not None:
            self.show_result(res)

    def _progress(self, msg):
        self.result.setText(msg)
        QgsApplication.processEvents()

    def show_result(self, res):
        if not res.ok:
            self.result.setText(html.escape(res.message))
            self.b_show.setVisible(False)
            return
        QgsMessageLog.logMessage(res.message, TAG, Qgis.MessageLevel.Success)
        self.last_path = res.path
        parts = [html.escape(res.message)]
        if res.report is not None:
            b, w = res.report.count(Severity.BLOCKING), res.report.count(Severity.WARNING)
            parts.append(tr('Check of the package: {b} problem(s) to fix, {w} warning(s).', b=b, w=w))
        if res.warnings:
            parts.append(tr("Warnings:") + "<br>" + "<br>".join("• " + html.escape(x) for x in res.warnings[:10]))
        parts.append(tr('A README.txt in the package lists the layers, their original sources and the fonts used.'))
        self.result.setText("<br><br>".join(parts))
        self.b_show.setVisible(True)
        level = Qgis.MessageLevel.Success if not res.invalid_layers else Qgis.MessageLevel.Warning
        self.iface.messageBar().pushMessage(TAG, tr('Package created: {path}', path=res.path), level, 8)

    def show_package(self):
        if not self.last_path:
            return
        folder = self.last_path if os.path.isdir(self.last_path) else os.path.dirname(self.last_path)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
