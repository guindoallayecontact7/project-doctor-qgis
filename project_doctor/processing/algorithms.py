"""Algorithmes Processing. Ils tournent dans le fil principal (lecture de projets, polices)."""

import os

from qgis.core import (Qgis, QgsProcessingAlgorithm, QgsProcessingException, QgsProcessingOutputFile,
                       QgsProcessingOutputNumber, QgsProcessingOutputString, QgsProcessingParameterBoolean,
                       QgsProcessingParameterFile, QgsProcessingParameterFileDestination,
                       QgsProcessingParameterFolderDestination, QgsProcessingParameterNumber, QgsProject)

from ..checks import load_all
from ..core.context import build_context
from ..core.model import Severity
from ..core.runner import run_checks
from ..i18n import tr
from ..package.packager import PackageOptions, package_project
from ..report.html import to_html, to_json

PROJECT_FILTER = "QGIS projects (*.qgz *.qgs)"


class _Base(QgsProcessingAlgorithm):
    def group(self):
        return ""

    def groupId(self):  # noqa: N802
        return ""

    def flags(self):
        return super().flags() | Qgis.ProcessingAlgorithmFlag.NoThreading

    def _project_param(self):
        self.addParameter(QgsProcessingParameterFile(
            "PROJECT", tr("Project file (leave empty for the current project)"),
            Qgis.ProcessingFileParameterBehavior.File, fileFilter=PROJECT_FILTER, optional=True))

    def _open_project(self, parameters, context, feedback):
        """Renvoie (projet, à fermer après usage)."""
        path = self.parameterAsFile(parameters, "PROJECT", context)
        if not path:
            project = context.project() or QgsProject.instance()
            return project, False
        if not os.path.isfile(path):
            raise QgsProcessingException(tr("File not found: {file}", file=path))
        project = QgsProject()
        if not project.read(path):
            raise QgsProcessingException(tr("QGIS could not read {file}: {error}", file=path, error=project.error()))
        feedback.pushInfo(tr("Project read: {file}", file=path))
        return project, True


class DiagnoseAlgorithm(_Base):
    def name(self):
        return "diagnose"

    def displayName(self):  # noqa: N802
        return tr("Diagnose project")

    def shortHelpString(self):  # noqa: N802
        return tr("Runs all Project Doctor checks on a project file or on the current project and writes an "
                  "HTML and a JSON report. Nothing is repaired. With « Fail if problems must be fixed », the "
                  "algorithm ends in error when a blocking problem is found, which is useful in scripts.")

    def createInstance(self):  # noqa: N802
        return DiagnoseAlgorithm()

    def initAlgorithm(self, config=None):  # noqa: N802
        self._project_param()
        self.addParameter(QgsProcessingParameterNumber(
            "GEOMETRY_LIMIT", tr("Features checked per layer for invalid geometries (0: skip)"),
            Qgis.ProcessingNumberParameterType.Integer, 5000, minValue=0))
        self.addParameter(QgsProcessingParameterBoolean("FAIL_ON_BLOCKING", tr("Fail if problems must be fixed"), False))
        self.addParameter(QgsProcessingParameterFileDestination("OUTPUT_HTML", tr("HTML report"), "HTML (*.html)",
                                                                optional=True, createByDefault=True))
        self.addParameter(QgsProcessingParameterFileDestination("OUTPUT_JSON", tr("JSON report"), "JSON (*.json)",
                                                                optional=True, createByDefault=False))
        self.addOutput(QgsProcessingOutputNumber("BLOCKING", tr("Problems to fix")))
        self.addOutput(QgsProcessingOutputNumber("WARNINGS", tr("Warnings")))
        self.addOutput(QgsProcessingOutputNumber("INFO", tr("Information")))

    def processAlgorithm(self, parameters, context, feedback):  # noqa: N802
        load_all()
        project, opened = self._open_project(parameters, context, feedback)
        try:
            limit = self.parameterAsInt(parameters, "GEOMETRY_LIMIT", context)
            rep = run_checks(build_context(project, geometry_limit=limit),
                             log=lambda m: feedback.reportError(m, False))
            names = {lid: lyr.name() for lid, lyr in project.mapLayers().items()}
        finally:
            if opened:
                project.clear()
        for f in rep.sorted_findings():
            feedback.pushInfo(f"[{f.code}] {f.severity.label}: {f.title}")
        results = {"BLOCKING": rep.count(Severity.BLOCKING), "WARNINGS": rep.count(Severity.WARNING),
                   "INFO": rep.count(Severity.INFO)}
        html_path = self.parameterAsFileOutput(parameters, "OUTPUT_HTML", context)
        if html_path:
            with open(html_path, "w", encoding="utf-8") as fh:
                fh.write(to_html(rep, names))
            results["OUTPUT_HTML"] = html_path
        json_path = self.parameterAsFileOutput(parameters, "OUTPUT_JSON", context)
        if json_path:
            with open(json_path, "w", encoding="utf-8") as fh:
                fh.write(to_json(rep))
            results["OUTPUT_JSON"] = json_path
        if self.parameterAsBool(parameters, "FAIL_ON_BLOCKING", context) and results["BLOCKING"]:
            raise QgsProcessingException(tr("{n} problem(s) must be fixed.", n=results["BLOCKING"]))
        return results


