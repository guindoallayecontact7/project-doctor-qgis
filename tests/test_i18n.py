"""Traduction : chaque texte passé à tr() ou N_() a sa traduction française avec les mêmes champs."""
import ast
import os
import string
import unittest

from helpers import ROOT, start_qgis

start_qgis()

from project_doctor.i18n import set_language, tr  # noqa: E402
from project_doctor.i18n.fr import FR  # noqa: E402

PKG = os.path.join(ROOT, "project_doctor")


def texts():
    found = {}
    for d, _dirs, files in os.walk(PKG):
        for f in files:
            if not f.endswith(".py") or f == "fr.py":
                continue
            path = os.path.join(d, f)
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for n in ast.walk(tree):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("tr", "N_")
                        and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                    found.setdefault(n.args[0].value, f"{os.path.relpath(path, PKG)}:{n.lineno}")
    return found


def fields(text):
    return {name for _lit, name, _spec, _conv in string.Formatter().parse(text) if name}


class TestCatalog(unittest.TestCase):
    def tearDown(self):
        set_language("en")

    def test_every_text_translated(self):
        missing = {t: where for t, where in texts().items() if t not in FR}
        self.assertEqual(missing, {}, "\n".join(f"{w}: {t!r}" for t, w in missing.items()))

    def test_same_fields(self):
        bad = [k for k, v in FR.items() if fields(k) != fields(v)]
        self.assertEqual(bad, [])

    def test_no_unused_entries(self):
        unused = set(FR) - set(texts())
        self.assertEqual(unused, set())

    def test_french_rendering(self):
        set_language("fr")
        self.assertEqual(tr("« {name} » is empty", name="Routes"), "« Routes » est vide")
        self.assertEqual(tr("Apply {n} repair(s)?", n=2), "Appliquer 2 réparation(s) ?")
        self.assertEqual(tr("Same type (*{ext});;All files (*)", ext=".shp"), "Même type (*.shp);;Tous les fichiers (*)")
        self.assertIn("pèse 1.9 Go", tr("Its .shp or .dbf file weighs {gb:.1f} GB. Beyond 2 GB the file is damaged. "
                                        "A GeoPackage has no such limit.", gb=1.94))
        self.assertEqual(tr("{n} copied", n=108), "108 copiée(s)")
        set_language("en")
        self.assertEqual(tr("« {name} » is empty", name="Routes"), "« Routes » is empty")

    def test_checks_in_french(self):
        from helpers import fresh_project, memory_points
        from project_doctor.core.context import build_context
        from project_doctor.core.runner import run_checks
        set_language("fr")
        p = fresh_project()
        p.addMapLayer(memory_points("Relevés"))
        rep = run_checks(build_context(p))
        titles = [f.title for f in rep.findings]
        self.assertIn("« Relevés » est une couche temporaire", titles)
        self.assertIn("Le projet n'a jamais été enregistré", titles)
        p.clear()


if __name__ == "__main__":
    unittest.main()
