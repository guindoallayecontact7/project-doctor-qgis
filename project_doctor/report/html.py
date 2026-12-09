"""Rapport HTML autonome (aucune ressource externe)."""

import html
import json

from ..core.model import Report, Severity
from ..core.registry import THEMES
from ..i18n import tr

COLORS = {Severity.BLOCKING: "#c0392b", Severity.WARNING: "#d9822b", Severity.INFO: "#2a6f97"}


def to_html(rep: Report, layer_names=None) -> str:
    names = layer_names or {}
    e = html.escape
    rows = []
    for f in rep.sorted_findings():
        objs = ", ".join(e(names.get(o, o)) for o in f.objects[:6])
        rows.append(
            f'<tr><td><span class="pill" style="background:{COLORS[f.severity]}">{e(f.severity.label)}</span></td>'
            f"<td>{e(tr(THEMES.get(f.theme, f.theme)))}</td><td><code>{e(f.code)}</code></td>"
            f"<td><b>{e(f.title)}</b><br>{e(f.detail)}</td><td>{objs}</td></tr>")
    failed = "".join(f"<li><code>{e(c)}</code> {e(m)}</li>" for c, m in rep.checks_failed)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Project Doctor report</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#1f2a33;margin:24px}}
h1{{color:#2a6f97}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #d5dbe1;padding:6px;
text-align:left;vertical-align:top}}th{{background:#2a6f97;color:#fff}}.pill{{color:#fff;border-radius:10px;
padding:2px 8px;font-size:11px;white-space:nowrap}}.tiles span{{display:inline-block;margin-right:16px}}</style></head>
<body><h1>Project Doctor report</h1>
<p>Project: {e(rep.project_path or "(not saved)")}<br>QGIS {e(rep.qgis_version)} · Project Doctor {e(rep.plugin_version)}
 · {rep.started:%Y-%m-%d %H:%M}</p>
<p class="tiles"><span><b>{rep.count(Severity.BLOCKING)}</b> must fix</span><span><b>{rep.count(Severity.WARNING)}</b>
 warnings</span><span><b>{rep.count(Severity.INFO)}</b> information</span><span><b>{rep.passed}</b> checks passed</span></p>
<table><tr><th>Level</th><th>Theme</th><th>Code</th><th>Finding</th><th>Layers</th></tr>{"".join(rows)}</table>
{"<h2>Checks that could not run</h2><ul>" + failed + "</ul>" if failed else ""}
</body></html>"""


def to_json(rep: Report) -> str:
    return json.dumps({
        "project": rep.project_path, "qgis": rep.qgis_version, "plugin": rep.plugin_version,
        "date": rep.started.isoformat(timespec="seconds"), "checks_run": rep.checks_run,
        "checks_failed": [list(x) for x in rep.checks_failed],
        "findings": [{"code": f.code, "theme": f.theme, "severity": f.severity.name, "title": f.title,
                      "detail": f.detail, "objects": f.objects} for f in rep.sorted_findings()],
    }, ensure_ascii=False, indent=1)
