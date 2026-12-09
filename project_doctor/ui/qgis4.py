"""Onglet QGIS 4 : plugins du poste et du projet face au flux QGIS 4, scripts à adapter."""

import os

from qgis.core import QgsApplication, QgsProject
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import (QCheckBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QTreeWidget,
                                 QTreeWidgetItem, QVBoxLayout, QWidget)

from ..i18n import tr
from ..migration import feed as feedmod
from ..migration.plugins import (CORE, LOCAL_QT6, NOT_PUBLISHED, PUBLISHED, assess, installed_plugins,
                                 plugins_used_by_project, project_xml)
from ..migration.scripts import profile_script_files, project_macros, python_files, scan_files, scan_source

STATUS_COLORS = {NOT_PUBLISHED: "#c0392b", PUBLISHED: "#3a8f5c", CORE: "#3a8f5c", LOCAL_QT6: "#d9822b"}


class Qgis4Panel(QWidget):
    def __init__(self, iface, parent=None, fetch=None):
        super().__init__(parent)
        self.iface = iface
        self.fetch = fetch or feedmod.download
        self.statuses = []
        self.issues = []
        self.origin = ""
        lay = QVBoxLayout(self)

        self.target = feedmod.target_version()
        intro = QLabel(tr('Checks whether the plugins of this computer and of this project are published for QGIS {target}, and which scripts need changes for Qt6.', target=self.target))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        row = QHBoxLayout()
        self.b_plugins = QPushButton(tr('Check plugins'))
        self.b_plugins.setToolTip(tr('Downloads the official list of plugins from plugins.qgis.org (about 5 MB) and keeps it for 7 days. Nothing is sent about your computer.'))
        self.c_refresh = QCheckBox(tr('Download the list again'))
        row.addWidget(self.b_plugins)
        row.addWidget(self.c_refresh)
        row.addStretch(1)
        lay.addLayout(row)
        self.c_used = QCheckBox(tr('Only plugins used by this project or enabled'))
        self.c_used.setChecked(True)
        lay.addWidget(self.c_used)

        self.plugins = QTreeWidget()
        self.plugins.setHeaderLabels([tr('Plugin'), tr('Project'), tr('QGIS {target}', target=self.target), tr('Note')])
        self.plugins.setRootIsDecorated(False)
        self.plugins.setWordWrap(True)
        lay.addWidget(self.plugins, 2)
        self.l_plugins = QLabel("")
        self.l_plugins.setWordWrap(True)
        lay.addWidget(self.l_plugins)

        row2 = QHBoxLayout()
        self.b_scripts = QPushButton(tr('Scan profile scripts'))
        self.b_scripts.setToolTip(tr('Processing scripts, expression functions, startup.py and the project macros.'))
        self.b_folder = QPushButton(tr('Scan a folder…'))
        row2.addWidget(self.b_scripts)
        row2.addWidget(self.b_folder)
        row2.addStretch(1)
        lay.addLayout(row2)
        self.scripts = QTreeWidget()
        self.scripts.setHeaderLabels([tr('File'), tr('Line'), tr('Change needed')])
        self.scripts.setRootIsDecorated(False)
        self.scripts.setWordWrap(True)
        lay.addWidget(self.scripts, 2)
        self.l_scripts = QLabel("")
        self.l_scripts.setWordWrap(True)
        lay.addWidget(self.l_scripts)

        self.b_plugins.clicked.connect(self.check_plugins)
        self.c_used.toggled.connect(self.show_plugins)
        self.b_scripts.clicked.connect(self.scan_profile)
        self.b_folder.clicked.connect(self.scan_folder)

    # ------------------------------------------------------------------ plugins
    def check_plugins(self):
        QgsApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            feed, origin = feedmod.load_feed(self.target, refresh=self.c_refresh.isChecked(), fetch=self.fetch)
            inst = installed_plugins()
            used = plugins_used_by_project(QgsProject.instance().fileName(), inst)
            self.statuses = assess(inst, used, feed, self.target)
        finally:
            QgsApplication.restoreOverrideCursor()
        self.origin = origin
        self.show_plugins()

    def show_plugins(self):
        self.plugins.clear()
        shown = [s for s in self.statuses if not self.c_used.isChecked() or s.used or s.enabled]
        for s in shown:
            note = "; ".join(x for x in (s.detail, tr(s.alternative) if s.alternative else "") if x)
            it = QTreeWidgetItem([f"{s.name} {s.version}".strip(), tr("used") if s.used else "",
                                  tr(s.status), note])
            it.setToolTip(0, s.id if s.enabled else tr("{id} (not enabled)", id=s.id))
            it.setToolTip(3, note)
            if s.status in STATUS_COLORS:
                it.setForeground(2, QColor(STATUS_COLORS[s.status]))
            self.plugins.addTopLevelItem(it)
        for c in range(3):
            self.plugins.resizeColumnToContents(c)
        if not self.statuses:
            return
        risky = [s for s in self.statuses if s.at_risk and (s.used or s.enabled)]
        used_risky = [s for s in risky if s.used]
        txt = (tr("{n} enabled or used plugin(s) not published for QGIS {v}", n=len(risky), v=self.target)
               + (tr(", including {n} used by this project", n=len(used_risky)) if used_risky else "") + ". "
               + tr("Source: {origin}.", origin=self.origin))
        if not QgsProject.instance().fileName():
            txt += " " + tr("Save the project to see which plugins it uses.")
        self.l_plugins.setText(txt)

    # ------------------------------------------------------------------ scripts
    def scan_profile(self):
        files = profile_script_files()
        issues = scan_files(files)
        root = project_xml(QgsProject.instance().fileName())
        macros = project_macros(root)
        if macros.strip():
            issues += scan_source(macros, "project macros")
        what = tr("{n} profile script(s)", n=len(files))
        if macros.strip():
            what += " " + tr("and the project macros")
        self.show_issues(issues, what)

    def scan_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr('Folder with Python scripts or plugins'),
                                                  QgsApplication.qgisSettingsDirPath())
        if not folder:
            return
        files = python_files(folder)
        self.show_issues(scan_files(files), tr("{n} file(s) in {folder}", n=len(files), folder=folder))

    def show_issues(self, issues, what):
        self.issues = issues
        self.scripts.clear()
        for i in issues:
            it = QTreeWidgetItem([os.path.basename(i.path), str(i.line), i.message])
            it.setToolTip(0, i.path)
            it.setToolTip(2, i.message)
            self.scripts.addTopLevelItem(it)
        for c in range(2):
            self.scripts.resizeColumnToContents(c)
        files = len({i.path for i in issues})
        self.l_scripts.setText(tr("Scanned {what}: {n} line(s) to change in {files} file(s).", what=what,
                                  n=len(issues), files=files)
                               if issues else tr("Scanned {what}: nothing to change was found.", what=what))
