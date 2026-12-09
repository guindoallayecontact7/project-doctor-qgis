"""Registre des contrôles.

Un contrôle est une fonction ``(ctx: ProjectContext) -> Iterable[Finding]`` déclarée avec
``@check``. Ajouter un contrôle ne demande aucune modification ailleurs : il suffit que son
module soit importé par ``checks/__init__.load_all()``.
"""

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List

from ..i18n import N_
from .model import Finding

THEMES = {                              # traduits à l'affichage avec tr()
    "sources": N_("Data sources"),
    "cartography": N_("Cartography"),
    "crs": N_("Coordinate reference systems"),
    "performance": N_("Performance"),
    "quality": N_("Data quality"),
    "extensions": N_("Plugins and processing"),
    "project": N_("Project"),
}


@dataclass
class CheckSpec:
    code: str
    theme: str
    description: str
    func: Callable[..., Iterable[Finding]]
    slow: bool = False


_REGISTRY: Dict[str, CheckSpec] = {}


def check(code: str, theme: str, description: str, slow: bool = False):
    if theme not in THEMES:
        raise ValueError(f"Thème inconnu : {theme}")

    def deco(func):
        if code in _REGISTRY and _REGISTRY[code].func is not func:
            raise ValueError(f"Code de contrôle déjà utilisé : {code}")
        _REGISTRY[code] = CheckSpec(code, theme, description, func, slow)
        return func
    return deco


def all_checks() -> List[CheckSpec]:
    return [_REGISTRY[k] for k in sorted(_REGISTRY)]
