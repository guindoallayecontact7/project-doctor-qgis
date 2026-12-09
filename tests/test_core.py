"""Tests sans projet QGIS : modèle, registre, recherche de fichiers, rapport."""
import os
import tempfile
import unittest

from helpers import start_qgis

start_qgis()

from project_doctor.core.model import Finding, Report, Severity  # noqa: E402
from project_doctor.core.registry import all_checks  # noqa: E402
from project_doctor.core.context import strip_password, uri_has_password  # noqa: E402
from project_doctor.fixes.relink import find_candidates, replace_path_in_source, search_roots  # noqa: E402
from project_doctor.report.html import to_html, to_json  # noqa: E402


class TestRegistry(unittest.TestCase):
    def test_codes_unique_and_expected(self):
        codes = [c.code for c in all_checks()]
        self.assertEqual(len(codes), len(set(codes)))
        for c in ("SRC-01", "SRC-02", "SRC-03", "SRC-04", "SRC-05", "SRC-06", "CAR-01", "CAR-02", "SCR-01", "PRJ-01"):
            self.assertIn(c, codes)


class TestReport(unittest.TestCase):
    def test_counts_and_passed(self):
        r = Report("p.qgz", "3.44", "0.1.0", checks_run=["A", "B", "C"])
        r.findings = [Finding("A", "sources", Severity.BLOCKING, "t"), Finding("A", "sources", Severity.WARNING, "u")]
        r.checks_failed = [("C", "boom")]
        self.assertEqual(r.count(Severity.BLOCKING), 1)
        self.assertEqual(r.passed, 1)

    def test_html_escapes(self):
        r = Report("<p>.qgz", "3.44", "0.1.0", checks_run=["A"])
        r.findings = [Finding("A", "sources", Severity.INFO, "<script>x</script>")]
        h = to_html(r)
        self.assertNotIn("<script>x", h)
        self.assertIn("&lt;script&gt;", h)
        self.assertIn('"severity": "INFO"', to_json(r))


class TestRelinkSearch(unittest.TestCase):
    def test_find_candidates_case_insensitive(self):
        with tempfile.TemporaryDirectory() as d:
            sub = os.path.join(d, "a", "b")
            os.makedirs(sub)
            open(os.path.join(sub, "Routes.GPKG"), "w").close()
            open(os.path.join(d, "other.gpkg"), "w").close()
            found = find_candidates(r"X:\old\routes.gpkg", [d])
            self.assertEqual([os.path.basename(f) for f in found], ["Routes.GPKG"])

    def test_search_roots_skip_missing(self):
        with tempfile.TemporaryDirectory() as d:
            roots = search_roots(d, r"Z:\nowhere\x.shp", extra=[d, "Z:\\nope"])
            self.assertEqual(len(roots), 2)          # d (une seule fois) et son parent

    def test_replace_path_keeps_options(self):
        s = replace_path_in_source("C:/old/data.gpkg|layername=roads", r"C:\old\data.gpkg", r"D:\new\data.gpkg")
        self.assertEqual(s, "D:/new/data.gpkg|layername=roads")


class TestPasswords(unittest.TestCase):
    def test_password_detection_and_strip(self):
        src = "dbname='gis' host=localhost port=5432 user='u' password='s3cret' table=\"public\".\"t\" (geom)"  # pragma: allowlist secret (faux mot de passe de test)
        self.assertTrue(uri_has_password("postgres", src))
        self.assertFalse(uri_has_password("ogr", src))
        self.assertNotIn("s3cret", strip_password(src))


if __name__ == "__main__":
    unittest.main()
