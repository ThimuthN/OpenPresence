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
html=(ROOT/'web/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
for name in ['nova','orbit','miso','sage']:
    data=base64.b64encode((ROOT/f'web/characters/{name}.svg').read_bytes()).decode()
    html=html.replace(f'/assets/characters/{name}.svg',f'data:image/svg+xml;base64,{data}')
js=(ROOT/'web/presentation-channel.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+(ROOT/'web/voice-turn.js').read_text(encoding='utf-8').replace('export class','class')+'\n'+(ROOT/'web/speech-segments.js').read_text(encoding='utf-8').replace('export class','class')+'\n'+(ROOT/'web/aster.js').read_text(encoding='utf-8').replace('export function','function').replace('export async function','async function')+'\n'+(ROOT/'web/characters.js').read_text(encoding='utf-8').replace('export const characters','const characters')+'\n'+(ROOT/'web/camera-output.js').read_text(encoding='utf-8').replace('export class','class').replace("import {mouthPath} from './presentation-channel.js';",'')+'\n'+(ROOT/'web/app.js').read_text(encoding='utf-8').replace("import {CameraRenderer} from './camera-output.js';",'').replace("import {characters} from './characters.js';",'').replace("import {loadAster} from './aster.js';",'').replace("import {SpeechQueue} from './speech-segments.js';",'').replace("import {VoiceTurn,SpeechInterrupt} from './voice-turn.js';",'').replace("import {presentationFrame,parseVisemes,visemeAt,mouthPath} from './presentation-channel.js';",'')
js=(ROOT/'web/conversation-context.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+js.replace("import {recentContext} from './conversation-context.js';",'')

async def fake_model(provider,endpoint,model,messages,key):
    assert 'Private launch date is Friday' not in messages[0]['content']
    assert 'Private launch date is Friday' in json.dumps(json.loads(messages[-1]['content'])['private_reference_excerpts'])
    yield 'Friday [1].'

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'OPENPRESENCE_DB':str(Path(tmp)/'test.sqlite'),'OPENPRESENCE_ALLOW_REMOTE':'1'}), patch('openpresence.app.stream_answer',fake_model), TestClient(app) as client, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(5000);page.on('dialog',lambda d:d.accept())
    def bridge(req):
        headers=req['headers'];
        if req.get('upload'):
            u=req['upload'];r=client.request(req['method'],req['url'],headers=headers,files={'backup':(u['name'],base64.b64decode(u['bytes']))},data={'password':u['password']})
        else:r=client.request(req['method'],req['url'],headers=headers,content=req['body'] or None)
        content_type=r.headers.get('Content-Type','text/plain');binary=content_type.startswith('application/octet-stream')
        return {'status':r.status_code,'body':base64.b64encode(r.content).decode() if binary else r.text,'binary':binary,'type':content_type}
    page.expose_function('bridge',bridge)
    page.goto('about:blank#op='+BOOTSTRAP_TOKEN);page.set_content(html);page.add_style_tag(content=(ROOT/'web/style.css').read_text(encoding='utf-8'))
    page.evaluate("""()=>{window.fetch=async(url,opt={})=>{let body=opt.body||null,upload=null;if(body instanceof FormData){const file=body.get('backup');const bytes=new Uint8Array(await file.arrayBuffer());upload={name:file.name,bytes:btoa(Array.from(bytes,v=>String.fromCharCode(v)).join('')),password:body.get('password')};body=null;}const r=await window.bridge({url,method:opt.method||'GET',headers:opt.headers||{},body,upload});return new Response(r.binary?Uint8Array.from(atob(r.body),v=>v.charCodeAt(0)):r.body,{status:r.status,headers:{'Content-Type':r.type}})}}""")
    page.add_script_tag(content=js)
    page.locator('[data-page=studio]').click();page.get_by_text('Saved locally on this computer.').wait_for()
    page.locator('#newProfile').click();page.get_by_text('New agent created.',exact=False).wait_for()
    page.locator('#name').fill('Engineering');page.locator('#saveProfile').click();page.get_by_text('Profile saved.').wait_for();assert page.locator('#profileSelect option:checked').inner_text()=='Engineering';original_agent=page.locator('#profileSelect').input_value()
    page.locator('#makePortrait').click()
    for index,value in enumerate('423311'):
        page.locator('#portraitOptions select').nth(index).select_option(value)
    page.locator('#name').fill('Portrait test')
    page.locator('#saveProfile').click()
    page.wait_for_function("document.querySelector('#profileSelect option:checked').textContent==='Portrait test'")
    page.locator('#profileSelect').select_option('default')
    page.get_by_text('Switched to Nova.').wait_for()
    page.locator('#profileSelect').select_option(original_agent)
    page.get_by_text('Switched to Portrait test.').wait_for()
    assert page.locator('#stage').get_attribute('data-character')=='p1-423311'
    assert page.locator('#character .portrait').is_visible()
    page.locator('#reduceMotion').check()
    page.wait_for_function("document.querySelector('.portrait .gaze').getAttribute('transform')==='translate(0.0 0.0)'")
    viewport = page.viewport_size
    page.locator('#name').fill('Long name ' * 6)
    page.locator('[data-page=companion]').click()
    for width in (320, 390):
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('''() => {
            const bounds = selector => document.querySelector(selector).getBoundingClientRect();
            return bounds('.portrait').bottom < bounds('.stage-bottom').top &&
                bounds('#stop').right <= bounds('#stage').right &&
                bounds('#avatarName').width > 0;
        }''')
    page.set_viewport_size(viewport)
    page.locator('[data-page=studio]').click()
    page.locator('#reduceMotion').uncheck()
    page.locator('#name').fill('Engineering')
    page.locator('[data-avatar=sage]').click();page.locator('#saveProfile').click();page.get_by_text('Profile saved.').wait_for();page.locator('[data-expression=happy]').click();page.wait_for_function("document.querySelector('#mouth').getAttribute('d')==='M162 182 Q180 205 198 182'")
    if os.getenv('OP_STUDIO_SCREENSHOT'):page.screenshot(path=os.environ['OP_STUDIO_SCREENSHOT'])
    page.locator('[data-page=engine]').click();page.locator('#speechRate').fill('145');page.locator('#saveAgentVoice').click();page.get_by_text('Saved voice for Engineering.',exact=True).wait_for()
    page.locator('#model').fill('qwen3:1.7b');page.locator('#saveAgentEngine').click();page.get_by_text('Saved model for Engineering.',exact=True).wait_for()
    page.locator('#key').fill('ephemeral-fixture-key')
    page.locator('[data-page=knowledge]').click();page.locator('#documentTitle').fill('Release plan');page.locator('#documentBody').fill('Private launch date is Friday');page.locator('#addDocument').click();page.get_by_text('Saved to this agent’s library.').wait_for();page.locator('#documentList').get_by_text('Release plan').wait_for()
    if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.locator('[data-page=companion]').click();page.locator('#speak').uncheck();page.locator('#useKnowledge').check();page.locator('#prompt').fill('What is the launch date?');page.locator('#send').click();page.get_by_text('Friday [1].',exact=True).wait_for();page.locator('.source-list summary').click();page.get_by_text('Private launch date is Friday',exact=True).wait_for()
    page.locator('details:has(#saveChat) > summary').click();page.locator('#stop').wait_for(state='visible');page.wait_for_function("document.getElementById('stop').disabled");page.locator('#saveChat').click();page.get_by_text('Chat saved on this computer.',exact=True).wait_for();page.locator('#clear').click();page.locator('#restoreChat').click();page.get_by_text('Saved chat restored.').wait_for();page.get_by_text('Friday [1].',exact=True).wait_for()
    page.locator('[data-page=knowledge]').click();page.locator('#privacyPanel summary').click();page.locator('#saveRetention').wait_for(state='visible');page.wait_for_function("!document.getElementById('saveRetention').disabled")
    page.locator('#chatRetention').select_option('30');page.locator('#saveRetention').click();page.get_by_text('Retention policy saved.').wait_for()
    page.locator('#backupPassword').fill('local private backup password');
    with page.expect_download() as dl:
        page.locator('#exportBackup').click()
    archive=Path(tmp)/'agent.opbackup';dl.value.save_as(archive);assert archive.read_bytes().startswith(b'OPBACKUP\x01');assert b'Private launch date' not in archive.read_bytes()
    assert page.locator('#backupPassword').input_value()==''
    if os.getenv('OP_PRIVACY_SCREENSHOT'):page.screenshot(path=os.environ['OP_PRIVACY_SCREENSHOT'],full_page=True)
    page.locator('#restoreFile').set_input_files(archive);page.locator('#backupPassword').fill('local private backup password');page.locator('#restoreBackup').click();page.get_by_text('Backup restored as a new agent.',exact=False).wait_for();assert page.locator('#documentList').get_by_text('Release plan').count()==1;assert page.locator('#chatRetention').input_value()=='30';assert page.locator('#key').input_value()=='';assert page.locator('#model').input_value()=='qwen3:4b'
    page.locator('#eraseAgentData').click();page.get_by_text('Saved data erased.',exact=False).wait_for();assert not page.locator('#documentList').get_by_text('Release plan').count()
    page.locator('#privacyPanel summary').click()
    page.locator('[data-page=studio]').click();page.locator('#profileSelect').select_option('default');page.get_by_text('Switched to Nova.').wait_for();assert page.locator('#speechRate').input_value()=='165';page.locator('[data-page=knowledge]').click();page.get_by_text('Your library is empty.',exact=False).wait_for();assert not page.locator('#documentList').get_by_text('Release plan').count()
    page.locator('[data-page=studio]').click();page.locator('#profileSelect').select_option(original_agent);page.get_by_text('Switched to Engineering.').wait_for();assert page.locator('#speechRate').input_value()=='145';assert page.locator('#model').input_value()=='qwen3:1.7b';assert page.locator('#key').input_value()=='';page.locator('[data-page=knowledge]').click();page.locator('#documentList').get_by_text('Release plan').wait_for();page.locator('#documentList button').click();page.get_by_text('Document removed.').wait_for();assert not page.locator('#documentList').get_by_text('Release plan').count()
    page.locator('[data-page=companion]').click();page.locator('#restoreChat').click();page.get_by_text('Saved chat restored.').wait_for();page.get_by_text('Friday [1].',exact=True).wait_for();page.locator('#deleteChat').click();page.get_by_text('Saved chat deleted.').wait_for();page.locator('#themeToggle').click();assert page.locator('html').get_attribute('data-theme')=='dark'
    page.locator('#themeToggle').click();assert page.locator('html').get_attribute('data-theme')=='light'
    # External presets remain dormant after switching away and back, even on an
    # opt-in remote-enabled launch. No network requests are made to that endpoint.
    page.locator('[data-page=engine]').click();page.locator('#provider').select_option('compatible');page.locator('#endpoint').fill('https://example.org/v1');page.locator('#model').fill('external-fixture');page.locator('#saveAgentEngine').click();page.get_by_text('Saved model for Engineering.',exact=True).wait_for();page.locator('#key').fill('external-fixture-key')
    page.locator('[data-page=studio]').click();page.locator('#profileSelect').select_option('default');page.get_by_text('Switched to Nova.').wait_for();page.locator('#profileSelect').select_option(original_agent);page.get_by_text('Switched to Engineering.').wait_for()
    page.locator('[data-page=engine]').click();assert page.locator('#endpoint').input_value()=='http://127.0.0.1:11434';assert page.locator('#key').input_value()=='';page.locator('#useSavedEngine').wait_for(state='visible');page.locator('#useSavedEngine').click();assert page.locator('#endpoint').input_value()=='https://example.org/v1';assert page.locator('#key').input_value()==''
    page.locator('#provider').select_option('ollama');page.locator('#endpoint').fill('http://127.0.0.1:11434');page.locator('#model').fill('qwen3:1.7b');page.locator('#saveAgentEngine').click();page.get_by_text('Saved model for Engineering.',exact=True).wait_for()
    if os.getenv('OP_ENGINE_SCREENSHOT'):page.screenshot(path=os.environ['OP_ENGINE_SCREENSHOT'])
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors,errors
    browser.close()
print('PASS: real FastAPI + SQLite through browser bridge; create, save, switch, isolate, retrieve, cite, remove, save/restore/delete chat, encrypted backup download/restore/erase, light theme, mobile viewport.')
