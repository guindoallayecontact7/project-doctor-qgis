"""Remplacement d'une police dans tout le projet : étiquettes, symboles de police, mises en page.

Chaque objet modifié est d'abord copié pour permettre l'annulation.
"""

from qgis.core import (QgsApplication, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemScaleBar,
                       QgsPalLayerSettings, QgsProject, QgsReadWriteContext, QgsRenderContext, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtXml import QDomDocument

from ..core.context import LEGEND_STYLES, _iter_symbol_layers, installed_families, text_format_family
from ..core.model import FixResult
from ..i18n import tr


def suggested_font() -> str:
    """Police proposée par défaut : celle de l'interface si elle est installée, sinon Arial, sinon la première."""
    fams = installed_families()
    for cand in (QgsApplication.font().family(), "Segoe UI", "Arial", "DejaVu Sans", "Liberation Sans"):
        if cand and cand.lower() in fams:
            return cand
    try:
        from qgis.PyQt.QtGui import QFontDatabase
        try:
            real = QFontDatabase.families()
        except TypeError:
            real = QFontDatabase().families()
        return real[0] if real else ""
    except Exception:
        return ""


def refamily(fmt: QgsTextFormat, old: str, new: str):
    """Copie du format avec la nouvelle police, ou None si le format n'utilise pas ``old``.

    QGIS garde l'indicateur « police introuvable » après setFont() : un aller-retour XML le recalcule.
    """
    if text_format_family(fmt).lower() != old.lower():
        return None
    f = QgsTextFormat(fmt)
    font = f.font()
    font.setFamily(new)
    f.setFont(font)
    f.setNamedStyle("")
    doc = QDomDocument()
    el = f.writeXml(doc, QgsReadWriteContext())
    out = QgsTextFormat()
    out.readXml(el, QgsReadWriteContext())
    return out


def _fix_labels(layer, old, new, undo, counter):
    lab = layer.labeling()
    if lab is None:
        return
    if hasattr(lab, "rootRule"):
        new_lab = lab.clone()
        changed = False
        stack = [new_lab.rootRule()]
        while stack:
            rule = stack.pop()
            s = rule.settings()
            if s is not None:
                fmt = refamily(s.format(), old, new)
                if fmt is not None:
                    s2 = QgsPalLayerSettings(s)
                    s2.setFormat(fmt)
                    rule.setSettings(s2)
                    changed = True
                    counter[0] += 1
            stack.extend(rule.children())
        if changed:
            before = lab.clone()
            layer.setLabeling(new_lab)
            undo.append(lambda lyr=layer, b=before: lyr.setLabeling(b))
        return
    try:
        s = lab.settings()
    except Exception:
        return
    fmt = refamily(s.format(), old, new)
    if fmt is None:
        return
    s2 = QgsPalLayerSettings(s)
    s2.setFormat(fmt)
    before = lab.clone()
    layer.setLabeling(QgsVectorLayerSimpleLabeling(s2))
    undo.append(lambda lyr=layer, b=before: lyr.setLabeling(b))
    counter[0] += 1


def _fix_markers(layer, old, new, undo, counter):
    renderer = layer.renderer()
    if renderer is None:
        return
    r2 = renderer.clone()
    n = 0
    for sym in r2.symbols(QgsRenderContext()):
        for sl in _iter_symbol_layers(sym):
            if sl.layerType() == "FontMarker" and sl.fontFamily().lower() == old.lower():
                sl.setFontFamily(new)
                n += 1
    if n:
        before = renderer.clone()
        layer.setRenderer(r2)
        undo.append(lambda lyr=layer, b=before: lyr.setRenderer(b.clone()))
        counter[0] += n


def _fix_layouts(project, old, new, undo, counter):
    for layout in project.layoutManager().printLayouts():
        for item in layout.items():
            if isinstance(item, (QgsLayoutItemLabel, QgsLayoutItemScaleBar)):
                fmt = refamily(item.textFormat(), old, new)
                if fmt is not None:
                    before = QgsTextFormat(item.textFormat())
                    item.setTextFormat(fmt)
                    item.refresh()
                    undo.append(lambda it=item, b=before: (it.setTextFormat(b), it.refresh()))
                    counter[0] += 1
            elif isinstance(item, QgsLayoutItemLegend):
                for st in LEGEND_STYLES:
                    style = item.style(st)
                    fmt = refamily(style.textFormat(), old, new)
                    if fmt is None:
                        continue
                    before = QgsTextFormat(style.textFormat())
                    style.setTextFormat(fmt)
                    item.setStyle(st, style)
                    item.refresh()

                    def restore(it=item, s=st, b=before):
                        sty = it.style(s)
                        sty.setTextFormat(b)
                        it.setStyle(s, sty)
                        it.refresh()
                    undo.append(restore)
                    counter[0] += 1


def replace_font(old: str, new: str, project: QgsProject = None) -> FixResult:
    project = project or QgsProject.instance()
    if not new:
        return FixResult(False, tr("No replacement font chosen."))
    if new.lower() not in installed_families():
        return FixResult(False, tr("Font « {font} » is not installed either.", font=new))
    undo, counter = [], [0]
    for layer in project.mapLayers().values():
        if isinstance(layer, QgsVectorLayer) and layer.isValid():
            _fix_labels(layer, old, new, undo, counter)
            _fix_markers(layer, old, new, undo, counter)
            if undo:
                layer.triggerRepaint()
    _fix_layouts(project, old, new, undo, counter)
    if not counter[0]:
        return FixResult(False, tr("No element uses « {font} » any more.", font=old))
    project.setDirty(True)

    def revert():
        for u in reversed(undo):
            u()
        project.setDirty(True)
        return FixResult(True, tr("« {font} » restored in {n} element(s).", font=old, n=counter[0]))
    return FixResult(True, tr("« {old} » replaced by « {new} » in {n} element(s). Save the project to keep it.",
                              old=old, new=new, n=counter[0]), undo=revert)
