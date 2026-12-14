"""Exercise the standalone file in headless Chrome. Requires Playwright and Chrome."""
from pathlib import Path
import csv
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    p=browser.new_page(viewport={"width":1440,"height":1000})
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.set_default_timeout(4000)
    p.goto((root/"Dashboard.html").as_uri())
    p.evaluate("document.fonts.ready")
    p.screenshot(path=root/"docs/overview.png",full_page=True)
    assert p.locator(".value").all_text_contents()==["1,258","₹10.12L","₹9.10L","₹127.35Cr"]
    assert p.locator('.point').count()==36
    p.click('[data-date="2025-07"]')
    assert p.locator('.value').first.inner_text()=='68'
    p.click('[data-period="1"]')
    assert p.locator('.point').count()==12
    p.select_option('#year','2025')
    assert p.locator('.value').first.inner_text()=='519'
    p.select_option('#dept','Engineering')
    p.click('.legend [data-band="4"]')
    p.click('[data-page="1"]')
    with p.expect_download() as val:
        p.click('#export')
    with open(val.value.path(),encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    assert rows and all(r['hire_date'][:4]=='2025' and r['department']=='Engineering' and int(r['annual_inr'])>=1500000 for r in rows)
    p.click('#reset')
    p.click('nav [data-page="0"]')
    p.click('[data-drill="Academics"] .title')
    assert p.locator('#drawerTitle').inner_text()=='Academics'
    p.click('#explore')
    assert p.locator('#ranktable tbody td:nth-child(6)').all_text_contents()[:3]==['1','1','3']
    assert p.locator('#ranktable tbody td:nth-child(7)').all_text_contents()[:3]==['1','1','2']
    p.click('[data-next="1"]')
    assert '13–24' in p.locator('.pager').inner_text()
    p.fill('#search','E1084')
    assert p.locator('#view tbody tr').count()==1 and 'Rishi Prasad' in p.locator('#view tbody tr').inner_text()
    p.click('[data-page="2"]')
    assert p.locator('#view tbody tr').count()==13
    p.click('[data-page="0"]')
    p.click('#reset')
    for w in [1536,1280,1024,960,768,480,390,360,320]:
        p.set_viewport_size(dict(width=w,height=850))
        p.wait_for_timeout(130)
        assert p.evaluate('document.documentElement.scrollWidth')<=w,w
        if w==390:
            p.screenshot(path=root/'.work/mobile.png',full_page=True)
        assert p.evaluate("document.querySelector('.dept-table').offsetWidth<=document.querySelector('.tablebox').clientWidth+1"),w
    assert not errors,errors
    browser.close()
    print("PASS | Filters, periods, download, drawer, ranks, pagination, search, audit and nine widths")
