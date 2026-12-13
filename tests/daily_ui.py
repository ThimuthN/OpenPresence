"""Daily tasks on a real local server with a temporary database."""
import os
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright


def exercise(page):
    page.click('#todayStart')
    page.fill('#taskTitle', 'Send the project notes')
    page.fill('#taskTime', '2025-01-02T09:30')
    page.click('#taskSubmit')
    page.click('#dailyClose')
    page.wait_for_selector('#dueNotice')
    page.reload()
    page.click('#dueNotice')
    page.get_by_text('Snooze 10m').click()
    page.wait_for_selector('[data-due=false]')
    page.fill('#taskTitle', 'Rehearse the opening')
    page.click('#taskSubmit')
    page.wait_for_selector('#dailyList li:nth-child(2)')
    page.click('#dailyPlan')
    assert page.locator('#prompt').evaluate('e=>e.scrollTop === 0 && e.scrollHeight <= e.clientHeight + 1')
    assert 'Send the project notes' in page.input_value('#prompt')
    assert not page.locator('.message.user').count()
    page.fill('#prompt', 'Keep this draft')
    page.click('#todayOpen')
    page.click('#dailyPlan')
    page.get_by_text('Finish your current chat draft first.').wait_for()
    page.set_viewport_size({'width':390, 'height':844})
    assert page.evaluate('daily.scrollWidth <= daily.clientWidth && document.documentElement.scrollWidth <= innerWidth')
    page.locator('#dailyList input').first.check()
    page.wait_for_selector('[data-done=true]')
    page.click('#dailyClose')
    assert page.input_value('#prompt') == 'Keep this draft'
    assert not page.is_visible('#dueNotice')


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
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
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
print('PASS: reminder, reload, snooze, reviewed plan, draft protection and mobile layout')
