"""End-to-end browser verification of Dashboard.html using Playwright and Chrome."""

import csv
from pathlib import Path

from playwright.sync_api import sync_playwright


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def verify_dashboard_ui() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        runtime_errors: list[str] = []
        page.on("pageerror", lambda err: runtime_errors.append(str(err)))
        page.set_default_timeout(4000)

        page.goto((PROJECT_ROOT / "Dashboard.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.screenshot(path=PROJECT_ROOT / "docs/overview.png", full_page=True)

        assert page.locator(".value").all_text_contents() == ["1,258", "₹10.12L", "₹9.10L", "₹127.35Cr"]
        assert page.locator(".point").count() == 36

        page.click('[data-date="2025-07"]')
        assert page.locator(".value").first.inner_text() == "68"

        page.click('[data-period="1"]')
        assert page.locator(".point").count() == 12

        page.select_option("#year", "2025")
        assert page.locator(".value").first.inner_text() == "519"

        page.select_option("#dept", "Engineering")
        page.click('.legend [data-band="4"]')
        page.click('[data-page="1"]')

        with page.expect_download() as download_info:
            page.click("#export")
        with open(download_info.value.path(), encoding="utf-8-sig") as handle:
            exported_rows = list(csv.DictReader(handle))

        assert exported_rows
        assert all(
            row["hire_date"].startswith("2025")
            and row["department"] == "Engineering"
            and int(row["annual_inr"]) >= 1_500_000
            for row in exported_rows
        )

        page.click("#reset")
        page.click('nav [data-page="0"]')
        page.click('[data-drill="Academics"] .title')
        assert page.locator("#drawerTitle").inner_text() == "Academics"

        page.click("#explore")
        assert page.locator("#ranktable tbody td:nth-child(6)").all_text_contents()[:3] == ["1", "1", "3"]
        assert page.locator("#ranktable tbody td:nth-child(7)").all_text_contents()[:3] == ["1", "1", "2"]

        page.click('[data-next="1"]')
        assert "13–24" in page.locator(".pager").inner_text()

        page.fill("#search", "E1084")
        filtered_row = page.locator("#view tbody tr")
        assert filtered_row.count() == 1 and "Rishi Prasad" in filtered_row.inner_text()

        page.click('[data-page="2"]')
        assert page.locator("#view tbody tr").count() == 13

        page.click('[data-page="0"]')
        page.click("#reset")

        for viewport_w in (1536, 1280, 1024, 960, 768, 480, 390, 360, 320):
            page.set_viewport_size({"width": viewport_w, "height": 850})
            page.wait_for_timeout(130)
            assert page.evaluate("document.documentElement.scrollWidth") <= viewport_w, viewport_w
            if viewport_w == 390:
                page.screenshot(path=PROJECT_ROOT / ".work/mobile.png", full_page=True)
            table_fits = page.evaluate(
                "document.querySelector('.dept-table').offsetWidth <= document.querySelector('.tablebox').clientWidth + 1"
            )
            assert table_fits, viewport_w

        assert not runtime_errors, runtime_errors
        browser.close()
        print("PASS | Verified filters, period toggle, CSV download, drawer, ranks, pagination, search, audit, and responsive widths")


if __name__ == "__main__":
    verify_dashboard_ui()
