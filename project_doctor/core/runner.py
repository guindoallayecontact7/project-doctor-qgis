"""Exécution des contrôles sur un contexte déjà construit.

Le contexte est une copie en données simples du projet (voir context.py) : les contrôles ne
touchent pas aux objets QGIS, ce qui permettra de les passer dans une QgsTask pour les
contrôles longs des versions suivantes.
"""

import traceback

from .. import __version__
from .model import Report
from .registry import all_checks


def run_checks(ctx, codes=None, log=None) -> Report:
    rep = Report(project_path=ctx.project_path, qgis_version=ctx.qgis_version, plugin_version=__version__)
    for spec in all_checks():
        if codes and spec.code not in codes:
            continue
        rep.checks_run.append(spec.code)
        try:
            for f in spec.func(ctx) or []:
                f.code, f.theme = spec.code, spec.theme
                rep.findings.append(f)
        except Exception as e:  # un contrôle en erreur ne doit pas arrêter l'analyse
            rep.checks_failed.append((spec.code, f"{type(e).__name__}: {e}"))
            if log:
                log(f"{spec.code} : {traceback.format_exc()}")
    return rep
