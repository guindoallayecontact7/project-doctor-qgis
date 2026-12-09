"""Contrôles CAR : polices et images utilisées par les styles et les mises en page."""

import os
from collections import OrderedDict
from functools import partial

from ..core.model import Choice, Finding, Fix, Severity
from ..core.registry import check
from ..fixes import actions
from ..fixes.relink import find_candidates, search_roots
from ..i18n import tr

IMAGE_FILTER = "Images (*.svg *.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff);;All files (*)"  # non traduit : filtre de fichiers


def _places(places):
    uniq = list(OrderedDict.fromkeys(places))
    return f"{'; '.join(uniq[:4])}{' ...' if len(uniq) > 4 else ''}", len(uniq)


@check("CAR-01", "cartography", "Font used by the project is not installed")
def missing_fonts(ctx):
    from ..fixes.fonts import suggested_font
    missing = OrderedDict()
    for f in ctx.fonts:
        if not f.found and f.family:
            missing.setdefault(f.family, []).append(f.where)
    default = suggested_font() if missing else ""
    for family, places in missing.items():
        txt, n = _places(places)
        yield Finding("", "", Severity.BLOCKING, tr("Font « {font} » is not installed", font=family),
                      tr("Used by {n} element(s): {places}. QGIS draws these texts with another font. "
                         "Install the font, or replace it everywhere in the project.", n=n, places=txt), [],
                      Fix(tr("Replace…"), partial(actions.replace_font, family),
                          choice=Choice("font", tr("Replace « {font} » with", font=family), default=default)))


@check("CAR-02", "cartography", "SVG or image symbol cannot be found")
def missing_assets(ctx):
    missing = OrderedDict()
    for a in ctx.assets:
        if not a.resolved:
            missing.setdefault(a.stored, []).append(a.where)
    for stored, places in missing.items():
        txt, _n = _places(places)
        found = find_candidates(stored, search_roots(ctx.project_dir, stored)) if ctx.project_dir else []
        if len(found) == 1:
            extra = " " + tr("A file with the same name was found: {found}.", found=found[0])
            fix = Fix(tr("Relink"), partial(actions.relink_asset, stored, found[0]), safe_for_batch=True)
        elif found:
            extra = " " + tr("{n} files with the same name were found; choose one.", n=len(found))
            fix = Fix(tr("Choose…"), partial(actions.relink_asset, stored),
                      choice=Choice("option", tr("Which file should replace {file}?", file=os.path.basename(stored)),
                                    options=found, default=found[0]))
        else:
            extra = ""
            fix = Fix(tr("Choose file…"), partial(actions.relink_asset, stored),
                      choice=Choice("file", tr("Replacement for {file}", file=os.path.basename(stored)),
                                    file_filter=IMAGE_FILTER))
        yield Finding("", "", Severity.BLOCKING, tr("Symbol image « {file} » not found", file=os.path.basename(stored)),
                      tr("{path}, used by {places}.", path=stored, places=txt) + extra, [], fix)


@check("CAR-03", "cartography", "SVG or image outside the project folder")
def outside_assets(ctx):
    if not ctx.project_dir:
        return
    root = os.path.normcase(os.path.normpath(ctx.project_dir)) + os.sep
    seen = OrderedDict()
    for a in ctx.assets:
        if not a.resolved or a.in_library:
            continue
        if os.path.normcase(os.path.normpath(a.resolved)).startswith(root):
            continue
        seen.setdefault((a.stored, a.resolved), []).append(a.where)
    for (stored, resolved), places in seen.items():
        txt, _n = _places(places)
        yield Finding("", "", Severity.WARNING,
                      tr("Symbol image « {file} » is outside the project folder", file=os.path.basename(resolved)),
                      tr("{path}, used by {places}. It will be missing on another computer.", path=resolved, places=txt),
                      [], Fix(tr("Copy into project"), partial(actions.copy_asset_into_project, stored, resolved),
                              safe_for_batch=True))


def _first_upper(text):
    return text[:1].upper() + text[1:]


@check("CAR-04", "cartography", "Layout item refers to a layer that is no longer in the project")
def layout_layers(ctx):
    by_layout = OrderedDict()
    for layout, problem in ctx.layout_missing_layers:
        by_layout.setdefault(layout, []).append(problem)
    for layout, problems in by_layout.items():
        yield Finding("", "", Severity.WARNING,
                      tr("Layout « {layout} » uses layers that are missing", layout=layout),
                      tr("{problems}. The map, legend, table or atlas will be empty or incomplete when exported.",
                         problems=_first_upper("; ".join(problems[:6]))))
