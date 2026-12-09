"""Objets du diagnostic : niveaux, résultats, réparations, rapport.

Ce module n'importe rien de QGIS : il reste testable sans QGIS.
"""

import datetime as _dt
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Callable, List, Optional


class Severity(IntEnum):
    INFO = 0
    WARNING = 1
    BLOCKING = 2

    @property
    def label(self) -> str:
        from ..i18n import tr
        return {0: tr("Information"), 1: tr("Warning"), 2: tr("Must fix")}[int(self)]


@dataclass
class FixResult:
    ok: bool
    message: str
    undo: Optional[Callable[[], "FixResult"]] = None   # annulation de cette réparation, si possible


@dataclass
class Choice:
    """Valeur à demander à l'utilisateur avant d'appliquer une réparation.

    kind : « font » (police installée), « option » (une valeur de ``options``),
    « file » (fichier existant, filtre ``file_filter``).
    """
    kind: str
    prompt: str
    options: List[str] = field(default_factory=list)
    default: str = ""
    file_filter: str = ""


@dataclass
class Fix:
    """Réparation proposée. ``apply`` s'exécute dans le fil principal de QGIS ; si ``choice`` est
    renseigné, elle reçoit la valeur choisie en argument."""
    label: str
    apply: Callable[..., FixResult]
    needs_confirmation: bool = True
    safe_for_batch: bool = False  # utilisable par « Tout réparer » (avec choice.default si choix)
    choice: Optional[Choice] = None


@dataclass
class Finding:
    code: str
    theme: str
    severity: Severity
    title: str
    detail: str = ""
    objects: List[str] = field(default_factory=list)   # identifiants de couches ou noms de mises en page
    fix: Optional[Fix] = None


@dataclass
class Report:
    project_path: str
    qgis_version: str
    plugin_version: str
    started: _dt.datetime = field(default_factory=_dt.datetime.now)
    findings: List[Finding] = field(default_factory=list)
    checks_run: List[str] = field(default_factory=list)
    checks_failed: List[tuple] = field(default_factory=list)   # (code, message d'erreur)

    def count(self, severity: Severity) -> int:
        return sum(1 for f in self.findings if f.severity == severity)

    @property
    def passed(self) -> int:
        """Contrôles exécutés sans aucun résultat."""
        with_result = {f.code for f in self.findings}
        failed = {c for c, _ in self.checks_failed}
        return sum(1 for c in self.checks_run if c not in with_result and c not in failed)

    def sorted_findings(self) -> List[Finding]:
        return sorted(self.findings, key=lambda f: (f.theme, -int(f.severity), f.code, f.title))
