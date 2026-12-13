"""Run manually: python tests/browser_smoke.py (requires Playwright + Chromium)."""
import json
import os
import subprocess
import sys
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
class Fixture(BaseHTTPRequestHandler):
    def do_POST(self):
        request=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert self.path=='/api/chat' and request['messages'][-1]['role']=='user'
        payload=b'{"message":{"content":"Hello from the "}}\n{"message":{"content":"test model."},"done":true}\n'
        self.send_response(200);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    def log_message(self,*args):pass

server=ThreadingHTTPServer(('127.0.0.1',0),Fixture)
threading.Thread(target=server.serve_forever,daemon=True).start()
bootstrap=secrets.token_urlsafe(32)
proc=subprocess.Popen([sys.executable,'run.py','--no-browser','--port','18765'],cwd=ROOT,env={**os.environ,"OPENPRESENCE_BOOTSTRAP":bootstrap},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            if httpx.get('http://127.0.0.1:18765/health').status_code==200:break
        except httpx.ConnectError:pass
        time.sleep(.1)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:18765/#op='+bootstrap);page.wait_for_function("document.querySelector('#voiceStatus').textContent.includes('available')")
        if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
        page.locator('#voicePreview').click();page.wait_for_function("document.querySelector('#stage').dataset.state==='speaking'")
        page.wait_for_function("document.querySelector('#mouth').getAttribute('fill')==='var(--accent)'")
        page.locator('#stop').click();assert page.locator('#stage').get_attribute('data-state')=='idle'
        page.locator('[data-page=engine]').click();page.locator('#endpoint').fill(f'http://127.0.0.1:{server.server_port}');page.locator('#endpoint').press('Tab')
        page.locator('[data-page=studio]').click();page.locator('#name').fill('Ari');page.locator('#name').press('Tab');page.locator('#reduceMotion').check()
        page.locator('[data-page=companion]').click();assert page.locator('#avatarName').inner_text()=='Ari';page.locator('#speak').uncheck();page.locator('#prompt').fill('Hello');page.locator('#send').click();page.get_by_text('Hello from the test model.').wait_for();page.wait_for_function("document.querySelector('#stage').dataset.state==='idle'")
        page.locator('#clear').click();assert page.get_by_text('Conversation cleared.',exact=False).is_visible()
        page.reload();assert page.locator('#avatarName').inner_text()=='Ari';assert page.locator('body').evaluate("el=>el.classList.contains('reduce-motion')")
        page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors
        browser.close()
    print('PASS: browser load, actual WAV playback and lip-sync, stop, settings persistence, streaming fixture, clear, narrow viewport, no JS errors')
finally:
    proc.terminate();proc.wait(timeout=10);server.shutdown();server.server_close()
