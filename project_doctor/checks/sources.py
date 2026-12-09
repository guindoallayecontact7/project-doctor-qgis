"""Contrôles SRC : sources des couches."""

import os
from functools import partial

from ..core.model import Choice, Finding, Fix, Severity
from ..core.registry import check
from ..fixes import actions
from ..fixes.relink import find_candidates, search_roots
from ..i18n import tr


def _drive(path: str) -> str:
    drive, _ = os.path.splitdrive(os.path.abspath(path))
    return drive.lower()


def _file_filter(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    return tr("Same type (*{ext});;All files (*)", ext=ext) if ext else tr("All files (*)")


@check("SRC-01", "sources", "Layer whose data source cannot be found")
def missing_sources(ctx):
    missing_files, others = [], []
    for lyr in ctx.layers:
        if lyr.is_valid:
            continue
        if lyr.path and not os.path.exists(lyr.path):
            missing_files.append(lyr)
        else:
            others.append(lyr)

    # recherche des fichiers de même nom
    cands = {lyr.id: find_candidates(lyr.path, search_roots(ctx.project_dir, lyr.path)) for lyr in missing_files}

    # plusieurs couches venant du même dossier, retrouvées ensemble dans un autre dossier : une seule réparation
    grouped = set()
    by_dir = {}
    for lyr in missing_files:
        by_dir.setdefault(os.path.normcase(os.path.dirname(lyr.path)), []).append(lyr)
    for _key, group in by_dir.items():
        if len(group) < 2:
            continue
        dirs = {}
        for lyr in group:
            for c in cands[lyr.id]:
                dirs.setdefault(os.path.dirname(c), []).append(lyr)
        if not dirs:
            continue
        new_dir, found = max(dirs.items(), key=lambda kv: len(kv[1]))
        if len(found) < 2:
            continue
        old_dir = os.path.dirname(group[0].path)
        grouped.update(lyr.id for lyr in found)
        yield Finding("", "", Severity.BLOCKING, tr("{n} layers from the same folder cannot be opened", n=len(found)),
                      tr("Missing folder: {old}. Files with the same names were found in {new}: {layers}.",
                         old=old_dir, new=new_dir,
                         layers=", ".join(f"« {lyr.name} »" for lyr in found[:6]) + (" ..." if len(found) > 6 else "")),
                      [lyr.id for lyr in found],
                      Fix(tr("Relink all"), partial(actions.relink_folder, old_dir, new_dir), safe_for_batch=True))

    for lyr in missing_files:
        if lyr.id in grouped:
            continue
        found = cands[lyr.id]
        if len(found) == 1:
            detail = tr("Missing file: {path}. A file with the same name was found: {found}.", path=lyr.path, found=found[0])
            fix = Fix(tr("Relink"), partial(actions.relink, lyr.id, lyr.path, found[0]), safe_for_batch=True)
        elif found:
            detail = tr("Missing file: {path}. {n} files with the same name were found; choose one.",
                        path=lyr.path, n=len(found))
            fix = Fix(tr("Choose…"), partial(actions.relink, lyr.id, lyr.path),
                      choice=Choice("option", tr("Which file should « {name} » use?", name=lyr.name),
                                    options=found, default=found[0]))
        else:
            detail = tr("Missing file: {path}. No file with the same name near the project.", path=lyr.path)
            fix = Fix(tr("Choose file…"), partial(actions.relink, lyr.id, lyr.path),
                      choice=Choice("file", tr("New file for « {name} »", name=lyr.name), file_filter=_file_filter(lyr.path)))
        yield Finding("", "", Severity.BLOCKING, tr("« {name} » cannot be opened", name=lyr.name), detail, [lyr.id], fix)

    for lyr in others:
        if lyr.is_database or lyr.is_remote:
            detail = tr("The {provider} source does not answer or rejects the connection.", provider=lyr.provider)
        elif lyr.path:
            detail = tr("Provider {provider}. The file {path} exists but QGIS cannot read it.",
                        provider=lyr.provider, path=lyr.path)
        else:
            detail = tr("Provider {provider}.", provider=lyr.provider)
        yield Finding("", "", Severity.BLOCKING, tr("« {name} » cannot be opened", name=lyr.name), detail, [lyr.id])


@check("SRC-02", "sources", "Project stores absolute paths")
def absolute_paths(ctx):
    if not ctx.absolute_paths:
        return
    files = [lyr for lyr in ctx.layers if lyr.path]
    if not files:
        return
    yield Finding("", "", Severity.WARNING, tr("The project stores absolute paths"),
                  tr("{n} layer(s) point to full paths such as {path}. The project will not find them if the folder "
                     "is moved or copied to another computer.", n=len(files), path=files[0].path),
                  [lyr.id for lyr in files],
                  Fix(tr("Use relative paths"), partial(actions.make_paths_relative), safe_for_batch=True))


@check("SRC-03", "sources", "Data on another drive or a network share")
def other_drive(ctx):
    if not ctx.project_dir:
        return
    pdrive = _drive(ctx.project_dir)
    for lyr in ctx.layers:
        if not lyr.path or not lyr.is_valid:
            continue
        if lyr.path.startswith(("\\\\", "//")):
            yield Finding("", "", Severity.WARNING, tr("« {name} » is on a network share", name=lyr.name),
                          tr("{path}. Computers without access to this share will not open it.", path=lyr.path), [lyr.id])
        elif _drive(lyr.path) != pdrive:
            yield Finding("", "", Severity.WARNING, tr("« {name} » is on another drive", name=lyr.name),
                          tr("{path}. A relative path is impossible between two drives; copy the data next to the "
                             "project before sharing it.", path=lyr.path), [lyr.id])


@check("SRC-04", "sources", "Temporary layer lost when QGIS closes")
def memory_layers(ctx):
    for lyr in ctx.layers:
        if not lyr.is_memory:
            continue
        fix = Fix(tr("Save to GeoPackage"), partial(actions.save_memory_layer, lyr.id), safe_for_batch=True)
        if lyr.feature_count > 0:
            yield Finding("", "", Severity.BLOCKING, tr("« {name} » is a temporary layer", name=lyr.name),
                          tr("Its {n} feature(s) are not saved anywhere and will be lost when QGIS closes.",
                             n=lyr.feature_count), [lyr.id], fix)
        else:
            # aucune donnée à perdre : seule la couche (vide) disparaîtra
            yield Finding("", "", Severity.WARNING, tr("« {name} » is an empty temporary layer", name=lyr.name),
                          tr("It contains no features and will disappear from the project when QGIS closes. "
                             "Remove it if it is no longer needed, or save it to keep its structure."), [lyr.id], fix)


def _inside(path: str, folder: str) -> bool:
    root = os.path.normcase(os.path.normpath(folder)) + os.sep
    return os.path.normcase(os.path.normpath(path)).startswith(root)


@check("SRC-07", "sources", "Data outside the project folder")
def outside_project(ctx):
    """Couches lisibles sur ce poste mais rangées hors du dossier du projet (Téléchargements, Documents,
    OneDrive personnel...). Le projet s'ouvre ici ; un collègue qui reçoit le dossier ne les aura pas."""
    if not ctx.project_dir:
        return
    pdrive = _drive(ctx.project_dir)
    outside = [lyr for lyr in ctx.layers
               if lyr.is_valid and lyr.path and not lyr.is_memory and not lyr.is_database and not lyr.is_remote
               and not lyr.path.startswith(("\\\\", "//")) and _drive(lyr.path) == pdrive
               and not _inside(lyr.path, ctx.project_dir)]
    if not outside:
        return
    folders = {}
    for lyr in outside:
        folders.setdefault(os.path.dirname(lyr.path), []).append(lyr)
    lines = "; ".join(f"{d} ({len(v)})" for d, v in sorted(folders.items(), key=lambda kv: -len(kv[1]))[:6])
    if len(folders) > 6:
        lines += " ..."
    yield Finding("", "", Severity.WARNING,
                  tr("{n} layer(s) are stored outside the project folder", n=len(outside)),
                  tr("They open on this computer, but they will be missing if the project folder is shared, "
                     "synchronised or copied elsewhere. Folders: {folders}. Use the Share tab to build a "
                     "package that includes them, or move the data into the project folder.", folders=lines),
                  [lyr.id for lyr in outside])


@check("SRC-05", "sources", "Online service: the project needs a connection")
def remote_layers(ctx):
    remote = [lyr for lyr in ctx.layers if lyr.is_remote and lyr.is_valid]
    if remote:
        names = ", ".join(f"« {lyr.name} »" for lyr in remote[:5]) + (" ..." if len(remote) > 5 else "")
        yield Finding("", "", Severity.INFO, tr("{n} layer(s) come from online services", n=len(remote)),
                      tr("{names}. They will be empty without an Internet connection.", names=names),
                      [lyr.id for lyr in remote])


@check("SRC-06", "sources", "Database password stored in the project")
def stored_passwords(ctx):
    for lyr in ctx.layers:
        if lyr.has_password:
            yield Finding("", "", Severity.WARNING, tr("« {name} » stores a database password in the project", name=lyr.name),
                          tr("Anyone who receives the project file can read it. Use a QGIS authentication "
                             "configuration instead (Layer properties > Source)."), [lyr.id])
