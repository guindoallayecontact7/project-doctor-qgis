"""Instantané du projet en données simples, construit dans le fil principal de QGIS.

Les contrôles lisent uniquement cet instantané. Toute lecture d'objet QGIS (couches, styles,
mises en page, polices) se fait ici.
"""

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from qgis.core import (Qgis, QgsApplication, QgsDataSourceUri, QgsLayoutItemLabel, QgsLayoutItemLegend,
                       QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLegendStyle, QgsMapLayer, QgsProject,
                       QgsProviderRegistry, QgsRenderContext, QgsSymbolLayerUtils,
                       QgsVectorLayer)
from qgis.PyQt.QtGui import QFontDatabase

from ..i18n import tr

REMOTE_PROVIDERS = {"wms", "wfs", "wcs", "arcgismapserver", "arcgisfeatureserver", "vectortile", "xyzvectortiles"}
DB_PROVIDERS = {"postgres", "mssql", "oracle", "hana", "spatialite"}
IMAGE_KEYS = ("name", "svgFile", "imageFile", "file", "path")
LEGEND_STYLES = (QgsLegendStyle.Style.Title, QgsLegendStyle.Style.Group, QgsLegendStyle.Style.Subgroup,
                 QgsLegendStyle.Style.SymbolLabel)
IMAGE_EXT = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff")


@dataclass
class LayerInfo:
    id: str
    name: str
    provider: str
    is_valid: bool
    is_spatial: bool
    crs_valid: bool
    path: str = ""                 # fichier local, chemin absolu, vide sinon
    is_memory: bool = False
    is_remote: bool = False
    is_database: bool = False
    has_password: bool = False
    feature_count: int = -1
    kind: str = "other"            # vector | raster | other
    crs_authid: str = ""
    crs_geographic: bool = False
    raster_pixels: int = 0
    has_pyramids: Optional[bool] = None       # None : sans objet ou inconnu
    has_spatial_index: Optional[bool] = None
    file_size: int = 0             # octets ; shapefile : le plus gros de .shp et .dbf
    field_names: List[str] = field(default_factory=list)
    checked_geometries: int = 0
    invalid_geometries: int = 0
    unknown_functions: List[str] = field(default_factory=list)    # « fonction (où) »
    missing_modules: List[str] = field(default_factory=list)      # modules Python des actions
    measure_expressions: List[str] = field(default_factory=list)  # area()/length() en SCR géographique


@dataclass
class FontUse:
    family: str
    where: str                     # « couche Écoles (étiquettes) », « mise en page A3 »
    found: bool


@dataclass
class AssetRef:
    stored: str                    # valeur enregistrée dans le style
    resolved: str                  # chemin réel trouvé, vide si introuvable
    where: str
    in_library: bool = False       # fourni avec QGIS (présent sur tout poste)


@dataclass
class ProjectContext:
    project_path: str = ""
    project_dir: str = ""
    qgis_version: str = ""
    is_dirty: bool = False
    absolute_paths: bool = False
    layers: List[LayerInfo] = field(default_factory=list)
    fonts: List[FontUse] = field(default_factory=list)
    assets: List[AssetRef] = field(default_factory=list)
    crs_authid: str = ""
    crs_geographic: bool = False
    ellipsoid: str = ""
    variables: Dict[str, str] = field(default_factory=dict)
    layout_missing_layers: List[tuple] = field(default_factory=list)   # (mise en page, problème)
    model_missing_algs: List[tuple] = field(default_factory=list)      # (modèle, identifiant d'algorithme)
    plugins_not_for_qgis4: Optional[List[str]] = None                  # None : liste QGIS 4 pas encore téléchargée
    qgis4_target: str = ""

    def layer(self, layer_id: str) -> Optional[LayerInfo]:
        return next((lyr for lyr in self.layers if lyr.id == layer_id), None)


# ---------------------------------------------------------------- utilitaires sans QGIS

def installed_families() -> Set[str]:
    try:
        fams = QFontDatabase.families()          # Qt6 : méthode statique
    except TypeError:
        fams = QFontDatabase().families()        # Qt5
    return {f.lower() for f in fams}


