"""Informations complémentaires de l'instantané (version 1.0) : performance, qualité, extensions,
mises en page, modèles et variables du projet. Lu dans le fil principal, comme context.py."""

import importlib.util
import os
import re

from qgis.core import Qgis, QgsApplication, QgsExpression, QgsFeatureRequest, QgsRasterLayer, QgsVectorLayer

from ..i18n import tr

MEASURE_RE = re.compile(r"(?<![$\w])(area|length|perimeter)\s*\(", re.IGNORECASE)
IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_]\w*)", re.MULTILINE)


# ---------------------------------------------------------------- couches

def _file_size(path: str) -> int:
    if not path or not os.path.isfile(path):
        return 0
    sizes = [os.path.getsize(path)]
    if path.lower().endswith(".shp"):
        dbf = path[:-4] + ".dbf"
        if os.path.isfile(dbf):
            sizes.append(os.path.getsize(dbf))
    return max(sizes)


def _label_expressions(layer):
    from .context import _label_settings
    out = []
    if not layer.labelsEnabled():
        return out
    for s in _label_settings(layer):
        if s.isExpression and s.fieldName:
            out.append((s.fieldName, tr("labels")))
        props = s.dataDefinedProperties()
        for key in props.propertyKeys():
            expr = props.property(key).expressionString()
            if expr:
                out.append((expr, tr("labels")))
    return out


def _renderer_expressions(layer):
    r = layer.renderer()
    out = []
    if r is None:
        return out
    if hasattr(r, "classAttribute") and r.classAttribute():
        out.append((r.classAttribute(), tr("style")))
    if hasattr(r, "rootRule"):
        stack = [r.rootRule()]
        while stack:
            rule = stack.pop()
            if rule.filterExpression():
                out.append((rule.filterExpression(), tr("style rule")))
            stack.extend(rule.children())
    return out


def layer_expressions(layer):
    """(expression, où) pour les champs calculés, valeurs par défaut, étiquettes et styles."""
    out = []
    fields = layer.fields()
    for i in range(fields.count()):
        if fields.fieldOrigin(i) == Qgis.FieldOrigin.Expression:
            out.append((layer.expressionField(i), tr("virtual field {field}", field=fields.at(i).name())))
        dv = layer.defaultValueDefinition(i).expression()
        if dv:
            out.append((dv, tr("default value of {field}", field=fields.at(i).name())))
    out += _label_expressions(layer)
    out += _renderer_expressions(layer)
    return out


def unknown_functions(expressions):
    found = []
    for expr, where in expressions:
        e = QgsExpression(expr)
        for err in e.parserErrors():
            if err.errorType == QgsExpression.ParserError.ParserErrorType.FunctionUnknown:
                found.append(f"{err.errorMsg} ({where})")
    return sorted(set(found))


def missing_action_modules(layer):
    try:
        actions = layer.actions().actions()
    except Exception:
        return []
    pytype = Qgis.AttributeActionType.GenericPython
    missing = set()
    for a in actions:
        if a.type() != pytype:
            continue
        for mod in IMPORT_RE.findall(a.command()):
            try:
                if importlib.util.find_spec(mod) is None:
                    missing.add(tr("{module} (action « {action} »)", module=mod, action=a.name()))
            except (ImportError, ValueError):
                missing.add(tr("{module} (action « {action} »)", module=mod, action=a.name()))
    return sorted(missing)


def count_invalid(layer, limit: int):
    checked = invalid = 0
    if limit <= 0:
        return 0, 0
    req = QgsFeatureRequest().setNoAttributes().setLimit(limit)
    for f in layer.getFeatures(req):
        g = f.geometry()
        if g.isNull() or g.isEmpty():
            continue
        checked += 1
        if not g.isGeosValid():
            invalid += 1
    return checked, invalid


def enrich_layer(info, layer, ctx, geometry_limit: int, probe_index: bool = True):
    crs = layer.crs()
    info.crs_authid = crs.authid() if crs.isValid() else ""
    info.crs_geographic = crs.isValid() and crs.isGeographic()
    info.file_size = _file_size(info.path)
    if not layer.isValid():
        return
    if isinstance(layer, QgsRasterLayer):
        info.kind = "raster"
        prov = layer.dataProvider()
        info.raster_pixels = int(layer.width()) * int(layer.height())
        if info.path and prov is not None:
            try:
                info.has_pyramids = bool(prov.hasPyramids())
            except Exception:
                info.has_pyramids = None
    elif isinstance(layer, QgsVectorLayer):
        info.kind = "vector"
        info.field_names = [f.name() for f in layer.fields()]
        prov = layer.dataProvider()
        if probe_index and info.path and prov is not None and layer.isSpatial():
            try:
                state = prov.hasSpatialIndex()
                if state == Qgis.SpatialIndexPresence.NotPresent:
                    info.has_spatial_index = False
                elif state == Qgis.SpatialIndexPresence.Present:
                    info.has_spatial_index = True
            except Exception:
                info.has_spatial_index = None
        exprs = layer_expressions(layer)
        info.unknown_functions = unknown_functions(exprs)
        info.missing_modules = missing_action_modules(layer)
        if info.crs_geographic:
            info.measure_expressions = sorted({f"{e} ({w})" for e, w in exprs if MEASURE_RE.search(e)})
        if layer.isSpatial():
            info.checked_geometries, info.invalid_geometries = count_invalid(layer, geometry_limit)


