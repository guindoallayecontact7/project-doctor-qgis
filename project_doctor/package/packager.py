"""Empaquetage d'un projet pour le partage : dossier ou ZIP contenant le projet, ses données,
ses SVG et images, et un README.

Le projet ouvert n'est jamais modifié : le fichier enregistré est relu dans un second QgsProject,
dont on change les sources avant de l'écrire dans le paquet. Le paquet est ensuite rouvert et
diagnostiqué.
"""

import datetime as _dt
import os
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from qgis.core import Qgis, QgsDataProvider, QgsProject, QgsVectorFileWriter, QgsVectorLayer

from .. import __version__
from ..core.context import _layer_info, build_context, strip_password
from ..core.model import Report, Severity
from ..core.runner import run_checks
from ..fixes.assets import set_asset_path, unique_target
from ..fixes.relink import replace_path_in_source
from ..i18n import N_, tr

DATA_DIR = "data"
ASSET_DIR = "symbols"
README = "README.txt"
# fichiers compagnons copiés avec le fichier principal (même nom, autre extension)
SIDECARS = (".shx", ".dbf", ".prj", ".cpg", ".qix", ".sbn", ".sbx", ".fix", ".shp.xml", ".qmd", ".qml",
            ".tfw", ".tifw", ".wld", ".jgw", ".pgw", ".pngw", ".j2w", ".aux.xml")
SUFFIXES = (".aux.xml", ".ovr", ".msk", ".xml")      # ajoutés au nom complet : carte.tif.aux.xml

# statuts des couches dans le paquet
COPIED, CONVERTED, ONLINE, DATABASE, MISSING, OTHER = (
    N_("copied"), N_("converted to GeoPackage"), N_("online service, not copied"), N_("database, not copied"),
    N_("source not found, not included"), N_("not copied"))

# formes du résumé, accordées au nombre (« 108 copiée » sinon en français)
SUMMARY_FORMS = {
    COPIED: N_("{n} copied"), CONVERTED: N_("{n} converted to GeoPackage"),
    ONLINE: N_("{n} online service(s), not copied"), DATABASE: N_("{n} from a database, not copied"),
    MISSING: N_("{n} with a missing source, not included"), OTHER: N_("{n} not copied"),
}


@dataclass
class PackageOptions:
    destination: str               # dossier parent (mode dossier) ou fichier .zip
    as_zip: bool = False
    single_gpkg: bool = False      # couches vecteur converties dans un seul GeoPackage
    include_assets: bool = True    # SVG et images des styles et mises en page
    strip_passwords: bool = True
    name: str = ""                 # nom du paquet, par défaut celui du projet


@dataclass
class LayerEntry:
    name: str
    status: str
    original: str                  # source d'origine, mot de passe retiré
    packaged: str = ""             # chemin relatif dans le paquet


@dataclass
class PackageResult:
    ok: bool
    message: str
    path: str = ""
    layers: List[LayerEntry] = field(default_factory=list)
    files: int = 0
    size: int = 0
    warnings: List[str] = field(default_factory=list)
    report: Optional[Report] = None
    invalid_layers: List[str] = field(default_factory=list)

    @property
    def blocking(self) -> int:
        return self.report.count(Severity.BLOCKING) if self.report else 0


# ---------------------------------------------------------------- fichiers

def _norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(p)))


def _inside(path: str, folder: str) -> bool:
    return bool(folder) and _norm(path).startswith(_norm(folder) + os.sep)


def _unique_dir(parent: str, name: str) -> str:
    target, i = os.path.join(parent, name), 2
    while os.path.exists(target):
        target = os.path.join(parent, f"{name}_{i}")
        i += 1
    return target


def _split_name(filename: str):
    """« ilots.shp » -> (« ilots », « .shp ») ; « carte.shp.xml » est géré par les compagnons."""
    return os.path.splitext(filename)


def _companions(path: str) -> List[str]:
    folder, name = os.path.split(path)
    stem, _ = _split_name(name)
    wanted = {(stem + s).lower() for s in SIDECARS} | {(name + s).lower() for s in SUFFIXES}
    wanted.discard(name.lower())
    try:
        return [os.path.join(folder, f) for f in os.listdir(folder) if f.lower() in wanted]
    except OSError:
        return []


