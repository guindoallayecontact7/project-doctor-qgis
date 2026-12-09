"""Contrôles SCR."""

from ..core.model import Finding, Severity
from ..core.registry import check
from ..i18n import tr


@check("SCR-01", "crs", "Layer without a coordinate reference system")
def missing_crs(ctx):
    for lyr in ctx.layers:
        if lyr.is_valid and lyr.is_spatial and not lyr.crs_valid:
            yield Finding("", "", Severity.BLOCKING, tr("« {name} » has no coordinate reference system", name=lyr.name),
                          tr("QGIS cannot place it correctly with the other layers or measure it. "
                             "Set it in Layer properties > Source."), [lyr.id])


@check("SCR-02", "crs", "Layers reprojected on the fly")
def reprojected(ctx):
    if not ctx.crs_authid:
        return
    other = [lyr for lyr in ctx.layers if lyr.is_valid and lyr.is_spatial and lyr.crs_authid
             and lyr.crs_authid != ctx.crs_authid]
    if other:
        yield Finding("", "", Severity.INFO,
                      tr("{n} layer(s) use another CRS than the project ({crs})", n=len(other), crs=ctx.crs_authid),
                      tr("QGIS reprojects them on the fly, which is correct but slower for large layers and can "
                         "shift data slightly when a datum transformation is involved: {layers}.",
                         layers=", ".join(f"« {lyr.name} » ({lyr.crs_authid})" for lyr in other[:8])),
                      [lyr.id for lyr in other])


@check("SCR-03", "crs", "Measurements in a geographic CRS")
def geographic_measures(ctx):
    if ctx.crs_geographic and (ctx.ellipsoid or "").upper() in ("", "NONE"):
        yield Finding("", "", Severity.WARNING, tr("Measurements are made in degrees"),
                      tr("The project uses a geographic CRS ({crs}) without an ellipsoid: the measure tool, $area "
                         "and $length give degrees. Choose an ellipsoid in Project properties > General.",
                         crs=ctx.crs_authid))
    for lyr in ctx.layers:
        if lyr.measure_expressions:
            yield Finding("", "", Severity.WARNING,
                          tr("« {name} » computes areas or lengths in degrees", name=lyr.name),
                          tr("The layer is in a geographic CRS ({crs}) and these expressions use area(), length() "
                             "or perimeter(), which work in layer units: {exprs}. Use $area, $length or a projected "
                             "CRS.", crs=lyr.crs_authid, exprs="; ".join(lyr.measure_expressions[:4])), [lyr.id])
