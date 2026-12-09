"""Recherche de fichiers de remplacement pour les couches dont la source est introuvable,
et réaffectation de la source."""

import os
import re
from typing import Iterable, List

MAX_FILES = 50000          # limite de fichiers parcourus par recherche
SKIP_DIRS = {".git", "__pycache__", "node_modules", "$RECYCLE.BIN", "System Volume Information", ".project_doctor_backups"}


def search_roots(project_dir: str, missing_path: str, extra: Iterable[str] = ()) -> List[str]:
    """Dossiers explorés, du plus probable au moins probable : dossiers choisis par l'utilisateur,
    dossier du projet, son parent, puis l'ancien dossier du fichier s'il existe encore."""
    roots = [d for d in extra if d]
    if project_dir:
        roots += [project_dir, os.path.dirname(project_dir)]
    old = os.path.dirname(missing_path)
    if old and os.path.isdir(old):
        roots.append(old)
    seen, out = set(), []
    for r in roots:
        n = os.path.normcase(os.path.abspath(r))
        if n not in seen and os.path.isdir(r):
            seen.add(n)
            out.append(r)
    return out


def find_candidates(missing_path: str, roots: Iterable[str], max_files: int = MAX_FILES) -> List[str]:
    """Fichiers portant le même nom (sans tenir compte de la casse) que le fichier manquant."""
    # séparateurs \ et / : un projet enregistré sous Windows garde des chemins « X:\... »
    # que os.path.basename ne coupe pas sous Linux ou macOS
    target = re.split(r"[\\/]", missing_path or "")[-1].lower()
    if not target:
        return []
    found, seen, scanned = [], set(), 0
    for root in roots:
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            scanned += len(files)
            for f in files:
                if f.lower() == target:
                    p = os.path.normpath(os.path.join(folder, f))
                    key = os.path.normcase(p)
                    if key not in seen:
                        seen.add(key)
                        found.append(p)
            if scanned > max_files:
                return found
    return found


def replace_path_in_source(source: str, old_path: str, new_path: str) -> str:
    """Remplace le chemin dans l'URI en gardant les options (|layername=..., etc.)."""
    old_variants = {old_path, old_path.replace("\\", "/"), old_path.replace("/", "\\")}
    for v in sorted(old_variants, key=len, reverse=True):
        if v and v in source:
            return source.replace(v, new_path.replace("\\", "/"))
    if "|" in source:
        return new_path.replace("\\", "/") + source[source.index("|"):]
    return new_path.replace("\\", "/")


def relink_layer(layer, new_path: str, old_path: str) -> bool:
    """Change la source de la couche. Renvoie True si la couche devient valide."""
    from qgis.core import QgsDataProvider
    new_source = replace_path_in_source(layer.source(), old_path, new_path)
    options = QgsDataProvider.ProviderOptions()
    layer.setDataSource(new_source, layer.name(), layer.providerType(), options)
    return layer.isValid()
