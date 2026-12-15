"""Generate the Power BI Desktop (.pbip) project with an embedded compressed roster."""

import base64
from hashlib import sha1
import json
from pathlib import Path
from typing import Any
import zlib

from build import load_csv
from clean import ROOT


POWERBI_DIR = ROOT / "powerbi"
REPORT_DIR = POWERBI_DIR / "HCL-Project.Report"
MODEL_DIR = POWERBI_DIR / "HCL-Project.SemanticModel"
DEF_DIR = REPORT_DIR / "definition"
FABRIC_SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric/"

PALETTE_HEX = ["#365FF4", "#09AF9B", "#8959E9", "#F09831", "#F06781", "#289FD5"]
CARD_ACCENTS = ["#365FF4", "#078D7B", "#8553D3", "#C8750F"]


def dump_json(destination: Path, schema_subpath: str = "", **payload: Any) -> None:
    """Write formatted JSON to disk, optionally attaching a Fabric $schema URI."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    document = dict(payload)
    if schema_subpath:
        document = {"$schema": f"{FABRIC_SCHEMA_BASE}{schema_subpath}/schema.json", **document}
    destination.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def literal_expr(value: str | bool | int | float) -> dict[str, Any]:
    """Construct a Power BI literal expression object."""
    if isinstance(value, str):
        formatted = "'" + value.replace("'", "''") + "'"
    elif isinstance(value, bool):
        formatted = str(value).lower()
    else:
        formatted = f"{value}D"
    return {"expr": {"Literal": {"Value": formatted}}}


def solid_color(hex_code: str) -> dict[str, Any]:
    """Construct a Power BI solid color property."""
    return {"solid": {"color": literal_expr(hex_code)}}


def props_list(**entries: Any) -> list[dict[str, Any]]:
    """Wrap visual properties in Power BI's property-bag array format."""
    return [{"properties": entries}]


def stable_id(seed_text: str) -> str:
    """Produce a deterministic 20-character identifier for Power BI artifacts."""
    return sha1(seed_text.encode("utf-8")).hexdigest()[:20]


def build_semantic_model() -> set[str]:
    """Create model.bim containing the compressed Roster table and DAX measures."""
    employee_rows = load_csv("employees")
    column_map = [
        ("ID", "employee_id"),
        ("Employee", "employee_name"),
        ("Department", "department"),
        ("Role", "job_title"),
        ("Hire date", "hire_date"),
        ("Salary INR", "annual_inr"),
        ("Band number", "band_id"),
        ("Salary band", "salary_band"),
        ("Salary rank", "salary_rank"),
        ("Dense rank", "dense_rank"),
        ("Hire year", "year"),
        ("Hire quarter", "quarter"),
        ("Month", "month"),
    ]

    for row in employee_rows:
        hire_dt = row["hire_date"]
        qtr_num = (int(hire_dt[5:7]) + 2) // 3
        row["year"] = hire_dt[:4]
        row["quarter"] = f"{hire_dt[:4]} Q{qtr_num}"
        row["month"] = hire_dt[:7]

    # Strip zlib header/trailer (bytes 2:-4) to emit raw DEFLATE compatible with Power Query.
    compact_json = json.dumps(
        [[row[src_key] for _, src_key in column_map] for row in employee_rows],
        separators=(",", ":"),
    ).encode("utf-8")
    compressed_b64 = base64.b64encode(zlib.compress(compact_json, level=9)[2:-4]).decode("ascii")

    bim_types = {
        "Salary INR": "int64",
        "Band number": "int64",
        "Salary rank": "int64",
        "Dense rank": "int64",
        "Hire date": "dateTime",
    }
    m_type_map = {
        "int64": "Int64.Type",
        "dateTime": "type date",
        "string": "type text",
    }

    bim_columns: list[dict[str, Any]] = []
    m_type_clauses: list[str] = []

    for display_name, _ in column_map:
        col_type = bim_types.get(display_name, "string")
        col_def: dict[str, Any] = {
            "name": display_name,
            "dataType": col_type,
            "sourceColumn": display_name,
            "summarizeBy": "none",
        }
        if display_name == "Band number":
            col_def["isHidden"] = True
        elif display_name == "Salary band":
            col_def["sortByColumn"] = "Band number"
        elif display_name == "Hire date":
            col_def["formatString"] = "dd MMM yyyy"
        elif display_name == "Salary INR":
            col_def["formatString"] = '"₹"#,0'

        bim_columns.append(col_def)
        m_type_clauses.append(f'{{"{display_name}", {m_type_map[col_type]}}}')

    col_headers_m = ", ".join(json.dumps(label) for label, _ in column_map)
    m_expression = [
        "let",
        f'    Raw = Json.Document(Binary.Decompress(Binary.FromText("{compressed_b64}", BinaryEncoding.Base64), Compression.Deflate)),',
        f"    Rows = Table.FromRows(Raw, {{{col_headers_m}}}),",
        f'    Typed = Table.TransformColumnTypes(Rows, {{{", ".join(m_type_clauses)}}}, "en-US")',
        "in",
        "    Typed",
    ]

    dax_measures = [
        ("Employees", "COUNTROWS('Roster')", "#,0"),
        ("Average salary", "DIVIDE(AVERAGE('Roster'[Salary INR]),100000)", '"₹"0.00"L"'),
        ("Median salary", "DIVIDE(MEDIAN('Roster'[Salary INR]),100000)", '"₹"0.00"L"'),
        ("Annual payroll", "DIVIDE(SUM('Roster'[Salary INR]),10000000)", '"₹"0.00"Cr"'),
        ("Mean INR", "AVERAGE('Roster'[Salary INR])", '"₹"#,0.00'),
        ("Payroll INR", "SUM('Roster'[Salary INR])", '"₹"#,0'),
    ]

    roster_table = {
        "name": "Roster",
        "columns": bim_columns,
        "partitions": [
            {
                "name": "Roster",
                "mode": "import",
                "source": {"type": "m", "expression": m_expression},
            }
        ],
        "measures": [
            {"name": name, "expression": dax, "formatString": fmt_str}
            for name, dax, fmt_str in dax_measures
        ],
    }

    dump_json(
        MODEL_DIR / "model.bim",
        name="HCL Project",
        compatibilityLevel=1567,
        model={
            "culture": "en-US",
            "sourceQueryCulture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": [roster_table],
            "annotations": [{"name": "PBI_QueryOrder", "value": '["Roster"]'}],
        },
    )
    return {name for name, _, _ in dax_measures}


