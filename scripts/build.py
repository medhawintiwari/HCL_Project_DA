"""Assemble the self-contained offline HTML dashboard from processed CSV datasets."""

import base64
import csv
import json
from typing import Any

from clean import BANDS, DATA, ROOT, run


def load_csv(dataset: str) -> list[dict[str, Any]]:
    """Load rows from data/<dataset>.csv as dictionaries."""
    csv_path = DATA / f"{dataset}.csv"
    with csv_path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# Alias used by sibling build modules.
read = load_csv


def assemble_dashboard() -> None:
    """Inline font, CSS, JS, and JSON data into Dashboard.html."""
    assets_dir = ROOT / "web"
    staff_rows = load_csv("employees")
    numeric_fields = ("annual_inr", "salary_rank", "dense_rank", "band_id")

    for record in staff_rows:
        for field in numeric_fields:
            record[field] = int(record[field])

    embedded_data = {
        "people": staff_rows,
        "months": [entry["month"] for entry in load_csv("hiring")],
        "audit": load_csv("exceptions"),
        "bands": BANDS,
    }

    font_b64 = base64.b64encode((assets_dir / "Inter.woff2").read_bytes()).decode("ascii")
    css_text = (assets_dir / "style.css").read_text(encoding="utf-8")
    js_text = (assets_dir / "app.js").read_text(encoding="utf-8")
    serialized_json = json.dumps(embedded_data, ensure_ascii=False).replace("<", r"\u003c")

    template_html = (assets_dir / "template.html").read_text(encoding="utf-8")
    final_html = (
        template_html
        .replace("{{FONT_BASE64}}", font_b64)
        .replace("{{INLINE_CSS}}", css_text)
        .replace("{{INLINE_JS}}", js_text)
        .replace("{{EMBEDDED_JSON}}", serialized_json)
    )

    (ROOT / "Dashboard.html").write_text(final_html, encoding="utf-8")


build = assemble_dashboard


if __name__ == "__main__":
    run()
    assemble_dashboard()
