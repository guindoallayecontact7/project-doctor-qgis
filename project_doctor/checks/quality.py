"""Contrôles QUAL : géométries invalides, couches vides."""

from ..core.model import Finding, Severity
from ..core.registry import check
from ..i18n import tr


@check("QUAL-01", "quality", "Invalid geometries", slow=True)
def invalid_geometries(ctx):
    for lyr in ctx.layers:
        if lyr.invalid_geometries:
            part = (tr("{bad} of the first {n} features checked", bad=lyr.invalid_geometries, n=lyr.checked_geometries)
                    if lyr.feature_count > lyr.checked_geometries else
                    tr("{bad} of {n} features", bad=lyr.invalid_geometries, n=lyr.checked_geometries))
            yield Finding("", "", Severity.WARNING, tr("« {name} » has invalid geometries", name=lyr.name),
                          tr("{part}. Some analyses (intersection, dissolve, area) may fail or give wrong results. "
                             "Use Vector > Geometry Tools > Check Validity to locate them and the « Fix geometries » "
                             "algorithm to repair a copy.", part=part), [lyr.id])


@check("QUAL-02", "quality", "Empty layer")
def empty_layers(ctx):
    # les couches temporaires vides sont déjà signalées par SRC-04
    empty = [lyr for lyr in ctx.layers if lyr.kind == "vector" and lyr.is_valid and lyr.feature_count == 0
             and not lyr.is_memory]
    for lyr in empty:
        yield Finding("", "", Severity.INFO, tr("« {name} » is empty", name=lyr.name),
                      tr("The layer opens but contains no features. Check the source or the filter."), [lyr.id])