class PackageAlgorithm(_Base):
    def name(self):
        return "package"

    def displayName(self):  # noqa: N802
        return tr("Package project for sharing")

    def shortHelpString(self):  # noqa: N802
        return tr("Copies a saved project with its data, SVG and images into a folder (or a ZIP file in that "
                  "folder), writes a README and checks that the packaged project opens. The original project "
                  "is not changed.")

    def createInstance(self):  # noqa: N802
        return PackageAlgorithm()

    def initAlgorithm(self, config=None):  # noqa: N802
        self._project_param()
        self.addParameter(QgsProcessingParameterBoolean("AS_ZIP", tr("Create a ZIP file"), False))
        self.addParameter(QgsProcessingParameterBoolean("SINGLE_GPKG", tr("Convert vector layers into a single GeoPackage"), False))
        self.addParameter(QgsProcessingParameterBoolean("INCLUDE_ASSETS", tr("Include SVG and images"), True))
        self.addParameter(QgsProcessingParameterBoolean("STRIP_PASSWORDS", tr("Remove database passwords"), True))
        self.addParameter(QgsProcessingParameterFolderDestination("OUTPUT", tr("Destination folder")))
        self.addOutput(QgsProcessingOutputString("PACKAGE", tr("Package")))
        self.addOutput(QgsProcessingOutputNumber("BLOCKING", tr("Problems to fix in the package")))
        self.addOutput(QgsProcessingOutputFile("README", tr("README file")))

    def processAlgorithm(self, parameters, context, feedback):  # noqa: N802
        load_all()
        project, opened = self._open_project(parameters, context, feedback)
        try:
            folder = self.parameterAsString(parameters, "OUTPUT", context)
            os.makedirs(folder, exist_ok=True)
            as_zip = self.parameterAsBool(parameters, "AS_ZIP", context)
            base = os.path.splitext(os.path.basename(project.fileName()))[0] or "project"
            dest = os.path.join(folder, base + ".zip") if as_zip else folder
            opts = PackageOptions(dest, as_zip=as_zip,
                                  single_gpkg=self.parameterAsBool(parameters, "SINGLE_GPKG", context),
                                  include_assets=self.parameterAsBool(parameters, "INCLUDE_ASSETS", context),
                                  strip_passwords=self.parameterAsBool(parameters, "STRIP_PASSWORDS", context))
            res = package_project(opts, project, progress=feedback.pushInfo)
        finally:
            if opened:
                project.clear()
        if not res.ok:
            raise QgsProcessingException(res.message)
        for w in res.warnings:
            feedback.reportError(w, False)
        feedback.pushInfo(res.message)
        readme = "" if as_zip else os.path.join(res.path, "README.txt")
        return {"PACKAGE": res.path, "BLOCKING": res.blocking, "README": readme, "OUTPUT": folder}
