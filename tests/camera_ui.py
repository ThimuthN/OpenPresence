"""Actual Chromium compositor -> authenticated FastAPI frame transport -> fake camera device."""
import base64
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from openpresence.app import app, BOOTSTRAP_TOKEN
from openpresence.camera import CameraOutput, FRAME_BYTES
from test_camera import FakeCamera

ROOT=Path(__file__).resolve().parent.parent

def source(name):return (ROOT/'web'/name).read_text(encoding='utf-8')
def strip_module(s):return '\n'.join(l for l in s.splitlines() if not l.startswith('import ')).replace('export class','class').replace('export function','function').replace('export async function','async function').replace('export const characters','const characters')
html=source('index.html').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
js='\n'.join(strip_module(source(n)) for n in ['presentation-channel.js','voice-turn.js','speech-segments.js','aster.js','characters.js','camera-output.js','app.js'])
js=(ROOT/'web/conversation-context.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+js.replace("import {recentContext} from './conversation-context.js';",'')

class Device(FakeCamera):
    def send(self,frame):
        self.frames.append(frame)
        if len(self.frames)>10:self.frames.pop(0)

device=Device();output=CameraOutput(factory=lambda:device)
with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'OPENPRESENCE_DB':str(Path(tmp)/'test.sqlite')}),patch('openpresence.app.camera_output',output),TestClient(app) as client,sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_default_timeout(12000)
    def bridge(req):
        body=base64.b64decode(req['body']) if req.get('binary') else req['body'] or None
        r=client.request(req['method'],req['url'],headers=req['headers'],content=body)
        return {'status':r.status_code,'body':base64.b64encode(r.content).decode() if req['url'].endswith('.vrm') else r.text,'type':r.headers.get('Content-Type','text/plain')}
    page.expose_function('bridge',bridge);page.goto('about:blank#op='+BOOTSTRAP_TOKEN);page.set_content(html);page.add_style_tag(content=source('style.css'))
    page.evaluate('''()=>{window.fetch=async(url,opt={})=>{let body=opt.body||null,binary=body instanceof Uint8Array;if(binary){let s='';for(let i=0;i<body.length;i+=8192)s+=String.fromCharCode(...body.subarray(i,i+8192));body=btoa(s)}const r=await bridge({url,method:opt.method||'GET',headers:opt.headers||{},body,binary});return new Response(url.endsWith('.vrm')?Uint8Array.from(atob(r.body),c=>c.charCodeAt(0)):r.body,{status:r.status,headers:{'Content-Type':r.type}})}}''')
    page.add_script_tag(content=js)
    page.locator('[data-page=studio]').click();page.get_by_text('Saved locally on this computer.').wait_for()
    page.locator('[data-page=meetings]').click();page.get_by_text('Avatar video for your own call',exact=True).click();page.locator('#startCamera').click()
    page.get_by_text('Avatar video active on',exact=False).wait_for();page.wait_for_timeout(700)
    assert device.frames and len(device.frames[-1])==FRAME_BYTES
    # Bright central pixels prove that character geometry (not merely background/label) reached the sink.
    first=device.frames[-1]
    assert sum(first[i]>110 and first[i+1]>110 and first[i+2]>110 for y in range(40,300) for x in range(180,460) for i in [(y*640+x)*3])>1000
    before=page.evaluate('''async()=>{const renderer=new CameraRenderer({original:originalCharacter,characters,loadAster});const frame={character:'sage',name:'Sage',accent:'#a9f5c2',state:'idle',mouth:0,reduced:true};await renderer.render(frame);const first=renderer.canvas.toDataURL();await renderer.render({...frame,state:'speaking',mouth:.9});const next=renderer.canvas.toDataURL();renderer.dispose();return first!==next}''')
    assert before,'speech mouth did not change pixels'
    if os.getenv('OP_SCREENSHOT'):
        raw=page.evaluate('cameraJob.renderer.canvas.toDataURL("image/png")').split(',',1)[1];Path(os.environ['OP_SCREENSHOT']).write_bytes(base64.b64decode(raw))
    # Bundled mesh also produces camera pixels independent of the visible stage.
    page.locator('[data-page=studio]').click();page.locator('#asterAvatar').click();page.wait_for_function("config.character==='aster'");page.locator('[data-page=meetings]').click()
    page.wait_for_function('cameraJob?.renderer?.aster!==null');page.wait_for_timeout(500)
    assert device.frames and len(set(device.frames[-1]))>20
    page.locator('#cameraStopGlobal').click();page.get_by_text('Camera stopped.',exact=True).wait_for();page.wait_for_timeout(350)
    assert device.closed and output.status()['state']=='idle';assert not errors,errors
    browser.close()
print('PASS: actual bundled avatar pixels + speech morph, Aster offscreen render, authenticated RGB transport, global stop; controlled virtual device.')
