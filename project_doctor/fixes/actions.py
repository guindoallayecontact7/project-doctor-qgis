"""Réparations appliquées au projet ouvert. Chacune fait d'abord une copie de sauvegarde."""

import os
import re

from qgis.core import (Qgis, QgsDataProvider, QgsProject, QgsVectorFileWriter, QgsVectorLayer)

from ..core.backup import backup_project
from ..core.model import FixResult
from ..i18n import tr
from .relink import relink_layer


def _with_backup(project: QgsProject, func) -> FixResult:
    saved = backup_project(project.fileName())
    res = func()
    if saved and res.ok:
        res.message += " " + tr("Backup: {file}", file=saved)
    return res


def _set_source(layer, source: str, provider: str):
    layer.setDataSource(source, layer.name(), provider, QgsDataProvider.ProviderOptions())
    layer.triggerRepaint()


def relink(layer_id: str, old_path: str, new_path: str, project: QgsProject = None) -> FixResult:
    """Fait pointer la couche vers ``new_path``. Si QGIS ne peut pas l'ouvrir, l'ancienne source est remise."""
    project = project or QgsProject.instance()

    def do():
        layer = project.mapLayer(layer_id)
        if layer is None:
            return FixResult(False, tr("The layer is no longer in the project."))
        if not new_path or not os.path.isfile(new_path):
            return FixResult(False, tr("File not found: {file}", file=new_path))
        old_source, provider = layer.source(), layer.providerType()
        if relink_layer(layer, new_path, old_path):
            project.setDirty(True)

            def undo():
                _set_source(layer, old_source, provider)
                project.setDirty(True)
                return FixResult(True, tr("« {name} » points again to {path}.", name=layer.name(), path=old_path))
            return FixResult(True, tr("« {name} » now reads {path}. Save the project to keep it.", name=layer.name(), path=new_path),
                             undo=undo)
        _set_source(layer, old_source, provider)
        return FixResult(False, tr("QGIS could not open {path} as « {name} » (different format or layer name?).",
                                   path=new_path, name=layer.name()))
    return _with_backup(project, do)


def relink_folder(old_dir: str, new_dir: str, project: QgsProject = None) -> FixResult:
    """Relie d'un coup toutes les couches cassées dont le fichier se trouvait dans ``old_dir`` et dont un
    fichier de même nom existe dans ``new_dir``."""
    project = project or QgsProject.instance()
    from ..core.context import _layer_path

    def do():
        done, undos = [], []
        for layer in project.mapLayers().values():
            path = _layer_path(layer)
            if layer.isValid() or not path or os.path.normcase(os.path.dirname(path)) != os.path.normcase(old_dir):
                continue
            cand = os.path.join(new_dir, os.path.basename(path))
            if not os.path.isfile(cand):
                continue
            old_source, provider = layer.source(), layer.providerType()
            if relink_layer(layer, cand, path):
                done.append(layer.name())
                undos.append(lambda lyr=layer, s=old_source, pv=provider: _set_source(lyr, s, pv))
            else:
                _set_source(layer, old_source, provider)
        if not done:
            return FixResult(False, tr("No missing layer could be opened from {folder}.", folder=new_dir))
        project.setDirty(True)

        def undo():
            for u in reversed(undos):
                u()
            return FixResult(True, tr("{n} layer(s) point again to {folder}.", n=len(undos), folder=old_dir))
        return FixResult(True, tr("{n} layer(s) relinked to {folder}. Save the project to keep it.", n=len(done), folder=new_dir),
                         undo=undo)
    return _with_backup(project, do)


def replace_font(old: str, new: str, project: QgsProject = None) -> FixResult:
    from .fonts import replace_font as _replace
    project = project or QgsProject.instance()
    return _with_backup(project, lambda: _replace(old, new, project))


def relink_asset(stored: str, new_path: str, project: QgsProject = None) -> FixResult:
    from .assets import relink_asset as _relink
    project = project or QgsProject.instance()
    return _with_backup(project, lambda: _relink(stored, new_path, project))


def copy_asset_into_project(stored: str, resolved: str, project: QgsProject = None) -> FixResult:
    from .assets import copy_into_project
    project = project or QgsProject.instance()
    return _with_backup(project, lambda: copy_into_project(stored, resolved, project))


def make_paths_relative(project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()

    def do():
        if not project.fileName():
            return FixResult(False, tr("Save the project once before changing how paths are stored."))
        project.setFilePathStorage(Qgis.FilePathType.Relative)
        if project.write():
            def undo():
                project.setFilePathStorage(Qgis.FilePathType.Absolute)
                ok = project.write()
                return FixResult(ok, tr("Absolute paths restored and project saved.") if ok else
                                 tr("The project could not be saved: {error}", error=project.error()))
            return FixResult(True, tr("The project now stores relative paths and has been saved."), undo=undo)
        project.setFilePathStorage(Qgis.FilePathType.Absolute)
        return FixResult(False, tr("The project could not be saved: {error}", error=project.error()))
    return _with_backup(project, do)


def _safe_name(name: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", name, flags=re.UNICODE).strip("_")
    return s or "layer"


def save_memory_layer(layer_id: str, project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()

    def do():
        layer = project.mapLayer(layer_id)
        if not isinstance(layer, QgsVectorLayer):
            return FixResult(False, tr("The layer is no longer in the project."))
        if not project.fileName():
            return FixResult(False, tr("Save the project first: the GeoPackage is created next to it."))
        base = os.path.splitext(os.path.basename(project.fileName()))[0]
        gpkg = os.path.join(os.path.dirname(project.fileName()), f"{base}_temporary_layers.gpkg")
        lname = _safe_name(layer.name())
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = "GPKG"
        opts.layerName = lname
        opts.actionOnExistingFile = (QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
                                     if os.path.exists(gpkg) else QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile)
        err = QgsVectorFileWriter.writeAsVectorFormatV3(layer, gpkg, project.transformContext(), opts)
        if err[0] != QgsVectorFileWriter.WriterError.NoError:
            return FixResult(False, tr("Writing the GeoPackage failed: {error}", error=err[1]))
        layer.setDataSource(f"{gpkg}|layername={lname}", layer.name(), "ogr", QgsDataProvider.ProviderOptions())
        if not layer.isValid():
            return FixResult(False, tr("The GeoPackage was written but QGIS could not reopen it."))
        project.setDirty(True)
        return FixResult(True, tr("« {name} » saved in {file}. Save the project to keep the link. This repair cannot "
                                  "be undone, the data stays in the GeoPackage.", name=layer.name(), file=gpkg))
    return _with_backup(project, do)
