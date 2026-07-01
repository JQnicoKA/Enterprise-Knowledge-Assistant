"""Render and persist evaluation reports (JSON, Markdown, HTML dashboard)."""

from __future__ import annotations

import json
from pathlib import Path

from eka.evaluation.models import EvaluationReport


def to_json(report: EvaluationReport, *, indent: int = 2) -> str:
    """Serialise the report to a JSON string."""
    return json.dumps(report.to_dict(), indent=indent, ensure_ascii=False)


def to_markdown(report: EvaluationReport) -> str:
    """Render a Markdown summary with an aggregates table and per-case scores."""
    lines = [
        "# RAG Evaluation Report",
        "",
        f"- Generated: {report.generated_at.isoformat()}",
        f"- Cases: {report.count}",
        "",
        "## Aggregates",
        "",
        "| Metric | Value |",
        "| ------ | ----- |",
    ]
    for key in sorted(report.aggregates):
        lines.append(f"| {key} | {report.aggregates[key]:.4f} |")

    lines += ["", "## Cases", "", "| Question | " + " | ".join(_metric_columns(report)) + " |"]
    lines.append("| --- | " + " | ".join("---" for _ in _metric_columns(report)) + " |")
    for case in report.cases:
        cells = [f"{case.scores.get(m, float('nan')):.3f}" for m in _metric_columns(report)]
        question = case.question.replace("|", "/")
        lines.append(f"| {question} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def to_html(report: EvaluationReport) -> str:
    """Render a minimal self-contained HTML dashboard."""
    cards = "".join(
        f'<div class="card"><div class="k">{k}</div>'
        f'<div class="v">{report.aggregates[k]:.4f}</div></div>'
        for k in sorted(report.aggregates)
    )
    rows = "".join(
        "<tr><td>{q}</td>{cells}</tr>".format(
            q=_escape(c.question),
            cells="".join(
                f"<td>{c.scores.get(m, float('nan')):.3f}</td>" for m in _metric_columns(report)
            ),
        )
        for c in report.cases
    )
    headers = "".join(f"<th>{m}</th>" for m in _metric_columns(report))
    return _HTML_TEMPLATE.format(
        generated=report.generated_at.isoformat(),
        count=report.count,
        cards=cards,
        headers=headers,
        rows=rows,
    )


def write_reports(report: EvaluationReport, directory: str | Path) -> dict[str, Path]:
    """Write JSON, Markdown and HTML reports into ``directory``; return paths."""
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": out / "report.json",
        "markdown": out / "report.md",
        "html": out / "report.html",
    }
    paths["json"].write_text(to_json(report), encoding="utf-8")
    paths["markdown"].write_text(to_markdown(report), encoding="utf-8")
    paths["html"].write_text(to_html(report), encoding="utf-8")
    return paths


def _metric_columns(report: EvaluationReport) -> list[str]:
    keys: list[str] = []
    for case in report.cases:
        for key in case.scores:
            if key not in keys:
                keys.append(key)
    return keys


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


_HTML_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>EKA Evaluation</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1f2933; }}
 h1 {{ margin-bottom: .25rem; }} .meta {{ color: #66707a; margin-bottom: 1.5rem; }}
 .cards {{ display: flex; flex-wrap: wrap; gap: 1rem; margin-bottom: 2rem; }}
 .card {{ background: #f4f5f7; border-radius: 10px; padding: 1rem 1.25rem; min-width: 150px; }}
 .card .k {{ font-size: .8rem; color: #66707a; }}
 .card .v {{ font-size: 1.6rem; font-weight: 600; }}
 table {{ border-collapse: collapse; width: 100%; }}
 th, td {{ border-bottom: 1px solid #e4e7eb; padding: .5rem .75rem; text-align: left; }}
 th {{ background: #fafbfc; }}
</style></head><body>
<h1>Enterprise Knowledge Assistant — Evaluation</h1>
<div class="meta">Generated {generated} · {count} cases</div>
<div class="cards">{cards}</div>
<table><thead><tr><th>Question</th>{headers}</tr></thead><tbody>{rows}</tbody></table>
</body></html>
"""


__all__ = ["to_html", "to_json", "to_markdown", "write_reports"]
