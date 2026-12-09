"""Traduction des textes de l'extension.

Les textes sont écrits en anglais dans le code et passent par ``tr``. La traduction française est
dans ``fr.py`` (dictionnaire texte anglais -> texte français). La langue suit celle de l'interface
de QGIS ; la variable d'environnement PROJECT_DOCTOR_LANG la force (tests, captures).

Un test vérifie que chaque texte passé à ``tr`` a sa traduction et les mêmes champs {nom}.
"""

import os

_LANG = None


def language() -> str:
    global _LANG
    if _LANG is None:
        code = os.environ.get("PROJECT_DOCTOR_LANG", "")
        if not code:
            try:
                from qgis.core import QgsApplication
                code = QgsApplication.locale() or ""
            except Exception:
                code = ""
        _LANG = "fr" if code.lower().startswith("fr") else "en"
    return _LANG


def set_language(code: str):
    """Force la langue (« en » ou « fr ») ; ``""`` revient au réglage de QGIS."""
    global _LANG
    _LANG = None if not code else ("fr" if code.lower().startswith("fr") else "en")


def tr(text: str, **values) -> str:
    if language() == "fr":
        from .fr import FR
        text = FR.get(text, text)
    return text.format(**values) if values else text


def N_(text: str) -> str:
    """Marque un texte à traduire plus tard (constantes) : la traduction se fait à l'affichage avec tr(variable)."""
    return text