def uri_has_password(provider: str, source: str) -> bool:
    if provider not in DB_PROVIDERS:
        return False
    try:
        return bool(QgsDataSourceUri(source).password())
    except Exception:
        return "password=" in source.lower()


def strip_password(source: str) -> str:
    """Retire le mot de passe d'une URI avant tout affichage ou écriture."""
    try:
        uri = QgsDataSourceUri(source)
        if uri.password():
            uri.setPassword("")
            return uri.uri(False)
        return source
    except Exception:
        return re.sub(r"password='[^']*'", "password=''", source)


# ---------------------------------------------------------------- construction

def _layer_path(layer: QgsMapLayer) -> str:
    provider = layer.providerType()
    if provider in ("memory", "virtual") or provider in REMOTE_PROVIDERS or provider in DB_PROVIDERS - {"spatialite"}:
        return ""
    try:
        parts = QgsProviderRegistry.instance().decodeUri(provider, layer.source())
    except Exception:
        parts = {}
    path = parts.get("path") or ""
    if not path and provider == "spatialite":
        path = QgsDataSourceUri(layer.source()).database()
    if not path or path.startswith(("/vsicurl", "http://", "https://")):
        return ""
    return os.path.normpath(path)


def _layer_info(layer: QgsMapLayer) -> LayerInfo:
    provider = layer.providerType()
    is_vector = isinstance(layer, QgsVectorLayer)
    spatial = layer.isSpatial() if layer.isValid() else True   # couche cassée : type inconnu
    count = -1
    if is_vector and layer.isValid():
        try:
            count = int(layer.featureCount())
        except Exception:
            count = -1
    return LayerInfo(
        id=layer.id(), name=layer.name(), provider=provider, is_valid=layer.isValid(),
        is_spatial=bool(spatial), crs_valid=layer.crs().isValid(), path=_layer_path(layer),
        is_memory=provider == "memory", is_remote=provider in REMOTE_PROVIDERS or "type=xyz" in layer.source(),
        is_database=provider in DB_PROVIDERS - {"spatialite"},
        has_password=uri_has_password(provider, layer.source()), feature_count=count)


def _iter_symbol_layers(symbol):
    if symbol is None:
        return
    for sl in symbol.symbolLayers():
        yield sl
        sub = sl.subSymbol()
        if sub is not None:
            yield from _iter_symbol_layers(sub)


def library_dir() -> str:
    return os.path.normcase(os.path.normpath(os.path.join(QgsApplication.pkgDataPath(), "svg")))


def _in_library(path: str) -> bool:
    return bool(path) and os.path.normcase(os.path.normpath(path)).startswith(library_dir() + os.sep)


def _resolve_asset(value: str, project: QgsProject) -> str:
    if os.path.isabs(value):
        return value if os.path.exists(value) else ""
    resolved = QgsSymbolLayerUtils.svgSymbolNameToPath(value, project.pathResolver())
    if resolved and os.path.isabs(resolved) and os.path.exists(resolved):
        return resolved
    candidate = project.pathResolver().readPath(value)
    return candidate if candidate and os.path.exists(candidate) else ""


def _collect_assets(symbol, where, project, out):
    for sl in _iter_symbol_layers(symbol):
        try:
            props = sl.properties()
        except Exception:
            props = {}      # couche de symbole sans propriétés lisibles : rien à vérifier
        for key in IMAGE_KEYS:
            val = props.get(key)
            if not isinstance(val, str) or not val.strip():
                continue
            v = val.strip()
            if v.startswith(("base64:", "http://", "https://")) or not v.lower().endswith(IMAGE_EXT):
                continue
            res = _resolve_asset(v, project)
            out.append(AssetRef(stored=v, resolved=res, where=where, in_library=_in_library(res)))


def _label_settings(layer):
    lab = layer.labeling()
    if lab is None:
        return []
    if hasattr(lab, "rootRule"):                       # étiquetage par règles
        out, stack = [], [lab.rootRule()]
        while stack:
            r = stack.pop()
            if r.settings() is not None:
                out.append(r.settings())
            stack.extend(r.children())
        return out
    try:
        return [lab.settings()]
    except Exception:
        return []