# ---------------------------------------------------------------- projet

def _layout_missing_layers(project_file, known_ids):
    from ..migration.plugins import project_xml
    root = project_xml(project_file)
    if root is None:
        return []
    ids = set(known_ids)
    for ml in root.iter("maplayer"):
        node = ml.find("id")
        if node is not None and node.text:
            ids.add(node.text.strip())
    out = set()
    layouts = root.find("Layouts")
    if layouts is None:
        return []

    def gone(name, lid):
        out.add((name, tr("layer « {layer} » is no longer in the project", layer=lid)))
    for layout in layouts:
        name = layout.get("name", "")
        for lyr in layout.iter("Layer"):
            lid = (lyr.text or "").strip()
            if lid and lid not in ids:
                gone(name, lyr.get("name") or lid)
        for el in layout.iter():
            lid = el.get("vectorLayer")
            if lid and lid not in ids:
                gone(name, el.get("vectorLayerName") or lid)
            if el.tag == "Atlas" and el.get("enabled") == "1":
                lid = el.get("coverageLayer")
                if lid and lid not in ids:
                    gone(name, el.get("coverageLayerName") or lid)
            if el.tag in ("layer-tree-layer", "LayerTreeLayer"):
                lid = el.get("id")
                if lid and lid not in ids:
                    gone(name, el.get("name") or lid)
    return sorted(out)


def _layout_without_layer(project):
    """Éléments vidés par la suppression d'une couche : atlas sans couche de couverture,
    table attributaire sans couche."""
    from qgis.core import QgsLayoutItemAttributeTable
    out = []
    for layout in project.layoutManager().printLayouts():
        atlas = layout.atlas()
        if atlas.enabled() and atlas.coverageLayer() is None:
            out.append((layout.name(), tr("the atlas has no coverage layer")))
        for mf in layout.multiFrames():
            if (isinstance(mf, QgsLayoutItemAttributeTable)
                    and mf.source() == QgsLayoutItemAttributeTable.ContentSource.LayerAttributes
                    and mf.vectorLayer() is None):
                out.append((layout.name(), tr("an attribute table has no layer")))
    return out


def _model_missing_algs():
    reg = QgsApplication.processingRegistry()
    prov = reg.providerById("project") if reg is not None else None
    if prov is None:
        return []
    out = []
    for alg in prov.algorithms():
        if not hasattr(alg, "childAlgorithms"):
            continue
        for child in alg.childAlgorithms().values():
            aid = child.algorithmId()
            if aid and reg.algorithmById(aid) is None:
                out.append((alg.displayName(), aid))
    return sorted(set(out))


def _plugins_not_for_qgis4(project_file):
    from ..migration import feed as feedmod
    from ..migration.plugins import NOT_PUBLISHED, assess, installed_plugins, plugins_used_by_project
    target = feedmod.target_version()
    path = feedmod.cache_path(target)
    if not os.path.isfile(path):
        return None, target
    try:
        with open(path, "rb") as fh:
            feed = feedmod.parse_feed(fh.read())
    except Exception:
        return None, target
    inst = installed_plugins()
    used = plugins_used_by_project(project_file, inst)
    if not used:
        return [], target
    return [s.name for s in assess(inst, used, feed, target) if s.used and s.status == NOT_PUBLISHED], target


def enrich_context(ctx, project):
    crs = project.crs()
    ctx.crs_authid = crs.authid() if crs.isValid() else ""
    ctx.crs_geographic = crs.isValid() and crs.isGeographic()
    ctx.ellipsoid = project.ellipsoid()
    try:
        ctx.variables = {k: str(v) for k, v in project.customVariables().items()}
    except Exception:
        ctx.variables = {}
    ctx.layout_missing_layers = sorted(set(_layout_missing_layers(ctx.project_path, project.mapLayers().keys())
                                           + _layout_without_layer(project)))
    if project is _instance():
        try:
            ctx.model_missing_algs = _model_missing_algs()
        except Exception:
            ctx.model_missing_algs = []
    try:
        ctx.plugins_not_for_qgis4, ctx.qgis4_target = _plugins_not_for_qgis4(ctx.project_path)
    except Exception:
        ctx.plugins_not_for_qgis4 = None


def _instance():
    from qgis.core import QgsProject
    return QgsProject.instance()
