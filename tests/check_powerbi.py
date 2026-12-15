"""Validate the Power BI (.pbip) model payload, page layout bounds, and visual field bindings."""

import base64
import csv
import json
from pathlib import Path
import re
from typing import Any
import zlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_json(file_path: Path) -> Any:
    """Parse UTF-8 JSON from disk."""
    return json.loads(file_path.read_text(encoding="utf-8"))


def verify_powerbi_project() -> None:
    pbi_dir = PROJECT_ROOT / "powerbi"
    pbip_meta = load_json(pbi_dir / "HCL-Project.pbip")
    report_dir = pbi_dir / pbip_meta["artifacts"][0]["report"]["path"]
    model_rel_path = load_json(report_dir / "definition.pbir")["datasetReference"]["byPath"]["path"]
    model_dir = (report_dir / model_rel_path).resolve()

    roster_table = load_json(model_dir / "model.bim")["model"]["tables"][0]
    m_lines = roster_table["partitions"][0]["source"]["expression"]
    b64_payload = re.search(r'Binary\.FromText\("([^"]+)"', m_lines[1]).group(1)
    decoded_rows = json.loads(zlib.decompress(base64.b64decode(b64_payload), wbits=-15))

    with (PROJECT_ROOT / "data" / "employees.csv").open(encoding="utf-8") as handle:
        csv_employees = list(csv.DictReader(handle))

    assert len(decoded_rows) == len(csv_employees) == 1258

    model_fields = {item["name"] for item in roster_table["columns"] + roster_table["measures"]}
    assert len(model_fields) == len(roster_table["columns"]) + len(roster_table["measures"])

    base_keys = (
        "employee_id",
        "employee_name",
        "department",
        "job_title",
        "hire_date",
        "annual_inr",
        "band_id",
        "salary_band",
        "salary_rank",
        "dense_rank",
    )
    for embedded_row, csv_row in zip(decoded_rows, csv_employees):
        hire_dt = csv_row["hire_date"]
        qtr = (int(hire_dt[5:7]) + 2) // 3
        expected_row = [csv_row[k] for k in base_keys] + [
            hire_dt[:4],
            f"{hire_dt[:4]} Q{qtr}",
            hire_dt[:7],
        ]
        assert embedded_row == expected_row

    pages_root = report_dir / "definition" / "pages"
    visual_count = 0

    for page_id in load_json(pages_root / "pages.json")["pageOrder"]:
        page_def = load_json(pages_root / page_id / "page.json")
        assert page_id == page_def["name"]

        for visual_file in (pages_root / page_id / "visuals").glob("*/visual.json"):
            vis_def = load_json(visual_file)
            pos = vis_def["position"]
            assert pos["x"] + pos["width"] <= page_def["width"]
            assert pos["y"] + pos["height"] <= page_def["height"]

            query_state = vis_def["visual"].get("query", {}).get("queryState", {})
            for role_data in query_state.values():
                for proj in role_data["projections"]:
                    field_ref = next(iter(proj["field"].values()))
                    assert field_ref["Expression"]["SourceRef"]["Entity"] == roster_table["name"]
                    assert field_ref["Property"] in model_fields

            visual_count += 1

    assert visual_count == 23
    print("PASS | Verified embedded Power Query payload, page order, visual bounds, and all 23 bindings")


if __name__ == "__main__":
    verify_powerbi_project()
