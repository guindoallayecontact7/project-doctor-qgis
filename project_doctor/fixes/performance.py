"""Réparations de performance : pyramides des rasters, index spatial des couches vecteur."""

import os

from qgis.core import Qgis, QgsProject, QgsRasterLayer, QgsVectorLayer

from ..core.context import _layer_path
from ..core.model import FixResult
from ..i18n import tr


def _remove(path: str, name: str) -> FixResult:
    if os.path.isfile(path):
        os.remove(path)
        return FixResult(True, tr("{file} deleted: « {name} » is back as it was.", file=path, name=name))
    return FixResult(False, tr("{file} no longer exists.", file=path))


def build_pyramids(layer_id: str, project: QgsProject = None) -> FixResult:
    """Pyramides externes (.ovr) à côté du raster : le fichier d'origine n'est pas modifié."""
    project = project or QgsProject.instance()
    layer = project.mapLayer(layer_id)
    if not isinstance(layer, QgsRasterLayer) or not layer.isValid():
        return FixResult(False, tr("The layer is no longer in the project."))
    prov = layer.dataProvider()
    path = _layer_path(layer)
    ovr = path + ".ovr"
    existed = os.path.exists(ovr)
    levels = prov.buildPyramidList()
    for lv in levels:
        lv.setBuild(True)
    err = prov.buildPyramids(levels, "NEAREST", Qgis.RasterPyramidFormat.GeoTiff)
    if err:
        return FixResult(False, tr("QGIS could not build the pyramids: {error}", error=err))
    layer.triggerRepaint()
    if existed or not os.path.exists(ovr):
        return FixResult(True, tr("Pyramids built for « {name} ».", name=layer.name()))
    # pas d'annulation : GDAL garde le fichier .ovr ouvert tant que la couche est chargée
    return FixResult(True, tr("Pyramids built for « {name} » in {file}. To remove them, delete this file "
                              "after closing the project.", name=layer.name(), file=ovr))


def create_spatial_index(layer_id: str, project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()
    layer = project.mapLayer(layer_id)
    if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
        return FixResult(False, tr("The layer is no longer in the project."))
    prov = layer.dataProvider()
    path = _layer_path(layer)
    qix = os.path.splitext(path)[0] + ".qix" if path.lower().endswith(".shp") else ""
    existed = bool(qix) and os.path.exists(qix)
    if not prov.createSpatialIndex():
        return FixResult(False, tr("QGIS could not create the spatial index of « {name} ».", name=layer.name()))
    if qix and not existed and os.path.exists(qix):
        return FixResult(True, tr("Spatial index created for « {name} » ({file}).", name=layer.name(), file=qix),
                         undo=lambda: _remove(qix, layer.name()))
    return FixResult(True, tr("Spatial index created for « {name} ». This repair cannot be undone.", name=layer.name()))
