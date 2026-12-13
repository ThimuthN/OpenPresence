"""Bundled 3D studio through real localhost, temporary SQLite and software WebGL."""
import os
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright


def exercise(page):
    page.click('[data-page=studio]')
    page.click('#makeFriend')
    page.wait_for_selector('#avatarMount canvas')
    for species in ('human', 'bear', 'rabbit', 'fox', 'unicorn', 'dragon'):
        page.get_by_role('button', name=species.title(), exact=True).click()
        assert page.locator('#avatarMount canvas').count() == 1
        assert page.locator('#avatarMount canvas').get_attribute('aria-label').endswith(species)
    page.fill('#name', 'Skye')
    page.click('#saveProfile')
    page.get_by_text('Profile saved.').wait_for()
    page.reload()
    page.wait_for_selector('#stage[data-character="f1-30000"] canvas')
    assert page.inner_text('#avatarName') == 'Skye'
    page.click('[data-page=studio]')
    page.set_viewport_size({'width':390, 'height':844})
    page.locator('[data-species="5"]').click()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#friendOptions select').nth(5).select_option('2')
    page.click('#waveFriend')
    assert page.locator('#stage').get_attribute('data-character') == 'f1-5000020'
    assert page.locator('#avatarMount canvas').bounding_box()['y'] >= 0
    page.click('[data-avatar="nova"]')
    assert page.locator('#avatarMount canvas').count() == 0


with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
    os.environ['OPENPRESENCE_DB'] = str(Path(tmp) / 'demo.db')
    from openpresence.app import app, BOOTSTRAP_TOKEN

    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level='error'))
    thread = threading.Thread(target=server.run, kwargs={'sockets':[sock]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
            page = browser.new_page(viewport={'width':1440, 'height':900})
            page.set_default_timeout(10000)
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.goto(f'http://127.0.0.1:{port}/#op={BOOTSTRAP_TOKEN}')
            exercise(page)
            assert not errors, errors
            browser.close()
    finally:
        server.should_exit = True
        thread.join(10)
print('PASS: all 3D species, profile reload, human hair, mobile controls, cleanup')
