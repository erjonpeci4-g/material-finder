"""Takes the pictures in handoff/shots from the running app.
python start.py --quiet, then: uv run --no-project --with playwright==1.49.1 python handoff/make_shots.py"""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / 'shots'
with sync_playwright() as p:
    b = p.chromium.launch()
    page, said = b.new_page(viewport=dict(width=1600, height=1000)), []
    page.on('console', lambda m: said.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: said.append(str(e)))
    snap = lambda n, pg=page: (pg.wait_for_timeout(500), pg.screenshot(path=OUT / f'{n}.png'))
    top = lambda sel: page.evaluate('s => scrollTo(0, document.querySelector(s).getBoundingClientRect().top + scrollY - 40)', sel)
    page.goto('http://127.0.0.1:8045')
    page.wait_for_selector('#race b')
    snap('start')
    page.click('#squeeze'); page.wait_for_timeout(1500)
    snap('squeezed')
    page.click('#squeeze'); page.wait_for_timeout(1500)
    top('.one'); snap('crystal')
    top('.proof'); snap('proof')
    page.click('#all'); top('#table'); snap('list')
    page.click('[data-id="CrFe3-221"]'); page.wait_for_timeout(900); snap('failed-check')
    page.click('[data-id="TaCo3-221"]'); page.wait_for_timeout(900); print(page.inner_text('#say'))
    ph = b.new_page(viewport=dict(width=390, height=844), device_scale_factor=2)
    ph.goto('http://127.0.0.1:8045'); ph.wait_for_selector('#race b'); snap('phone', ph)
    print('sideways scroll', ph.evaluate('document.documentElement.scrollWidth - innerWidth'), 'errors', said)
