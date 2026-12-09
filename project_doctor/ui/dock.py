"""Panneau ancrable : onglets Diagnostic (synthèse, résultats, réparations, rapport), Partager et QGIS 4."""

import os

from qgis.core import Qgis, QgsApplication, QgsMessageLog, QgsProject
from qgis.PyQt.QtCore import Qt, QUrl
from qgis.PyQt.QtGui import QColor, QDesktopServices
from qgis.PyQt.QtWidgets import (QDockWidget, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                                 QMessageBox, QPushButton, QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from ..core.context import build_context
from ..core.model import Severity
from ..core.registry import THEMES
from ..core.runner import run_checks
from ..i18n import tr
from ..report.html import to_html
from .qgis4 import Qgis4Panel
from .share import SharePanel

TAG = "Project Doctor"
COLORS = {Severity.BLOCKING: "#c0392b", Severity.WARNING: "#d9822b", Severity.INFO: "#2a6f97"}
ROLE_FINDING = Qt.ItemDataRole.UserRole + 1


def _log(msg, level=Qgis.MessageLevel.Info):
    QgsMessageLog.logMessage(msg, TAG, level)


class Tile(QFrame):
    def __init__(self, label, color):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        lay = QVBoxLayout(self)
        self.n = QLabel("–")
        self.n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.n.setStyleSheet(f"font-size:20px;font-weight:600;color:{color}")
        txt = QLabel(label)
        txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.n)
        lay.addWidget(txt)

    def set(self, value):
        self.n.setText(str(value))