def _free_stem(folder: str, stem: str, ext: str) -> str:
    candidate, i = stem, 2
    while os.path.exists(os.path.join(folder, candidate + ext)):
        candidate = f"{stem}_{i}"
        i += 1
    return candidate


class _Copier:
    """Copie les fichiers de données une seule fois, en gardant les fichiers compagnons."""

    def __init__(self, workdir: str, project_dir: str):
        self.workdir = workdir
        self.project_dir = project_dir
        self.done: Dict[str, str] = {}

    def target_for(self, path: str) -> str:
        if _inside(path, self.project_dir) and not _inside(path, self.workdir):
            return os.path.join(self.workdir, os.path.relpath(path, self.project_dir))
        folder = os.path.join(self.workdir, DATA_DIR)
        stem, ext = _split_name(os.path.basename(path))
        return os.path.join(folder, _free_stem(folder, stem, ext) + ext)

    def copy(self, path: str) -> str:
        key = _norm(path)
        if key in self.done:
            return self.done[key]
        target = self.target_for(path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isdir(path):                      # FileGDB et autres formats en dossier
            shutil.copytree(path, target)
        else:
            shutil.copy2(path, target)
            old_stem = _split_name(os.path.basename(path))[0]
            new_stem = _split_name(os.path.basename(target))[0]
            for comp in _companions(path):
                cname = os.path.basename(comp)
                shutil.copy2(comp, os.path.join(os.path.dirname(target), new_stem + cname[len(old_stem):]))
        self.done[key] = target
        return target


def _table_name(name: str, used: set) -> str:
    base = re.sub(r"[^\w]+", "_", name, flags=re.UNICODE).strip("_").lower() or "layer"
    t, i = base, 2
    while t in used:
        t = f"{base}_{i}"
        i += 1
    used.add(t)
    return t


def _write_gpkg(layer, gpkg: str, table: str, transform_context) -> str:
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = table
    opts.actionOnExistingFile = (QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
                                 if os.path.exists(gpkg) else QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile)
    err = QgsVectorFileWriter.writeAsVectorFormatV3(layer, gpkg, transform_context, opts)
    if err[0] != QgsVectorFileWriter.WriterError.NoError:
        raise RuntimeError(err[1] or "GeoPackage writing failed")
    return f"{gpkg}|layername={table}"


def _set_source(layer, source: str, provider: str):
    layer.setDataSource(source, layer.name(), provider, QgsDataProvider.ProviderOptions())


def _folder_stats(folder: str):
    n, size = 0, 0
    for root, _dirs, files in os.walk(folder):
        for f in files:
            n += 1
            size += os.path.getsize(os.path.join(root, f))
    return n, size


def human_size(n: int) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024.0
    return str(n)


# ---------------------------------------------------------------- étapes

def _package_layers(copy: QgsProject, live: QgsProject, opts: PackageOptions, copier: _Copier,
                    gpkg: str, warnings: List[str]) -> List[LayerEntry]:
    entries, used = [], set()
    tctx = copy.transformContext()
    for layer in list(copy.mapLayers().values()):
        info = _layer_info(layer)
        original = strip_password(layer.source())
        entry = LayerEntry(layer.name(), OTHER, original)
        entries.append(entry)
        try:
            if info.is_memory:
                src = live.mapLayer(layer.id())
                if not isinstance(src, QgsVectorLayer) or not src.isValid():
                    entry.status = MISSING
                    continue
                new = _write_gpkg(src, gpkg, _table_name(layer.name(), used), tctx)
                _set_source(layer, new, "ogr")
                entry.status, entry.packaged = CONVERTED, gpkg
            elif info.is_remote:
                entry.status = ONLINE
            elif info.is_database:
                entry.status = DATABASE
                if info.has_password and opts.strip_passwords:
                    _set_source(layer, strip_password(layer.source()), layer.providerType())
            elif not info.path or not os.path.exists(info.path):
                entry.status = MISSING if info.path or not layer.isValid() else OTHER
            elif opts.single_gpkg and isinstance(layer, QgsVectorLayer) and layer.isValid():
                new = _write_gpkg(layer, gpkg, _table_name(layer.name(), used), tctx)
                _set_source(layer, new, "ogr")
                entry.status, entry.packaged = CONVERTED, gpkg
            else:
                target = copier.copy(info.path)
                _set_source(layer, replace_path_in_source(layer.source(), info.path, target), layer.providerType())
                entry.status, entry.packaged = COPIED, target
                if not layer.isValid():
                    warnings.append(tr('« {name} » was copied but QGIS could not reopen the copy.', name=layer.name()))
        except Exception as e:  # une couche en échec ne doit pas arrêter le paquet
            entry.status = tr("error: {error}", error=e)
            warnings.append(f"« {layer.name()} »: {e}")
        if entry.packaged:
            entry.packaged = os.path.relpath(entry.packaged, copier.workdir).replace("\\", "/")
    return entries


def _package_assets(copy: QgsProject, copier: _Copier, warnings: List[str]) -> int:
    n = 0
    seen = {}
    for a in build_context(copy, geometry_limit=0, probe_index=False).assets:
        if not a.resolved:
            warnings.append(tr('Image not found, not included: {stored} ({where})', stored=a.stored, where=a.where))
            continue
        if a.in_library:
            continue
        key = _norm(a.resolved)
        if key not in seen:
            if _inside(a.resolved, copier.project_dir):
                target = os.path.join(copier.workdir, os.path.relpath(a.resolved, copier.project_dir))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                if not os.path.exists(target):
                    shutil.copy2(a.resolved, target)
            else:
                folder = os.path.join(copier.workdir, ASSET_DIR)
                os.makedirs(folder, exist_ok=True)
                target = unique_target(folder, a.resolved)
                if not os.path.exists(target):
                    shutil.copy2(a.resolved, target)
            seen[key] = target
            n += 1
        set_asset_path([a.stored, a.resolved], seen[key], copy)
    return n


def _readme(name: str, project_file: str, entries: List[LayerEntry], fonts: List[str],
            warnings: List[str], opts: PackageOptions) -> str:
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [tr("Project package: {name}", name=name), "",
             tr("Created on {date} with QGIS {qgis} and Project Doctor {version}.", date=now, qgis=Qgis.version(),
                version=__version__),
             tr("Open {file} in QGIS. All paths are relative: keep the folder structure as it is.", file=project_file),
             ""]
    lines.append(tr('Layers'))
    for e in entries:
        where = f" -> {e.packaged}" if e.packaged else ""
        lines.append(f"- {e.name}: {tr(e.status)}{where}")
        lines.append(tr('    original source: {original}', original=e.original))
    outside = [e for e in entries if e.status in (ONLINE, DATABASE)]
    if outside:
        lines += ["", tr("Layers that need a connection on the receiving computer:")]
        lines += [f"- {e.name} ({tr(e.status)})" for e in outside]
        if opts.strip_passwords and any(e.status == DATABASE for e in entries):
            lines.append(tr('Database passwords were removed from the package: QGIS will ask for them.'))
    if fonts:
        lines += ["", tr("Fonts used by labels, symbols and layouts (install them if they are missing):")]
        lines += [f"- {f}" for f in fonts]
    if warnings:
        lines += ["", tr("Warnings")] + [f"- {w}" for w in warnings]
    return "\n".join(lines) + "\n"


PASSWORD_RE = re.compile(r"""\s?password=(?:'(?:[^'\\]|\\.)*'|&apos;.*?&apos;|"(?:[^"\\]|\\.)*"|&quot;.*?&quot;|[^\s"'&<]+)""")


def scrub_passwords(text: str) -> str:
    """Retire tout « password=... » des sources. QGIS garde le XML d'origine des couches qu'il n'a pas
    pu ouvrir : changer la source ne suffit pas, on nettoie donc aussi le fichier écrit."""
    return PASSWORD_RE.sub("", text)


def _scrub_project_file(path: str):
    if path.lower().endswith(".qgz"):
        tmp = path + ".part"
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename.lower().endswith(".qgs"):
                    data = scrub_passwords(data.decode("utf-8")).encode("utf-8")
                dst.writestr(item, data)
        os.replace(tmp, path)
    else:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(scrub_passwords(text))


def _check_package(project_file: str):
    chk = QgsProject()
    try:
        chk.read(project_file)
        invalid = [lyr.name() for lyr in chk.mapLayers().values() if not lyr.isValid()]
        # ni lecture des entités ni sondage de l'index : OGR garderait le fichier ouvert dans
        # son pool (verrou Windows) ; géométries et index ne changent pas à la copie.
        report = run_checks(build_context(chk, geometry_limit=0, probe_index=False))
    finally:
        chk.clear()            # libère les fichiers (Windows) avant le ZIP
    return report, invalid


def _zip(folder: str, zip_path: str):
    root = os.path.basename(folder)
    tmp = zip_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for base, _dirs, files in os.walk(folder):
            for f in files:
                full = os.path.join(base, f)
                zf.write(full, os.path.join(root, os.path.relpath(full, folder)))
    os.replace(tmp, zip_path)


# ---------------------------------------------------------------- point d'entrée

def package_project(opts: PackageOptions, project: QgsProject = None,
                    progress: Optional[Callable[[str], None]] = None) -> PackageResult:
    project = project or QgsProject.instance()
    say = progress or (lambda _m: None)
    src = project.fileName()
    if not src or not os.path.isfile(src):
        return PackageResult(False, tr('Save the project first: the package is made from the saved file.'))
    if project.isDirty():
        return PackageResult(False, tr('The project has unsaved changes. Save it first.'))
    if not opts.destination:
        return PackageResult(False, tr('No destination chosen.'))
    name = opts.name or os.path.splitext(os.path.basename(src))[0]
    project_dir = os.path.dirname(src)

    tmp_root = None
    if opts.as_zip:
        tmp_root = tempfile.mkdtemp(prefix="project_doctor_")
        workdir = os.path.join(tmp_root, name)
    else:
        if not os.path.isdir(opts.destination):
            return PackageResult(False, tr('Folder not found: {destination}', destination=opts.destination))
        workdir = _unique_dir(opts.destination, name)
    os.makedirs(workdir)

    warnings: List[str] = []
    copy = QgsProject()
    try:
        say(tr('Reading the saved project…'))
        if not copy.read(src):
            return PackageResult(False, tr('QGIS could not read {src}: {error}', src=src, error=copy.error()))
        copier = _Copier(workdir, project_dir)
        gpkg = os.path.join(workdir, DATA_DIR, f"{name}_layers.gpkg")
        os.makedirs(os.path.dirname(gpkg), exist_ok=True)
        say(tr('Copying data…'))
        entries = _package_layers(copy, project, opts, copier, gpkg, warnings)
        if opts.include_assets:
            say(tr('Copying SVG and images…'))
            _package_assets(copy, copier, warnings)
        light = build_context(copy, geometry_limit=0, probe_index=False)
        fonts = sorted({f.family for f in light.fonts if f.family}, key=str.lower)
        copy.setFilePathStorage(Qgis.FilePathType.Relative)
        project_file = os.path.join(workdir, os.path.basename(src))
        say(tr('Writing the project…'))
        if not copy.write(project_file):
            return PackageResult(False, tr('The packaged project could not be written: {error}', error=copy.error()))
    finally:
        copy.clear()
    if opts.strip_passwords:
        _scrub_project_file(project_file)
    data_dir = os.path.join(workdir, DATA_DIR)
    if os.path.isdir(data_dir) and not os.listdir(data_dir):
        os.rmdir(data_dir)

    with open(os.path.join(workdir, README), "w", encoding="utf-8") as fh:
        fh.write(_readme(name, os.path.basename(src), entries, fonts, warnings, opts))

    say(tr('Checking the package…'))
    report, invalid = _check_package(project_file)
    files, size = _folder_stats(workdir)
    final = workdir
    if opts.as_zip:
        say(tr('Compressing…'))
        try:
            _zip(workdir, opts.destination)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)
        final = opts.destination
        size = os.path.getsize(final)
    res = PackageResult(True, "", final, entries, files, size, warnings, report, invalid)
    res.message = summary(res)
    return res


def summary(res: PackageResult) -> str:
    if not res.ok:
        return res.message
    counts = {}
    for e in res.layers:
        counts[e.status] = counts.get(e.status, 0) + 1
    parts = [tr(SUMMARY_FORMS.get(s, N_("{n} not copied")), n=n) for s, n in counts.items()]
    msg = tr("Package created: {path} ({files} files, {size}). Layers: {layers}.", path=res.path, files=res.files,
             size=human_size(res.size), layers=", ".join(parts))
    if res.invalid_layers:
        msg += " " + tr("{n} layer(s) do not open in the package: {layers}.", n=len(res.invalid_layers),
                        layers=", ".join(res.invalid_layers))
    elif res.report is not None:
        msg += " " + tr("The packaged project opens without broken layers.")
    return msg
