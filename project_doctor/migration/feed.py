"""Flux officiel des plugins publiés pour QGIS 4 (plugins.qgis.org), avec cache local de 7 jours.

Le téléchargement n'a lieu qu'à la demande de l'utilisateur ; hors ligne, le dernier flux enregistré
reste utilisable.
"""

import datetime as _dt
import os
# XML lu : flux public de plugins.qgis.org et fichiers projet locaux (expat ne charge pas d'entité externe)
import xml.etree.ElementTree as ET  # nosec B405
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

from qgis.core import Qgis, QgsApplication

from ..i18n import tr

FEED_URL = "https://plugins.qgis.org/plugins/plugins.xml?qgis={version}"
DEFAULT_TARGET = "4.4"           # prochaine version LTR
MAX_AGE_DAYS = 7


@dataclass
class FeedPlugin:
    id: str                      # nom du dossier du plugin, en minuscules
    name: str
    version: str
    experimental: bool = False
    deprecated: bool = False


def target_version() -> str:
    """Version visée : la version en cours sous QGIS 4, sinon la prochaine LTR."""
    v = Qgis.versionInt()
    if v >= 40000:
        return f"{v // 10000}.{(v // 100) % 100}"
    return DEFAULT_TARGET


def plugin_id_from_file(file_name: str) -> str:
    """Même règle que le gestionnaire d'extensions : « QuickWKT.3.4.zip » -> « quickwkt »."""
    return file_name.split(".")[0].strip().lower()


def parse_feed(data: bytes) -> Dict[str, FeedPlugin]:
    root = ET.fromstring(data)  # nosec B314
    out: Dict[str, FeedPlugin] = {}
    for node in root.iter("pyqgis_plugin"):
        fname = (node.findtext("file_name") or "").strip()
        pid = plugin_id_from_file(fname) if fname else node.get("name", "").lower()
        if not pid:
            continue
        p = FeedPlugin(pid, node.get("name", pid), node.get("version", ""),
                       (node.findtext("experimental") or "").strip().lower() == "true",
                       (node.findtext("deprecated") or "").strip().lower() == "true")
        old = out.get(pid)
        if old is None or (old.experimental and not p.experimental):
            out[pid] = p
    return out


def cache_path(version: str) -> str:
    folder = os.path.join(QgsApplication.qgisSettingsDirPath(), "project_doctor")
    return os.path.join(folder, f"plugins_qgis{version.replace('.', '')}.xml")


def download(url: str) -> bytes:
    from qgis.core import QgsBlockingNetworkRequest
    from qgis.PyQt.QtCore import QUrl
    from qgis.PyQt.QtNetwork import QNetworkRequest
    req = QgsBlockingNetworkRequest()
    err = req.get(QNetworkRequest(QUrl(url)), forceRefresh=True)
    if err != QgsBlockingNetworkRequest.ErrorCode.NoError:
        raise IOError(req.errorMessage() or "download failed")
    return bytes(req.reply().content())


def load_feed(version: Optional[str] = None, refresh: bool = False,
              fetch: Callable[[str], bytes] = download,
              cache_file: Optional[str] = None) -> Tuple[Optional[Dict[str, FeedPlugin]], str]:
    """Renvoie (plugins du flux ou None, phrase décrivant la provenance)."""
    version = version or target_version()
    path = cache_file or cache_path(version)
    age = None
    if os.path.isfile(path):
        age = _dt.datetime.now() - _dt.datetime.fromtimestamp(os.path.getmtime(path))
    note = ""
    if refresh or age is None or age > _dt.timedelta(days=MAX_AGE_DAYS):
        try:
            data = fetch(FEED_URL.format(version=version))
            plugins = parse_feed(data)          # vérifie le contenu avant de remplacer le cache
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            return plugins, tr("list of plugins for QGIS {v} downloaded today from plugins.qgis.org", v=version)
        except Exception as e:
            if age is None:
                return None, tr("the list of plugins for QGIS {v} could not be downloaded ({error})", v=version, error=e)
            note = " " + tr("(download failed: {error})", error=e)
    with open(path, "rb") as fh:
        plugins = parse_feed(fh.read())
    day = _dt.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")
    return plugins, tr("list of plugins for QGIS {v} saved on {day}", v=version, day=day) + note
