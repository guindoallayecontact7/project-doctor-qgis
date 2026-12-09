"""Contrôles PRJ : état du fichier projet, variables."""

import os
import re

from ..core.model import Finding, Severity
from ..core.registry import check
from ..i18n import tr


@check("PRJ-01", "project", "Project not saved")
def not_saved(ctx):
    if not ctx.project_path:
        yield Finding("", "", Severity.INFO, tr("The project has never been saved"),
                      tr("Paths, backups and some repairs need a saved project file."))
    elif ctx.is_dirty:
        yield Finding("", "", Severity.INFO, tr("The project has unsaved changes"),
                      tr("Backups made before a repair copy the last saved version."))


def _looks_local(value: str) -> bool:
    v = value.strip()
    return bool(re.match(r"^[A-Za-z]:[\\/]", v) or v.startswith("\\\\") or
                (v.startswith("/") and len(v) > 1 and not v.startswith("//") and os.path.isabs(v)
                 and v.count("/") >= 2))


@check("PRJ-02", "project", "Project variable pointing to a local path")
def local_variables(ctx):
    found = {k: v for k, v in ctx.variables.items() if _looks_local(v)}
    if found:
        yield Finding("", "", Severity.WARNING,
                      tr("{n} project variable(s) point to paths on this computer", n=len(found)),
                      tr("Expressions, styles or layouts that use them will look for files that may not exist "
                         "elsewhere: {vars}. Use paths relative to @project_folder.",
                         vars=", ".join(f"@{k} = {v}" for k, v in list(found.items())[:6])))