class DoctorDock(QDockWidget):
    def __init__(self, iface, parent=None):
        super().__init__("Project Doctor", parent)
        self.iface = iface
        self.report = None
        self.undo_stack = []          # (libellé, fonction d'annulation), la plus récente en dernier
        self.setObjectName("ProjectDoctorDock")
        w = QWidget()
        lay = QVBoxLayout(w)

        tiles = QHBoxLayout()
        self.t_block = Tile(tr('must fix'), COLORS[Severity.BLOCKING])
        self.t_warn = Tile(tr('warnings'), COLORS[Severity.WARNING])
        self.t_ok = Tile(tr('checks passed'), "#3a8f5c")
        for t in (self.t_block, self.t_warn, self.t_ok):
            tiles.addWidget(t)
        lay.addLayout(tiles)

        bar = QHBoxLayout()
        self.b_run = QPushButton(tr('Analyse project'))
        self.b_run.setDefault(True)
        self.b_all = QPushButton(tr('Repair all safe items'))
        self.b_report = QPushButton(tr('Report…'))
        self.b_undo = QPushButton(tr('Undo last repair'))
        for b in (self.b_run, self.b_all, self.b_report):
            bar.addWidget(b)
        lay.addLayout(bar)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(2)
        self.tree.setWordWrap(True)
        # le texte du constat prend la place libre, la colonne des boutons garde sa largeur utile
        head = self.tree.header()
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.tree, 1)

        self.status = QLabel(tr('A backup copy of the project file is made before each repair.'))
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#5f6b76")
        foot = QHBoxLayout()
        foot.addWidget(self.status, 1)
        foot.addWidget(self.b_undo)
        lay.addLayout(foot)
        self.tabs = QTabWidget()
        self.tabs.addTab(w, tr('Diagnosis'))
        self.share = SharePanel(iface)
        self.tabs.addTab(self.share, tr('Share'))
        self.qgis4 = Qgis4Panel(iface)
        self.tabs.addTab(self.qgis4, tr('QGIS 4'))
        self.setWidget(self.tabs)

        self.b_run.clicked.connect(self.analyse)
        self.b_all.clicked.connect(self.repair_all)
        self.b_report.clicked.connect(self.save_report)
        self.tree.itemDoubleClicked.connect(self.select_layers)
        self.b_undo.clicked.connect(self.undo_last)
        self.b_undo.setEnabled(False)
        self.b_all.setEnabled(False)
        self.b_report.setEnabled(False)

    # ------------------------------------------------------------------ analyse
    def analyse(self):
        QgsApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ctx = build_context(QgsProject.instance())
            self.report = run_checks(ctx, log=lambda m: _log(m, Qgis.MessageLevel.Warning))
        finally:
            QgsApplication.restoreOverrideCursor()
        self.show_report()

    def show_report(self):
        rep = self.report
        self.t_block.set(rep.count(Severity.BLOCKING))
        self.t_warn.set(rep.count(Severity.WARNING))
        self.t_ok.set(rep.passed)
        self.tree.clear()
        groups = {}
        for f in rep.sorted_findings():
            g = groups.get(f.theme)
            if g is None:
                g = QTreeWidgetItem([tr(THEMES.get(f.theme, f.theme)).upper()])
                g.setFirstColumnSpanned(True)
                self.tree.addTopLevelItem(g)
                g.setExpanded(True)
                groups[f.theme] = g
            it = QTreeWidgetItem([f"● {f.title}\n{f.detail}"])
            it.setForeground(0, QColor("#1f2a33"))
            it.setToolTip(0, f"{f.code} · {f.severity.label}\n{f.detail}")
            it.setData(0, ROLE_FINDING, f)
            g.addChild(it)
            it.setData(0, Qt.ItemDataRole.DecorationRole, QColor(COLORS[f.severity]))
            if f.fix:
                btn = QPushButton(f.fix.label)
                btn.clicked.connect(lambda _=False, fd=f: self.apply_fix(fd))
                self.tree.setItemWidget(it, 1, btn)
        if rep.checks_failed:
            self.status.setText(tr('{n} check(s) could not run; see the Project Doctor log.', n=len(rep.checks_failed)))
        elif not rep.findings:
            self.status.setText(tr('No problem found.'))
        self.b_all.setEnabled(any(f.fix and f.fix.safe_for_batch and (f.fix.choice is None or f.fix.choice.default)
                                  for f in rep.findings))
        self.b_report.setEnabled(True)

    # ------------------------------------------------------------------ réparations
    def ask_choice(self, finding):
        """Demande la valeur d'une réparation. Renvoie None si l'utilisateur annule."""
        ch = finding.fix.choice
        if ch.kind == "file":
            start = os.path.dirname(QgsProject.instance().fileName())
            path, _ = QFileDialog.getOpenFileName(self, ch.prompt, start, ch.file_filter or tr("All files (*)"))
            return path or None
        if ch.kind == "font":
            from qgis.PyQt.QtGui import QFontDatabase
            try:
                items = sorted(QFontDatabase.families(), key=str.lower)
            except TypeError:
                items = sorted(QFontDatabase().families(), key=str.lower)
        else:
            items = list(ch.options)
        if not items:
            return None
        current = items.index(ch.default) if ch.default in items else 0
        value, ok = QInputDialog.getItem(self, "Project Doctor", ch.prompt, items, current, False)
        return value if ok and value else None

    def apply_fix(self, finding, confirm=True, value=None):
        fix = finding.fix
        if fix.choice is not None:
            if confirm:
                value = self.ask_choice(finding)
            if not value:
                return None
        elif confirm and fix.needs_confirmation:
            r = QMessageBox.question(self, "Project Doctor", f"{fix.label}?\n\n{finding.title}\n{finding.detail}")
            if r != QMessageBox.StandardButton.Yes:
                return None
        try:
            res = fix.apply(value) if fix.choice is not None else fix.apply()
        except Exception as e:  # une réparation en erreur ne doit pas fermer le panneau
            _log(f"{finding.code}: {type(e).__name__}: {e}", Qgis.MessageLevel.Critical)
            self.iface.messageBar().pushMessage(TAG, tr('Repair failed: {e}', e=e), Qgis.MessageLevel.Critical, 8)
            return None
        level = Qgis.MessageLevel.Success if res.ok else Qgis.MessageLevel.Warning
        _log(res.message, level)
        self.iface.messageBar().pushMessage(TAG, res.message, level, 8)
        if res.ok and res.undo is not None:
            self.undo_stack.append((f"{fix.label}: {finding.title}", res.undo))
            self.b_undo.setEnabled(True)
        if confirm:
            self.analyse()
        return res

    def repair_all(self):
        todo = [f for f in self.report.findings if f.fix and f.fix.safe_for_batch
                and (f.fix.choice is None or f.fix.choice.default)]
        if not todo:
            return
        r = QMessageBox.question(self, "Project Doctor", tr("Apply {n} repair(s)?", n=len(todo)) + "\n\n" +
                                 "\n".join(f"• {f.fix.label}: {f.title}" for f in todo))
        if r != QMessageBox.StandardButton.Yes:
            return
        for f in todo:
            self.apply_fix(f, confirm=False, value=f.fix.choice.default if f.fix.choice else None)
        self.analyse()

    def undo_last(self):
        if not self.undo_stack:
            return
        label, undo = self.undo_stack[-1]
        r = QMessageBox.question(self, "Project Doctor", tr("Undo this repair?") + "\n\n" + label)
        if r != QMessageBox.StandardButton.Yes:
            return
        self.undo_stack.pop()
        try:
            res = undo()
        except Exception as e:
            _log(f"undo: {type(e).__name__}: {e}", Qgis.MessageLevel.Critical)
            self.iface.messageBar().pushMessage(TAG, tr('Undo failed: {e}', e=e), Qgis.MessageLevel.Critical, 8)
            res = None
        if res is not None:
            self.iface.messageBar().pushMessage(TAG, res.message, Qgis.MessageLevel.Info, 6)
        self.b_undo.setEnabled(bool(self.undo_stack))
        self.analyse()

    # ------------------------------------------------------------------ divers
    def select_layers(self, item, _col):
        f = item.data(0, ROLE_FINDING)
        if not f or not f.objects:
            return
        layer = QgsProject.instance().mapLayer(f.objects[0])
        if layer is not None:
            self.iface.layerTreeView().setCurrentLayer(layer)

    def save_report(self):
        if not self.report:
            return
        start = os.path.splitext(self.report.project_path)[0] + "_project_doctor.html" if self.report.project_path else ""
        path, _ = QFileDialog.getSaveFileName(self, tr('Save report'), start, "HTML (*.html)")
        if not path:
            return
        names = {lid: lyr.name() for lid, lyr in QgsProject.instance().mapLayers().items()}
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(to_html(self.report, names))
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
