"""Analyse statique de scripts PyQGIS : appels Qt5 connus pour ne plus fonctionner avec Qt6 (QGIS 4).

Le code n'est jamais exécuté : il est lu avec le module ast. Seuls les modules qgis.* sont importés,
pour savoir si un nom comme Qt.AlignLeft est une énumération à qualifier.
"""

import ast
import importlib
import os
from dataclasses import dataclass
from typing import Iterable, List, Optional

from qgis.core import QgsApplication

from ..i18n import N_, tr

QT6 = None   # calculé à la première utilisation

REMOVED_NAMES = {
    "QRegExp": N_("QRegExp no longer exists in Qt6: use QRegularExpression."),
    "QRegExpValidator": N_("QRegExpValidator no longer exists in Qt6: use QRegularExpressionValidator."),
    "QDesktopWidget": N_("QDesktopWidget no longer exists in Qt6: use QScreen (QApplication.primaryScreen())."),
    "qApp": N_("qApp no longer exists in PyQt6: use QApplication.instance() or QgsApplication.instance()."),
}
REMOVED_MODULES = {
    "QtWebKit": N_("Qt WebKit is not available in QGIS 4: use QtWebEngine or open the page in a browser."),
    "QtWebKitWidgets": N_("Qt WebKit is not available in QGIS 4: use QtWebEngine or open the page in a browser."),
    "QtXmlPatterns": N_("QtXmlPatterns no longer exists in Qt6."),
}
RENAMED_METHODS = {
    "exec_": N_("exec_() no longer exists in PyQt6: use exec()."),
    "print_": N_("print_() no longer exists in PyQt6: use print()."),
}
QVARIANT_TYPES = {"Int", "UInt", "LongLong", "ULongLong", "Double", "String", "Bool", "Date", "Time", "DateTime",
                  "List", "StringList", "Map", "ByteArray", "Invalid", "Char"}
SKIP_TYPES = {"function", "builtin_function_or_method", "method_descriptor", "pyqtBoundSignal", "pyqtSignal",
              "wrappertype", "sipwrappertype", "staticmethod", "classmethod", "property"}


@dataclass
class ScriptIssue:
    path: str
    line: int
    message: str


def _is_qt6() -> bool:
    global QT6
    if QT6 is None:
        try:
            from qgis.PyQt.QtCore import QT_VERSION_STR
            QT6 = QT_VERSION_STR.startswith("6")
        except ImportError:
            QT6 = False
    return QT6


def _qgis_module(module: str) -> Optional[str]:
    """Module équivalent sous qgis.* (PyQt5.QtCore -> qgis.PyQt.QtCore)."""
    if module == "qgis" or module.startswith("qgis."):
        return module
    for prefix in ("PyQt5.", "PyQt6."):
        if module.startswith(prefix):
            return "qgis.PyQt." + module[len(prefix):]
    return None


def _resolve(module: str, name: str):
    mod_name = _qgis_module(module)
    if not mod_name:
        return None
    try:
        mod = importlib.import_module(mod_name)
    except ImportError:
        return None
    return getattr(mod, name, None)


def _enum_name(cls, attr: str) -> str:
    """Nom de l'énumération qui contient ``attr``, ou "" si ce n'est pas une valeur d'énumération."""
    if not hasattr(cls, attr):
        return ""
    v = getattr(cls, attr)
    t = type(v)
    if t.__name__ in SKIP_TYPES or isinstance(v, type) or not isinstance(v, int):
        return ""
    ename = t.__name__
    if ename == attr or ename in ("int", "bool"):
        return ""
    if hasattr(cls, ename) and getattr(getattr(cls, ename), attr, None) is not None:
        return ename
    return next((a for a in dir(cls) if not a.startswith("_") and a != attr
                 and isinstance(getattr(cls, a, None), type)
                 and getattr(getattr(cls, a), attr, None) is not None), "")


def _enum_holding(cls, attr: str) -> str:
    """Sous Qt6, ``Qt.AlignLeft`` n'existe plus : chercher l'énumération imbriquée qui contient
    ``attr`` (``Qt.AlignmentFlag``) pour proposer le nom complet."""
    for a in dir(cls):
        if a.startswith("_"):
            continue
        try:
            sub = getattr(cls, a, None)
        # attribut illisible : on passe au suivant
        except Exception:  # nosec B112
            continue
        # sous PyQt6, chaque énumération est une classe enum qui liste ses valeurs dans __members__
        if isinstance(sub, type) and attr in getattr(sub, "__members__", {}):
            return a
    return ""