def build_report_pages() -> None:
    """Generate the Power BI .pbip project files, custom theme, and three report pages."""
    measure_names = build_semantic_model()

    dump_json(
        POWERBI_DIR / "HCL-Project.pbip",
        "pbip/pbipProperties/1.0.0",
        version="1.0",
        artifacts=[{"report": {"path": "HCL-Project.Report"}}],
        settings={"enableAutoRecovery": True},
    )
    dump_json(
        MODEL_DIR / "definition.pbism",
        "item/semanticModel/definitionProperties/1.0.0",
        version="1.0",
        settings={},
    )
    dump_json(
        REPORT_DIR / "definition.pbir",
        "item/report/definitionProperties/2.0.0",
        version="4.0",
        datasetReference={"byPath": {"path": "../HCL-Project.SemanticModel"}},
    )

    report_schema = "item/report/definition/"
    dump_json(DEF_DIR / "version.json", f"{report_schema}versionMetadata/1.0.0", version="2.0.0")
    dump_json(
        REPORT_DIR / "StaticResources/RegisteredResources/HCL-Project.json",
        name="HCL Project",
        dataColors=PALETTE_HEX,
        foreground="#142039",
        background="#FFFFFF",
        tableAccent="#365FF4",
    )
    dump_json(
        DEF_DIR / "report.json",
        f"{report_schema}report/2.1.0",
        themeCollection={
            "customTheme": {
                "name": "HCL-Project.json",
                "reportVersionAtImport": "5.59",
                "type": "RegisteredResources",
            }
        },
        resourcePackages=[
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": [
                    {
                        "name": "HCL-Project.json",
                        "path": "HCL-Project.json",
                        "type": "CustomTheme",
                    }
                ],
            }
        ],
    )

    page_titles = ["Salary and hiring", "Salary ranks", "Hiring detail"]
    dump_json(
        DEF_DIR / "pages/pages.json",
        f"{report_schema}pagesMetadata/1.0.0",
        pageOrder=[stable_id(title) for title in page_titles],
        activePageName=stable_id(page_titles[0]),
    )

    def make_field_ref(field_name: str) -> dict[str, Any]:
        kind = "Measure" if field_name in measure_names else "Column"
        return {kind: {"Expression": {"SourceRef": {"Entity": "Roster"}}, "Property": field_name}}

    for page_idx, page_title in enumerate(page_titles):
        page_id = stable_id(page_title)
        page_dir = DEF_DIR / "pages" / page_id
        dump_json(
            page_dir / "page.json",
            f"{report_schema}page/2.0.0",
            name=page_id,
            displayName=page_title,
            displayOption="FitToPage",
            width=1280,
            height=760,
            objects={"background": props_list(color=solid_color("#F2F5FB"), transparency=literal_expr(0))},
        )

        visual_seq = 0

        def add_visual(
            visual_type: str,
            heading: str,
            bounds: tuple[int, int, int, int],
            data_roles: dict[str, list[str]] | None = None,
            sort_spec: tuple[str, str] | None = None,
            extra_objects: dict[str, Any] | None = None,
        ) -> None:
            nonlocal visual_seq
            visual_seq += 1
            vis_id = stable_id(f"{page_title}{visual_seq}")
            x_pos, y_pos, width, height = bounds

            query_state: dict[str, Any] = {}
            for role_name, field_keys in (data_roles or {}).items():
                projections = []
                for idx, field_key in enumerate(field_keys):
                    proj: dict[str, Any] = {
                        "field": make_field_ref(field_key),
                        "queryRef": f"Roster.{field_key}",
                        "nativeQueryRef": field_key,
                    }
                    if role_name == "Category":
                        proj["active"] = idx == 0
                    projections.append(proj)
                query_state[role_name] = {"projections": projections}

            visual_cfg: dict[str, Any] = {
                "visualType": visual_type,
                "visualContainerObjects": {
                    "background": props_list(
                        show=literal_expr(True),
                        color=solid_color("#FFFFFF"),
                        transparency=literal_expr(0),
                    ),
                    "border": props_list(
                        show=literal_expr(True),
                        color=solid_color("#E0E6F0"),
                        radius=literal_expr(12),
                    ),
                    "title": props_list(
                        show=literal_expr(bool(heading)),
                        text=literal_expr(heading),
                        fontColor=solid_color("#142039"),
                        fontSize=literal_expr(13),
                    ),
                },
            }
            if query_state:
                visual_cfg["query"] = {"queryState": query_state}
            if sort_spec:
                sort_field, sort_dir = sort_spec
                visual_cfg["query"]["sortDefinition"] = {
                    "sort": [{"field": make_field_ref(sort_field), "direction": sort_dir}]
                }
            if extra_objects:
                visual_cfg["objects"] = extra_objects

            dump_json(
                page_dir / "visuals" / vis_id / "visual.json",
                f"{report_schema}visualContainer/2.1.0",
                name=vis_id,
                position={
                    "x": x_pos,
                    "y": y_pos,
                    "z": visual_seq * 1000,
                    "width": width,
                    "height": height,
                    "tabOrder": visual_seq * 1000,
                },
                visual=visual_cfg,
            )

        # Shared page header banner and top-bar slicers.
        add_visual(
            "textbox",
            "",
            (20, 16, 485, 68),
            extra_objects={
                "general": props_list(
                    paragraphs=[
                        {
                            "textRuns": [
                                {
                                    "value": f"HCL Project   /   {page_title}",
                                    "textStyle": {
                                        "fontSize": "18pt",
                                        "fontWeight": "bold",
                                        "color": "#142039",
                                    },
                                }
                            ]
                        }
                    ]
                )
            },
        )
        for slicer_idx, slicer_col in enumerate(["Department", "Hire year", "Salary band"]):
            add_visual(
                "slicer",
                "",
                (520 + 250 * slicer_idx, 16, 240, 68),
                {"Values": [slicer_col]},
                extra_objects={
                    "data": props_list(mode=literal_expr("Dropdown")),
                    "header": props_list(show=literal_expr(True)),
                },
            )

        if page_idx == 0:
            kpi_fields = ["Employees", "Average salary", "Median salary", "Annual payroll"]
            for card_idx, metric in enumerate(kpi_fields):
                add_visual(
                    "card",
                    metric,
                    (20 + card_idx * 313, 98, 301, 115),
                    {"Values": [metric]},
                    extra_objects={
                        "labels": props_list(
                            color=solid_color(CARD_ACCENTS[card_idx]),
                            fontSize=literal_expr(25),
                            labelDisplayUnits=literal_expr(1),
                        ),
                        "categoryLabels": props_list(show=literal_expr(False)),
                    },
                )
            add_visual(
                "lineChart",
                "Monthly hires",
                (20, 227, 739, 248),
                {"Category": ["Month"], "Y": ["Employees"]},
                ("Month", "Ascending"),
            )
            add_visual(
                "donutChart",
                "Salary bands",
                (773, 227, 487, 248),
                {"Category": ["Salary band"], "Y": ["Employees"]},
            )
            add_visual(
                "clusteredBarChart",
                "Average annual salary by department",
                (20, 489, 610, 251),
                {"Category": ["Department"], "Y": ["Mean INR"]},
                ("Mean INR", "Descending"),
            )
            add_visual(
                "tableEx",
                "Department totals",
                (644, 489, 616, 251),
                {"Values": ["Department", "Employees", "Average salary", "Median salary", "Annual payroll"]},
                ("Average salary", "Descending"),
            )
        elif page_idx == 1:
            add_visual(
                "tableEx",
                "Department ranks   ·   Ties share a position. Dense rank skips no positions.",
                (20, 100, 1240, 640),
                {
                    "Values": [
                        "Department",
                        "Salary rank",
                        "Dense rank",
                        "ID",
                        "Employee",
                        "Role",
                        "Hire date",
                        "Salary INR",
                        "Salary band",
                    ]
                },
                ("Department", "Ascending"),
            )
        else:
            add_visual(
                "clusteredColumnChart",
                "Hires   ·   Drill from year to quarter to month",
                (20, 100, 1240, 310),
                {"Category": ["Hire year", "Hire quarter", "Month"], "Y": ["Employees"]},
                ("Hire year", "Ascending"),
            )
            add_visual(
                "lineChart",
                "Monthly hiring by department",
                (20, 424, 1240, 316),
                {"Category": ["Month"], "Series": ["Department"], "Y": ["Employees"]},
                ("Month", "Ascending"),
            )


if __name__ == "__main__":
    build_report_pages()
