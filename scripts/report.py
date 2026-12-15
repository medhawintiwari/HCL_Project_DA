"""Generate the four-page summary PDF report using ReportLab and Segoe UI."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from build import load_csv
from clean import ROOT


PAGE_WIDTH = 600
PAGE_HEIGHT = 840

PALETTE = {
    "ink": "#142039",
    "muted": "#53617A",
    "blue": "#345EF2",
    "teal": "#087F71",
    "surface": "#F2F5FB",
    "white": "#FFFFFF",
    "border": "#DFE6EF",
}


class ReportWriter:
    """Thin coordinate helper over ReportLab Canvas using top-down y coordinates."""

    def __init__(self, output_pdf: Path) -> None:
        for alias, font_file in (("reg", "segoeui"), ("bold", "segoeuib"), ("semi", "seguisb")):
            pdfmetrics.registerFont(TTFont(alias, f"C:/Windows/Fonts/{font_file}.ttf"))

        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        self.canvas = Canvas(str(output_pdf), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
        self.canvas.setTitle("HCL Project | Salary and hiring trends by department")
        self.canvas.setAuthor("HCL Project")

    def rect(self, x: float, y: float, w: float, h: float, fill_hex: str = PALETTE["surface"], radius: float = 0) -> None:
        self.canvas.setFillColor(HexColor(fill_hex))
        self.canvas.roundRect(x, PAGE_HEIGHT - y - h, w, h, radius, fill=1, stroke=0)

    def stroke_line(self, x1: float, y1: float, x2: float, y2: float, color_hex: str = PALETTE["border"], width: float = 0.7) -> None:
        self.canvas.setLineWidth(width)
        self.canvas.setStrokeColor(HexColor(color_hex))
        self.canvas.line(x1, PAGE_HEIGHT - y1, x2, PAGE_HEIGHT - y2)

    def draw_text(
        self,
        x: float,
        y: float,
        content: object,
        size: float = 11,
        weight: str = "reg",
        color_hex: str = PALETTE["ink"],
        align: str = "left",
    ) -> None:
        self.canvas.setFont(weight, size)
        self.canvas.setFillColor(HexColor(color_hex))
        drawer = {
            "left": self.canvas.drawString,
            "center": self.canvas.drawCentredString,
            "right": self.canvas.drawRightString,
        }[align]
        drawer(x, PAGE_HEIGHT - y, str(content))

    def draw_paragraph(
        self,
        x: float,
        y: float,
        copy: str,
        max_width: float = 520,
        size: float = 11,
        leading: float = 16,
        color_hex: str = PALETTE["muted"],
    ) -> float:
        cursor_y = y
        for wrapped_line in simpleSplit(copy, "reg", size, max_width):
            self.draw_text(x, cursor_y, wrapped_line, size, "reg", color_hex)
            cursor_y += leading
        return cursor_y

    def start_page(self, page_num: int, section_tag: str, title: str) -> None:
        self.rect(0, 0, PAGE_WIDTH, 53, PALETTE["ink"])
        for bar_idx, bar_h in enumerate((8, 13, 19)):
            bar_color = ("#4E77FA", "#56CAFF", "#68E4C6")[bar_idx]
            self.rect(40 + bar_idx * 7, 35 - bar_h, 5, bar_h, bar_color, 1)

        self.draw_text(69, 34, "HCL Project", 17, "bold", PALETTE["white"])
        self.draw_text(560, 32, section_tag.upper(), 9, "bold", "#6CE3CB", "right")
        self.draw_text(40, 101, title, 25, "bold")
        self.stroke_line(40, 792, 560, 792)
        self.draw_text(40, 812, "Synthetic HR data    /    31 December 2025    /    INR", 9, "semi", PALETTE["muted"])
        self.draw_text(560, 812, f"0{page_num}    /    04", 9, "bold", PALETTE["blue"], "right")

    def section_heading(self, y: float, title: str) -> None:
        self.draw_text(40, y, title, 15, "bold")

    def schema_card(
        self,
        x: float,
        y: float,
        w: float,
        header: str,
        columns: list[str],
        accent: str = PALETTE["blue"],
    ) -> None:
        self.rect(x, y, w, 36 + 15 * len(columns), PALETTE["surface"], 7)
        self.rect(x, y, w, 25, accent, 6)
        self.draw_text(x + 10, y + 17, header, 10, "bold", PALETTE["white"])
        for idx, col_label in enumerate(columns):
            self.draw_text(x + 10, y + 41 + idx * 15, col_label, 9.3, "semi")

    def next_page(self) -> None:
        self.canvas.showPage()

    def save(self) -> None:
        self.canvas.save()


def render_pdf_report() -> None:
    """Create output/pdf/HCL-Project-report.pdf from cleaned department and hiring CSVs."""
    pdf = ReportWriter(ROOT / "output/pdf/HCL-Project-report.pdf")
    dept_rows = sorted(load_csv("departments"), key=lambda row: -float(row["avg_inr"]))
    monthly_hires = [int(item["hires"]) for item in load_csv("hiring")]

    # Page 1: Executive findings
    pdf.start_page(1, "Findings", "Salary and hiring by department")
    pdf.draw_paragraph(
        40,
        130,
        "An education company wants to know which teams account for the most payroll, "
        "when hiring peaks and how equal salaries affect employee rankings. This study "
        "uses a fictional roster covering three years of hires.",
    )
    pdf.rect(40, 184, 520, 75, PALETTE["ink"], 9)
    headline_kpis = [
        ("1,258", "Employees"),
        ("₹10.12L", "Mean salary"),
        ("₹9.10L", "Median salary"),
        ("₹127.35Cr", "Annual payroll"),
    ]
    for idx, (val_txt, cap_txt) in enumerate(headline_kpis):
        col_x = 57 + idx * 129
        pdf.draw_text(col_x, 218, val_txt, 19, "bold", PALETTE["white"])
        pdf.draw_text(col_x, 239, cap_txt, 10, "semi", "#BFE1F2")

    pdf.section_heading(294, "Engineering has the highest average salary")
    top_avg = float(dept_rows[0]["avg_inr"])
    for idx, dept in enumerate(dept_rows):
        row_y = 320 + idx * 23
        bar_width = 310 * float(dept["avg_inr"]) / top_avg
        pdf.draw_text(40, row_y, dept["department"], 10, "semi")
        pdf.rect(153, row_y - 9, 310, 9, PALETTE["surface"], 4)
        pdf.rect(153, row_y - 9, bar_width, 9, PALETTE["blue"], 4)
        pdf.draw_text(560, row_y, f"₹{float(dept['avg_inr']) / 1e5:.2f}L", 11, "bold", PALETTE["ink"], "right")

    pdf.draw_paragraph(
        40,
        465,
        "Engineering accounts for 24.1% of employees and 33.8% of payroll. Academics has "
        "the largest team with 342 employees. A budget review should separate headcount "
        "from pay per person.",
    )

    pdf.section_heading(533, "Hiring peaked in July for three consecutive years")
    for idx, count in enumerate(monthly_hires):
        bar_x = 40 + idx * 14.5
        bar_h = count * 1.24
        is_july = idx % 12 == 6
        pdf.rect(bar_x, 657 - bar_h, 10, bar_h, PALETTE["teal"] if is_july else "#9FB8FD", 2)
        if is_july:
            pdf.draw_text(bar_x + 5, 650 - bar_h, count, 10, "bold", PALETTE["teal"], "center")

    for idx, yearly_note in enumerate(("2023   /   328 hires", "2024   /   411 hires", "2025   /   519 hires")):
        pdf.draw_text(40 + idx * 174, 677, yearly_note, 10, "semi")

    pdf.draw_paragraph(
        40,
        706,
        "The 2025 cohort was 26.3% larger than the 2024 cohort. For this scenario, reserve "
        "onboarding capacity ahead of July. Confirm the pattern against a complete hiring "
        "log before acting.",
    )
    pdf.draw_text(40, 771, "L = lakh (100,000 rupees)      Cr = crore (10,000,000 rupees)", 9, "semi", PALETTE["muted"])
    pdf.next_page()

    # Page 2: Methodology and star schema
    pdf.start_page(2, "Method", "What each metric measures")
    pdf.draw_paragraph(
        40,
        130,
        "The snapshot contains one row per employee. All salaries are annual amounts in "
        "Indian rupees. Hire dates identify the cohorts represented in the snapshot.",
    )
    metric_notes = [
        ("Employees and hires", "Count unique retained IDs. Group each employee once by hire month. A year filter selects people who joined that year."),
        ("Mean and median", "Divide salary total by employee count for the mean. For the median, sort salaries and take the middle value or the mean of the two middle values."),
        ("Annual payroll", "Sum current annual salaries in the selection. This is an annualized estimate. It excludes bonuses, benefits and adjustments for months worked."),
        ("Salary bands", "Use lower-inclusive, upper-exclusive bands in lakhs. The cutoffs are 6, 9, 12 and 15. A salary of exactly ₹9 lakh belongs in the 9 to under 12 band."),
        ("Department ranks", "Sort salaries from highest to lowest within each department. Both ranks use the complete department, even under a hire-year or band filter."),
    ]
    for idx, (term, desc) in enumerate(metric_notes):
        block_y = 180 + idx * 53
        pdf.stroke_line(40, block_y - 12, 560, block_y - 12)
        pdf.draw_text(40, block_y + 4, term, 10.4, "bold", PALETTE["blue"])
        pdf.draw_paragraph(176, block_y + 4, desc, 384, 10, 13)

    pdf.section_heading(467, "Oracle star schema")
    pdf.draw_paragraph(
        40,
        488,
        "Each dimension row can match many employee facts. PK and FK denote primary and foreign keys.",
        size=10,
    )
    for x1, y1, x2, y2 in ((190, 556, 225, 556), (190, 695, 225, 695), (375, 609, 410, 609)):
        pdf.stroke_line(x1, y1, x2, y2, PALETTE["blue"], 1.4)
        pdf.draw_text(x1 + 6, y1 - 4, "1" if x1 < 200 else "N", 8, "bold", PALETTE["blue"])
        pdf.draw_text(x2 - 10, y2 - 4, "N" if x1 < 200 else "1", 8, "bold", PALETTE["blue"])

    pdf.schema_card(40, 513, 150, "dim_department", ["PK   department_id", "department"], PALETTE["teal"])
    pdf.schema_card(40, 627, 150, "dim_month", ["PK   month_start", "hire_year", "hire_quarter", "month_no"], PALETTE["teal"])
    pdf.schema_card(
        225,
        513,
        150,
        "fact_employee",
        [
            "PK   employee_id",
            "employee_name",
            "job_title",
            "FK   department_id",
            "FK   band_id",
            "FK   month_start",
            "hire_date",
            "annual_inr",
        ],
        PALETTE["ink"],
    )
    pdf.stroke_line(225, 695, 236, 695, PALETTE["blue"], 1.4)
    pdf.stroke_line(236, 695, 236, 669, PALETTE["blue"], 1.4)
    pdf.schema_card(410, 555, 150, "dim_band", ["PK   band_id", "salary_band", "lower_inr", "upper_inr"], PALETTE["teal"])

    pdf.draw_paragraph(
        40,
        755,
        "Power BI imports the same clean roster as a single table. Python supplies both "
        "salary ranks and the band assignment. Oracle derives the ranks independently.",
        size=10,
        leading=13,
    )
    pdf.next_page()

    # Page 3: Validation and reconciliation
    pdf.start_page(3, "Validation", "Data quality and salary checks")
    pdf.draw_paragraph(
        40,
        130,
        "Python processed 1,271 source rows. It retained 1,258 unique employees and wrote "
        "13 excluded records to data/exceptions.csv with their original CSV line numbers.",
    )
    quality_rules = [
        ("8 duplicate IDs", "Keep the most recent valid update for each ID. If update dates match, the later source line wins. Three superseded rows had different salaries."),
        ("5 future hires", "Drop records with hire dates after 31 December 2025. Keep hires on the cutoff date."),
        ("Formatting", "Trim and standardize 48 department labels. Parse 41 salary entries with an INR prefix and thousands separators. These corrections retain employees."),
        ("307 tie groups", "Keep all 1,019 employees whose salary matches a colleague in their department. Employee IDs distinguish people who earn the same amount."),
    ]
    for idx, (label, note) in enumerate(quality_rules):
        item_y = 181 + idx * 51
        pdf.draw_text(40, item_y, label, 11, "bold", PALETTE["teal"])
        pdf.draw_paragraph(171, item_y, note, 389, 10, 14)

    pdf.section_heading(397, "Manual reconciliation by department")
    pdf.draw_paragraph(
        40,
        420,
        "For each team, divide total annual salary by its employee count. Compare the "
        "result with the average returned by the SQL view, rounded to the nearest paisa.",
        size=10,
        leading=14,
    )
    pdf.rect(40, 451, 520, 25, PALETTE["ink"], 4)
    col_positions = (49, 253, 315, 438, 550)
    col_titles = ("Department", "Total INR", "People", "Manual mean", "SQL mean")
    for idx, (col_x, col_title) in enumerate(zip(col_positions, col_titles)):
        pdf.draw_text(col_x, 468, col_title, 9.3, "bold", PALETTE["white"], "right" if idx else "left")

    for idx, dept in enumerate(sorted(dept_rows, key=lambda rec: rec["department"])):
        row_y = 494 + idx * 25
        manual_avg = int(dept["payroll"]) / int(dept["employees"])
        if idx % 2 == 0:
            pdf.rect(40, row_y - 16, 520, 24, PALETTE["surface"])
        cells = (
            dept["department"],
            f"{int(dept['payroll']):,}",
            dept["employees"],
            f"{manual_avg:,.2f}",
            f"{float(dept['avg_inr']):,.2f}",
        )
        for col_idx, (col_x, cell_txt) in enumerate(zip(col_positions, cells)):
            pdf.draw_text(col_x, row_y, cell_txt, 10, "semi", PALETTE["ink"], "right" if col_idx else "left")

    pdf.section_heading(666, "A tie at the top of Academics")
    pdf.draw_paragraph(
        40,
        690,
        "E0980 and E0992 both earn ₹1,790,000 and share first place. E1084 earns ₹1,750,000. "
        "Two people earn more, so RANK gives 3. There is only one higher salary level, so "
        "DENSE_RANK gives 2.",
        size=10.5,
        leading=15,
    )
    pdf.draw_paragraph(
        40,
        746,
        "All 1,258 rank pairs and all 36 monthly totals matched the independent checks. "
        "The SQL test used DuckDB with adapted table definitions. Oracle execution is still unverified.",
        size=10,
        leading=14,
    )
    pdf.next_page()

    # Page 4: Dashboard walkthrough
    pdf.start_page(4, "Walkthrough", "Explore the dashboard")
    pdf.draw_paragraph(
        40,
        129,
        "Open Dashboard.html in a browser. The page includes the sample data and runs offline. "
        "The charts, employee directory and CSV export respond to your selection.",
    )
    pdf.canvas.drawImage(str(ROOT / "docs/overview.png"), 40, 228, width=520, height=442, preserveAspectRatio=True)
    pdf.stroke_line(40, 623, 560, 623)

    walkthrough_steps = [
        ("01    Hiring trend", "Choose 2025 and select July. The report narrows to the 68 employees who joined that month. Use Reset to return to the full roster."),
        ("02    Salary bands", "Select ₹6-9L. The band includes 440 people, or 35.0% of the sample. Select the band again to clear the filter."),
        ("03    Salary ranks", "Open Academics, then select View all 342 employees. Compare the first three rows and export the filtered directory as CSV."),
    ]
    for idx, (step_title, step_desc) in enumerate(walkthrough_steps):
        step_y = 649 + idx * 46
        pdf.draw_text(40, step_y, step_title, 10, "bold", PALETTE["blue"])
        pdf.draw_paragraph(168, step_y, step_desc, 392, 10, 14)

    pdf.next_page()
    pdf.save()


if __name__ == "__main__":
    render_pdf_report()