def scan_source(src: str, path: str = "<script>") -> List[ScriptIssue]:
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [ScriptIssue(path, e.lineno or 0, tr('The file cannot be read as Python 3 ({msg}).', msg=e.msg))]
    issues, imported = [], {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.startswith("PyQt5"):
                    issues.append(ScriptIssue(path, n.lineno, tr('import {name}: import from qgis.PyQt instead, which works with Qt5 and Qt6.', name=a.name)))
                last = a.name.split(".")[-1]
                if last in REMOVED_MODULES:
                    issues.append(ScriptIssue(path, n.lineno, tr(REMOVED_MODULES[last])))
        elif isinstance(n, ast.ImportFrom) and n.module:
            last = n.module.split(".")[-1]
            if n.module.startswith("PyQt5"):
                issues.append(ScriptIssue(path, n.lineno, tr('from {module} import …: import from {module2} instead, which works with Qt5 and Qt6.', module=n.module, module2=_qgis_module(n.module))))
            if last in REMOVED_MODULES:
                issues.append(ScriptIssue(path, n.lineno, tr(REMOVED_MODULES[last])))
            for a in n.names:
                if a.name in REMOVED_NAMES:
                    issues.append(ScriptIssue(path, n.lineno, tr(REMOVED_NAMES[a.name])))
                obj = _resolve(n.module, a.name)
                if obj is not None:
                    imported[a.asname or a.name] = obj
    qt6 = _is_qt6()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            if n.attr in RENAMED_METHODS:
                issues.append(ScriptIssue(path, n.lineno, tr(RENAMED_METHODS[n.attr])))
                continue
            if not isinstance(n.value, ast.Name):
                continue
            base = n.value.id
            if base == "QVariant" and n.attr in QVARIANT_TYPES:
                issues.append(ScriptIssue(path, n.lineno, tr('QVariant.{attr}: field and value types are written QMetaType.Type.{attr} in QGIS 4.', attr=n.attr)))
                continue
            if base not in imported or base == "QVariant":
                continue
            cls = imported[base]
            if not isinstance(cls, type):
                continue
            if qt6 and not hasattr(cls, n.attr):
                ename = _enum_holding(cls, n.attr)
                if ename:
                    issues.append(ScriptIssue(path, n.lineno, tr('{base}.{attr}: write {base}.{ename}.{attr} (Qt6 needs the enumeration name).', base=base, attr=n.attr, ename=ename)))
                else:
                    issues.append(ScriptIssue(path, n.lineno, tr('{base}.{attr} does not exist in this version of QGIS (Qt6).', base=base, attr=n.attr)))
                continue
            ename = _enum_name(cls, n.attr)
            if ename:
                issues.append(ScriptIssue(path, n.lineno, tr('{base}.{attr}: write {base}.{ename}.{attr} (Qt6 needs the enumeration name).', base=base, attr=n.attr, ename=ename)))
    uniq, seen = [], set()
    for i in sorted(issues, key=lambda x: (x.line, x.message)):
        if (i.line, i.message) not in seen:
            seen.add((i.line, i.message))
            uniq.append(i)
    return uniq


def scan_file(path: str) -> List[ScriptIssue]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return scan_source(fh.read(), path)
    except OSError as e:
        return [ScriptIssue(path, 0, tr('The file cannot be opened ({e}).', e=e))]


def python_files(folder: str, max_files: int = 2000) -> List[str]:
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith((".", "__"))]
        out += [os.path.join(root, f) for f in files if f.endswith(".py")]
        if len(out) >= max_files:
            break
    return sorted(out)[:max_files]


def profile_script_files(profile_dir: Optional[str] = None) -> List[str]:
    """Scripts du profil : scripts Processing, fonctions d'expression, startup.py."""
    profile_dir = profile_dir or QgsApplication.qgisSettingsDirPath()
    files = []
    for sub in (("processing", "scripts"), ("python", "expressions")):
        d = os.path.join(profile_dir, *sub)
        if os.path.isdir(d):
            files += python_files(d)
    startup = os.path.join(profile_dir, "python", "startup.py")
    if os.path.isfile(startup):
        files.append(startup)
    return files


def scan_files(paths: Iterable[str]) -> List[ScriptIssue]:
    out = []
    for p in paths:
        out += scan_file(p)
    return out


def project_macros(root) -> str:
    """Code des macros Python enregistrées dans le projet (élément XML racine du projet), ou ""."""
    if root is None:
        return ""
    node = root.find("properties/Macros/pythonCode")
    return (node.text or "") if node is not None else ""
