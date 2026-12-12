"""Render actual frontend with live FastAPI routes via Playwright fetch bridge.
Browser navigation uses about:blank; model responses are deterministic fixtures.
Run: PYTHONPATH=. python tests/profile_ui.py
"""
import json
import base64
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from openpresence.app import app, BOOTSTRAP_TOKEN

ROOT=Path(__file__).resolve().parent.parent
html=(ROOT/'web/index.html').read_text().replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
for name in ['nova','orbit','miso']:
    data=base64.b64encode((ROOT/f'web/characters/{name}.svg').read_bytes()).decode()
    html=html.replace(f'/assets/characters/{name}.svg',f'data:image/svg+xml;base64,{data}')
js=(ROOT/'web/presentation-channel.js').read_text().replace('export function','function')+'\n'+(ROOT/'web/voice-turn.js').read_text().replace('export class','class')+'\n'+(ROOT/'web/speech-segments.js').read_text().replace('export class','class')+'\n'+(ROOT/'web/aster.js').read_text().replace('export function','function').replace('export async function','async function')+'\n'+(ROOT/'web/characters.js').read_text().replace('export const characters','const characters')+'\n'+(ROOT/'web/camera-output.js').read_text().replace('export class','class')+'\n'+(ROOT/'web/app.js').read_text().replace("import {CameraRenderer} from './camera-output.js';",'').replace("import {characters} from './characters.js';",'').replace("import {loadAster} from './aster.js';",'').replace("import {SpeechQueue} from './speech-segments.js';",'').replace("import {VoiceTurn} from './voice-turn.js';",'').replace("import {presentationFrame} from './presentation-channel.js';",'')

async def fake_model(provider,endpoint,model,messages,key):
    assert 'Private launch date is Friday' in messages[0]['content']
    yield 'Friday [1].'

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'OPENPRESENCE_DB':str(Path(tmp)/'test.sqlite')}), patch('openpresence.app.stream_answer',fake_model), TestClient(app) as client, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(5000);page.on('dialog',lambda d:d.accept())
    def bridge(req):
        headers=req['headers'];
        r=client.request(req['method'],req['url'],headers=headers,content=req['body'] or None)
        return {'status':r.status_code,'body':r.text,'type':r.headers.get('Content-Type','text/plain')}
    page.expose_function('bridge',bridge)
    page.goto('about:blank#op='+BOOTSTRAP_TOKEN);page.set_content(html);page.add_style_tag(content=(ROOT/'web/style.css').read_text())
    page.evaluate("""()=>{window.fetch=async(url,opt={})=>{const r=await window.bridge({url,method:opt.method||'GET',headers:opt.headers||{},body:opt.body||null});return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}}""")
    page.add_script_tag(content=js)
    page.locator('[data-page=studio]').click();page.get_by_text('Saved locally on this computer.').wait_for()
    page.locator('#newProfile').click();page.get_by_text('New agent created.',exact=False).wait_for()
    page.locator('#name').fill('Engineering');page.locator('#saveProfile').click();page.get_by_text('Profile saved.').wait_for();assert page.locator('#profileSelect option:checked').inner_text()=='Engineering'
    page.locator('[data-avatar=orbit]').click();page.locator('#saveProfile').click();page.get_by_text('Profile saved.').wait_for();page.locator('[data-expression=happy]').click();page.wait_for_function("document.querySelector('#mouth').getAttribute('d')==='M162 182 Q180 205 198 182'")
    if os.getenv('OP_STUDIO_SCREENSHOT'):page.screenshot(path=os.environ['OP_STUDIO_SCREENSHOT'])
    page.locator('[data-page=knowledge]').click();page.locator('#documentTitle').fill('Release plan');page.locator('#documentBody').fill('Private launch date is Friday');page.locator('#addDocument').click();page.get_by_text('Saved to this agent’s library.').wait_for();page.locator('#documentList').get_by_text('Release plan').wait_for()
    if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.locator('[data-page=companion]').click();page.locator('#speak').uncheck();page.locator('#useKnowledge').check();page.locator('#prompt').fill('What is the launch date?');page.locator('#send').click();page.get_by_text('Friday [1].',exact=True).wait_for();page.locator('.source-list summary').click();page.get_by_text('Private launch date is Friday',exact=True).wait_for()
    page.locator('details:has(#saveChat) > summary').click();page.locator('#stop').wait_for(state='visible');page.wait_for_function("document.getElementById('stop').disabled");page.locator('#saveChat').click();page.get_by_text('Chat saved on this computer.',exact=True).wait_for();page.locator('#clear').click();page.locator('#restoreChat').click();page.get_by_text('Saved chat restored.').wait_for();page.get_by_text('Friday [1].',exact=True).wait_for()
    page.locator('[data-page=studio]').click();page.locator('#profileSelect').select_option('default');page.get_by_text('Switched to Nova.').wait_for();page.locator('[data-page=knowledge]').click();page.get_by_text('Your library is empty.',exact=False).wait_for();assert not page.locator('#documentList').get_by_text('Release plan').count()
    page.locator('[data-page=studio]').click();page.locator('#profileSelect').select_option(label='Engineering');page.get_by_text('Switched to Engineering.').wait_for();page.locator('[data-page=knowledge]').click();page.locator('#documentList').get_by_text('Release plan').wait_for();page.locator('#documentList button').click();page.get_by_text('Document removed.').wait_for();assert not page.locator('#documentList').get_by_text('Release plan').count()
    page.locator('[data-page=companion]').click();page.locator('#restoreChat').click();page.get_by_text('Saved chat restored.').wait_for();page.get_by_text('Friday [1].',exact=True).wait_for();page.locator('#deleteChat').click();page.get_by_text('Saved chat deleted.').wait_for();page.locator('#themeToggle').click();assert page.locator('html').get_attribute('data-theme')=='light'
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors,errors
    browser.close()
print('PASS: real FastAPI + SQLite through browser bridge; create, save, switch, isolate, retrieve, cite, remove, save/restore/delete chat, light theme, mobile viewport.')
