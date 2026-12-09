"""Contrôles PERF : pyramides, index spatial, limites du shapefile."""

from functools import partial

from ..core.model import Finding, Fix, Severity
from ..core.registry import check
from ..fixes import performance
from ..i18n import tr

PYRAMID_PIXELS = 25_000_000            # 5 000 x 5 000 pixels
INDEX_FEATURES = 10_000
SHAPEFILE_WARN = 1_800_000_000         # la limite du format est de 2 Go par fichier .shp ou .dbf


@check("PERF-01", "performance", "Large raster without pyramids")
def raster_pyramids(ctx):
    for lyr in ctx.layers:
        if lyr.kind == "raster" and lyr.has_pyramids is False and lyr.raster_pixels >= PYRAMID_PIXELS:
            yield Finding("", "", Severity.WARNING,
                          tr("« {name} » has no pyramids", name=lyr.name),
                          tr("This raster has {mp} million pixels. Without pyramids (overviews), QGIS reads the "
                             "full resolution at every zoom level and the map is slow to draw.",
                             mp=round(lyr.raster_pixels / 1e6)),
                          [lyr.id], Fix(tr("Build pyramids"), partial(performance.build_pyramids, lyr.id)))


@check("PERF-02", "performance", "Large vector layer without spatial index")
def spatial_index(ctx):
    for lyr in ctx.layers:
        if lyr.kind == "vector" and lyr.has_spatial_index is False and lyr.feature_count >= INDEX_FEATURES:
            yield Finding("", "", Severity.WARNING,
                          tr("« {name} » has no spatial index", name=lyr.name),
                          tr("{n} features are read in full each time the map moves. A spatial index makes "
                             "drawing and selections faster.", n=lyr.feature_count),
                          [lyr.id], Fix(tr("Create spatial index"), partial(performance.create_spatial_index, lyr.id),
                                        safe_for_batch=True))


# Noms de 10 caractères qui ne sont pas tronqués : champs standard du pilote KML/KMZ.
NATURAL_10 = {"tessellate", "visibility"}


@check("PERF-03", "performance", "Shapefile close to its limits")
def shapefile_limits(ctx):
    shapefiles = [lyr for lyr in ctx.layers if lyr.kind == "vector" and lyr.path.lower().endswith(".shp")]
    for lyr in shapefiles:
        if lyr.file_size >= SHAPEFILE_WARN:
            yield Finding("", "", Severity.WARNING,
                          tr("« {name} » is close to the 2 GB limit of the shapefile format", name=lyr.name),
                          tr("Its .shp or .dbf file weighs {gb:.1f} GB. Beyond 2 GB the file is damaged. "
                             "A GeoPackage has no such limit.", gb=lyr.file_size / 1e9), [lyr.id])
    # noms de champ : un seul constat pour tout le projet, sinon un projet de 30 shapefiles issus de KMZ
    # donne 30 avertissements identiques
    cut = []
    for lyr in shapefiles:
        names = [f for f in lyr.field_names if len(f) == 10 and f.lower() not in NATURAL_10]
        if names:
            cut.append((lyr, names))
    if cut:
        fields = sorted({f for _lyr, names in cut for f in names}, key=str.lower)
        layers = [lyr for lyr, _names in cut]
        yield Finding("", "", Severity.INFO,
                      tr("{n} shapefile(s) have field names that may have been shortened", n=len(layers)),
                      tr("The format limits field names to 10 characters; these names have exactly 10 and may "
                         "have been cut when the file was written: {fields}. Layers: {layers}. Check the "
                         "expressions, labels and joins that use the full names, or save the layers as "
                         "GeoPackage.",
                         fields=", ".join(fields[:10]) + (" ..." if len(fields) > 10 else ""),
                         layers=", ".join(f"« {lyr.name} »" for lyr in layers[:6]) + (" ..." if len(layers) > 6 else "")),
                      [lyr.id for lyr in layers])