def text_format_family(fmt) -> str:
    """Police demandée par le format. Quand elle manque, QGIS la remplace à la lecture par une
    police de secours ; resolvedFontFamily() garde alors le nom d'origine."""
    try:
        fam = fmt.resolvedFontFamily()
    except AttributeError:
        fam = ""
    return fam or fmt.font().family()


def _font_use(fmt, where, families) -> FontUse:
    family = text_format_family(fmt)
    return FontUse(family=family, where=where, found=fmt.fontFound() and family.lower() in families)


def build_context(project: Optional[QgsProject] = None, geometry_limit: int = 5000,
                  probe_index: bool = True) -> ProjectContext:
    """``geometry_limit`` : entités lues par couche pour compter les géométries invalides (0 : aucune).
    ``probe_index`` : interroger le fournisseur sur l'index spatial (ouvre le fichier côté OGR)."""
    project = project or QgsProject.instance()
    families = installed_families()
    path = project.fileName()
    ctx = ProjectContext(
        project_path=path, project_dir=os.path.dirname(path) if path else "",
        qgis_version=Qgis.version(), is_dirty=project.isDirty(),
        absolute_paths=project.filePathStorage() == Qgis.FilePathType.Absolute)
    rctx = QgsRenderContext()
    from .details import enrich_context, enrich_layer
    for layer in project.mapLayers().values():
        info = _layer_info(layer)
        ctx.layers.append(info)
        enrich_layer(info, layer, ctx, geometry_limit, probe_index)
        if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
            continue
        if layer.labelsEnabled():
            for s in _label_settings(layer):
                ctx.fonts.append(_font_use(s.format(), tr("layer « {name} » (labels)", name=layer.name()), families))
        renderer = layer.renderer()
        if renderer is not None:
            try:
                symbols = renderer.symbols(rctx)
            except Exception:
                symbols = []
            for sym in symbols:
                _collect_assets(sym, tr("layer « {name} » (style)", name=layer.name()), project, ctx.assets)
                for sl in _iter_symbol_layers(sym):
                    if sl.layerType() == "FontMarker":
                        fam = sl.fontFamily()
                        ctx.fonts.append(FontUse(fam, tr("layer « {name} » (font marker)", name=layer.name()), fam.lower() in families))
    for layout in project.layoutManager().printLayouts():
        for item in layout.items():
            if isinstance(item, QgsLayoutItemLabel):
                ctx.fonts.append(_font_use(item.textFormat(), tr("layout « {name} »", name=layout.name()), families))
            elif isinstance(item, QgsLayoutItemPicture):
                p = item.picturePath()
                if p and not p.startswith(("base64:", "http://", "https://")):
                    res = _resolve_asset(p, project)
                    ctx.assets.append(AssetRef(stored=p, resolved=res, where=tr("layout « {name} »", name=layout.name()),
                                               in_library=_in_library(res)))
            else:
                for fmt, what in layout_text_formats(item):
                    ctx.fonts.append(_font_use(fmt, tr("layout « {name} » ({what})", name=layout.name(), what=what), families))
    enrich_context(ctx, project)
    return ctx


def layout_text_formats(item):
    """Formats de texte d'un élément de mise en page autre qu'une étiquette (barre d'échelle, légende)."""
    from qgis.core import QgsTextFormat
    out = []
    if isinstance(item, QgsLayoutItemScaleBar):
        out.append((QgsTextFormat(item.textFormat()), tr("scale bar")))
    elif isinstance(item, QgsLayoutItemLegend):
        for st in LEGEND_STYLES:
            # style() renvoie une copie temporaire : sans copie du format, Python libère le style
            # et le format pointe dans le vide (plantage sur un vrai projet avec légende).
            style = item.style(st)
            out.append((QgsTextFormat(style.textFormat()), tr("legend")))
    return out


def layers_by_id(project: Optional[QgsProject] = None) -> Dict[str, QgsMapLayer]:
    return dict((project or QgsProject.instance()).mapLayers())
