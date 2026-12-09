"""SVG et images des styles et mises en page : changer le chemin, copier dans le dossier du projet."""

import filecmp
import os
import shutil

from qgis.core import QgsLayoutItemPicture, QgsProject, QgsRenderContext, QgsVectorLayer

from ..core.context import _iter_symbol_layers
from ..core.model import FixResult
from ..i18n import tr

ACCESSORS = (("path", "setPath"), ("svgFilePath", "setSvgFilePath"), ("imageFilePath", "setImageFilePath"))
ASSET_DIR = "symbols"


def _same(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def _matches(value: str, olds) -> bool:
    return any(_same(value, o) for o in olds)


def set_asset_path(olds, new: str, project: QgsProject = None):
    """Remplace dans tout le projet les références à l'un des chemins ``olds`` par ``new``.
    Renvoie (nombre de références, fonction d'annulation)."""
    project = project or QgsProject.instance()
    olds = [o for o in olds if o]
    undo, n = [], 0
    for layer in project.mapLayers().values():
        if not isinstance(layer, QgsVectorLayer) or not layer.isValid() or layer.renderer() is None:
            continue
        r2 = layer.renderer().clone()
        k = 0
        for sym in r2.symbols(QgsRenderContext()):
            for sl in _iter_symbol_layers(sym):
                for get, put in ACCESSORS:
                    if hasattr(sl, get) and hasattr(sl, put) and _matches(getattr(sl, get)(), olds):
                        getattr(sl, put)(new)
                        k += 1
        if k:
            before = layer.renderer().clone()
            layer.setRenderer(r2)
            layer.triggerRepaint()
            undo.append(lambda lyr=layer, b=before: (lyr.setRenderer(b.clone()), lyr.triggerRepaint()))
            n += k
    for layout in project.layoutManager().printLayouts():
        for item in layout.items():
            if isinstance(item, QgsLayoutItemPicture) and _matches(item.picturePath(), olds):
                before = item.picturePath()
                item.setPicturePath(new)
                undo.append(lambda it=item, b=before: it.setPicturePath(b))
                n += 1
    if n:
        project.setDirty(True)

    def revert():
        for u in reversed(undo):
            u()
        project.setDirty(True)
    return n, revert


def relink_asset(stored: str, new_path: str, project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()
    if not new_path or not os.path.isfile(new_path):
        return FixResult(False, tr("File not found: {file}", file=new_path))
    n, revert = set_asset_path([stored], new_path, project)
    if not n:
        return FixResult(False, tr("No style or layout uses this image any more."))

    def undo():
        set_asset_path([new_path], stored, project)
        return FixResult(True, tr("Previous path restored ({n} reference(s)).", n=n))
    return FixResult(True, tr("{n} reference(s) now use {file}. Save the project to keep it.", n=n, file=new_path), undo=undo)


def unique_target(folder: str, src: str) -> str:
    """Chemin de copie dans ``folder`` : réutilise un fichier identique, sinon ajoute un suffixe."""
    name = os.path.basename(src)
    base, ext = os.path.splitext(name)
    target, i = os.path.join(folder, name), 1
    while os.path.exists(target):
        if filecmp.cmp(src, target, shallow=False):
            return target
        target = os.path.join(folder, f"{base}_{i}{ext}")
        i += 1
    return target


def copy_into_project(stored: str, resolved: str, project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()
    if not project.fileName():
        return FixResult(False, tr("Save the project first: images are copied next to it."))
    folder = os.path.join(os.path.dirname(project.fileName()), ASSET_DIR)
    os.makedirs(folder, exist_ok=True)
    target = unique_target(folder, resolved)
    created = not os.path.exists(target)
    if created:
        shutil.copy2(resolved, target)
    n, revert = set_asset_path([stored, resolved], target, project)
    if not n:
        if created:
            os.remove(target)
        return FixResult(False, tr("No style or layout uses this image any more."))

    def undo():
        set_asset_path([target], resolved, project)
        return FixResult(True, tr("Original path restored ({n} reference(s)); the copy {file} was kept.", n=n, file=target))
    return FixResult(True, tr("Copied to {file} ({n} reference(s)). Save the project to keep it.", file=target, n=n),
                     undo=undo)
