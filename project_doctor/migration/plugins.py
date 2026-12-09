"""Plugins installés sur le poste et plugins utilisés par le projet, comparés au flux QGIS 4."""

import configparser
import os
import re
import zipfile
# XML lu : fichiers projet locaux de l'utilisateur
import xml.etree.ElementTree as ET  # nosec B405
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set

from qgis.core import QgsApplication, QgsSettings

from ..i18n import N_, tr
from .feed import FeedPlugin

# Alternatives connues pour des plugins absents du flux QGIS 4 (vérifié sur le flux du 08/12/2026).
ALTERNATIVES = {
    "changedatasource": N_("Use « Change Data Source… » in the layer context menu (built into QGIS) "
                           "or the relink repairs of the Diagnosis tab."),
    "qpackage": N_("Use the Share tab of Project Doctor, or Project Packager, QPackageQGZ or Geopacker, "
                   "which are published for QGIS 4."),
    "spatialdatapackageexport": N_("Use the Share tab of Project Doctor or the « Package layers » Processing "
                                   "algorithm."),
}

CORE, PUBLISHED, NOT_PUBLISHED, LOCAL_QT6, UNKNOWN = (
    N_("ships with QGIS"), N_("published"), N_("not published"), N_("not on plugins.qgis.org, declares Qt6 support"),
    N_("unknown"))


@dataclass
class InstalledPlugin:
    id: str                       # nom du dossier
    name: str
    version: str
    path: str
    core: bool = False
    enabled: bool = False
    qgis_max: str = ""
    supports_qt6: Optional[bool] = None


@dataclass
class PluginStatus:
    id: str
    name: str
    version: str
    used: bool
    enabled: bool
    status: str
    detail: str = ""
    alternative: str = ""

    @property
    def at_risk(self) -> bool:
        return self.status == NOT_PUBLISHED


def _read_metadata(folder: str) -> Dict[str, str]:
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(os.path.join(folder, "metadata.txt"), encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError, OSError):
        return {}
    return dict(cp["general"]) if cp.has_section("general") else {}


def plugin_dirs():
    """(dossiers des plugins de l'utilisateur, dossier des plugins fournis avec QGIS)."""
    try:
        from qgis import utils
        user = list(utils.plugin_paths)
        system = utils.sys_plugin_path
    except Exception:
        user = [os.path.join(QgsApplication.qgisSettingsDirPath(), "python", "plugins")]
        system = os.path.join(QgsApplication.pkgDataPath(), "python", "plugins")
    return [d for d in user if d and os.path.normcase(d) != os.path.normcase(system or "")], system


def installed_plugins(user_dirs: Optional[Iterable[str]] = None, system_dir: Optional[str] = None,
                      settings: Optional[QgsSettings] = None) -> List[InstalledPlugin]:
    if user_dirs is None and system_dir is None:
        user_dirs, system_dir = plugin_dirs()
    settings = settings or QgsSettings()
    out, seen = [], set()
    sources = [(d, False) for d in (user_dirs or [])] + ([(system_dir, True)] if system_dir else [])
    for folder, core in sources:
        if not folder or not os.path.isdir(folder):
            continue
        for entry in sorted(os.listdir(folder)):
            path = os.path.join(folder, entry)
            if entry.startswith((".", "__")) or not os.path.isfile(os.path.join(path, "__init__.py")):
                continue
            if entry.lower() in seen:            # un plugin utilisateur masque le plugin système de même nom
                continue
            seen.add(entry.lower())
            md = _read_metadata(path)
            qt6 = md.get("supportsqt6")
            out.append(InstalledPlugin(
                id=entry, name=md.get("name", entry), version=md.get("version", ""), path=path, core=core,
                enabled=core or _enabled(settings, entry), qgis_max=md.get("qgismaximumversion", ""),
                supports_qt6=None if qt6 is None else qt6.strip().lower() in ("true", "yes", "1")))
    return out


def _enabled(settings: QgsSettings, pid: str) -> bool:
    v = settings.value(f"PythonPlugins/{pid}", False)
    return v is True or str(v).lower() == "true"


def _key(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def project_xml(project_file: str) -> Optional[ET.Element]:
    if not project_file or not os.path.isfile(project_file):
        return None
    try:
        if project_file.lower().endswith(".qgz"):
            with zipfile.ZipFile(project_file) as zf:
                name = next((n for n in zf.namelist() if n.lower().endswith(".qgs")), None)
                if name is None:
                    return None
                return ET.fromstring(zf.read(name))  # nosec B314
        return ET.parse(project_file).getroot()  # nosec B314
    except (ET.ParseError, zipfile.BadZipFile, OSError):
        return None


def project_scopes(root: ET.Element) -> Set[str]:
    """Noms sous lesquels les plugins rangent leurs réglages dans le projet : sections de <properties>
    et préfixes des propriétés personnalisées des couches."""
    keys = set()
    props = root.find("properties")
    if props is not None:
        keys |= {child.tag for child in props}
    for opt in root.iter("Option"):
        name = opt.get("name") or ""
        if "/" in name:
            keys.add(name.split("/")[0])
    for prop in root.iter("property"):                 # ancien format des propriétés de couche
        k = prop.get("key") or ""
        if "/" in k:
            keys.add(k.split("/")[0])
    return {k for k in keys if k}


def plugins_used_by_project(project_file: str, installed: Iterable[InstalledPlugin]) -> Set[str]:
    root = project_xml(project_file)
    if root is None:
        return set()
    scopes = {_key(s) for s in project_scopes(root)}
    return {p.id for p in installed if not p.core and _key(p.id) in scopes}


def _metadata_note(p: InstalledPlugin) -> str:
    notes = []
    if p.qgis_max:
        try:
            if int(p.qgis_max.split(".")[0]) < 4:
                notes.append(tr("its metadata limits it to QGIS {v}", v=p.qgis_max))
        except ValueError:
            pass
    if p.supports_qt6 is False:
        notes.append(tr("its metadata does not declare Qt6 support"))
    return "; ".join(notes)


def assess(installed: Iterable[InstalledPlugin], used: Set[str],
           feed: Optional[Dict[str, FeedPlugin]], target: str) -> List[PluginStatus]:
    out = []
    for p in installed:
        st = PluginStatus(p.id, p.name, p.version, p.id in used, p.enabled, UNKNOWN)
        fp = feed.get(p.id.lower()) if feed is not None else None
        if p.core:
            st.status = CORE
        elif feed is None:
            st.status = UNKNOWN
            st.detail = _metadata_note(p)
        elif fp is not None:
            st.status = PUBLISHED
            st.detail = tr("version {version} for QGIS {v}", version=fp.version, v=target)
            if fp.experimental:
                st.detail += " " + tr("(experimental)")
            if fp.deprecated:
                st.detail += ", " + tr("marked deprecated")
            if p.version and fp.version and p.version != fp.version:
                st.detail += "; " + tr("installed {version}, update it before migrating", version=p.version)
        elif p.supports_qt6:
            st.status = LOCAL_QT6
        else:
            st.status = NOT_PUBLISHED
            st.detail = _metadata_note(p)
            st.alternative = ALTERNATIVES.get(p.id.lower(), "")
        out.append(st)
    order = {NOT_PUBLISHED: 0, UNKNOWN: 1, LOCAL_QT6: 2, PUBLISHED: 3, CORE: 4}
    out.sort(key=lambda s: (not s.used, order.get(s.status, 9), not s.enabled, s.name.lower()))
    return out
