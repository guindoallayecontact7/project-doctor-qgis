"""Contrôles EXT : fonctions et modules venant de plugins, plugins QGIS 4, modèles de traitement."""

from ..core.model import Finding, Severity
from ..core.registry import check
from ..i18n import tr


@check("EXT-01", "extensions", "Function or module from a missing plugin")
def missing_functions(ctx):
    for lyr in ctx.layers:
        items = lyr.unknown_functions + [tr("Python module {m}", m=m) for m in lyr.missing_modules]
        if items:
            yield Finding("", "", Severity.BLOCKING,
                          tr("« {name} » uses functions that are not available", name=lyr.name),
                          tr("{items}. They usually come from a plugin that is not installed or not enabled on "
                             "this computer; the expressions or actions that use them will fail.",
                             items="; ".join(items[:6])), [lyr.id])


@check("EXT-02", "extensions", "Plugin used by the project not published for QGIS 4")
def plugins_qgis4(ctx):
    if ctx.plugins_not_for_qgis4:
        names = ", ".join(ctx.plugins_not_for_qgis4)
        yield Finding("", "", Severity.WARNING,
                      tr("{n} plugin(s) used by this project are not published for QGIS {v}",
                         n=len(ctx.plugins_not_for_qgis4), v=ctx.qgis4_target),
                      tr("{names}. See the QGIS 4 tab for details and alternatives (list saved by the last "
                         "« Check plugins »).", names=names))


@check("EXT-03", "extensions", "Processing model uses an algorithm that is not available")
def model_algorithms(ctx):
    by_model = {}
    for model, alg in ctx.model_missing_algs:
        by_model.setdefault(model, []).append(alg)
    for model, algs in by_model.items():
        yield Finding("", "", Severity.BLOCKING,
                      tr("Model « {model} » cannot run", model=model),
                      tr("These algorithms are not available on this computer: {algs}. Install or enable the "
                         "plugin or provider that supplies them.", algs=", ".join(algs)))
