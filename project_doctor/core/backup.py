"""Copie de sauvegarde du fichier projet avant toute réparation."""

import datetime as dt
import os
import re
import shutil

BACKUP_DIR = ".project_doctor_backups"
KEEP = 20          # copies gardées par projet


def backup_project(project_path: str) -> str:
    """Copie le fichier projet enregistré dans un sous-dossier horodaté. Renvoie le chemin de la copie,
    ou une chaîne vide si le projet n'a jamais été enregistré.

    La copie reflète le dernier enregistrement : les modifications non enregistrées n'y sont pas.
    """
    if not project_path or not os.path.isfile(project_path):
        return ""
    folder = os.path.join(os.path.dirname(project_path), BACKUP_DIR)
    os.makedirs(folder, exist_ok=True)
    base, ext = os.path.splitext(os.path.basename(project_path))
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest, i = os.path.join(folder, f"{base}_{stamp}{ext}"), 1
    while os.path.exists(dest):       # horloge Windows peu précise : deux copies dans la même milliseconde
        dest = os.path.join(folder, f"{base}_{stamp}-{i}{ext}")
        i += 1
    shutil.copy2(project_path, dest)
    prune(folder, base, ext)
    return dest


def prune(folder: str, base: str, ext: str, keep: int = KEEP):
    """Supprime les copies les plus anciennes de ce projet au-delà de ``keep``."""
    pat = re.compile(re.escape(base) + r"_\d{8}-\d{6}-\d{6}(-\d+)?" + re.escape(ext) + "$")
    mine = sorted(f for f in os.listdir(folder) if pat.match(f))
    for old in mine[:-keep]:
        os.remove(os.path.join(folder, old))
