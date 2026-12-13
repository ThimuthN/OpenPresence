"""Isolated UI test: inject source + controlled API fixtures into about:blank.
No navigation to a restricted host, no live meeting, no model inference.
"""
import base64
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpresence.voice import synthesize_timed,voice_available
ROOT=Path(__file__).resolve().parent.parent
html=(ROOT/'web/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
# Use local bundled SVG assets as embedded data for isolated inspection.
for name in ['nova','orbit','miso','sage']:
    data=base64.b64encode((ROOT/f'web/characters/{name}.svg').read_bytes()).decode()
    html=html.replace(f'/assets/characters/{name}.svg',f'data:image/svg+xml;base64,{data}')
js=(ROOT/'web/presentation-channel.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+(ROOT/'web/voice-turn.js').read_text(encoding='utf-8').replace('export class','class')+'\n'+(ROOT/'web/speech-segments.js').read_text(encoding='utf-8').replace('export class','class')+'\n'+(ROOT/'web/aster.js').read_text(encoding='utf-8').replace('export function','function').replace('export async function','async function')+'\n'+(ROOT/'web/characters.js').read_text(encoding='utf-8').replace('export const characters','const characters')+'\n'+(ROOT/'web/camera-output.js').read_text(encoding='utf-8').replace('export class','class').replace("import {mouthPath} from './presentation-channel.js';",'')+'\n'+(ROOT/'web/app.js').read_text(encoding='utf-8').replace("import {CameraRenderer} from './camera-output.js';",'').replace("import {characters} from './characters.js';",'').replace("import {loadAster} from './aster.js';",'').replace("import {SpeechQueue} from './speech-segments.js';",'').replace("import {VoiceTurn,SpeechInterrupt} from './voice-turn.js';",'').replace("import {presentationFrame,parseVisemes,visemeAt,mouthPath} from './presentation-channel.js';",'')
js=(ROOT/'web/conversation-context.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+js.replace("import {recentContext} from './conversation-context.js';",'')
audio,timeline=synthesize_timed('Mom, we see you. Hello from OpenPresence.') if voice_available() else (b'',[])
wav=base64.b64encode(audio).decode()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('dialog',lambda d:d.accept());page.set_content(html);page.add_style_tag(content=(ROOT/'web/style.css').read_text(encoding='utf-8'))
    page.evaluate('''({wav,timeline})=>{let meeting='idle';window.fetch=async (url,opt={})=>{let obj={};if(url==='/api/session')obj={token:'test',speech:!!wav,transcription_installed:false,remote_enabled:false};else if(url==='/api/diagnostics'){window.setupChecks=(window.setupChecks||0)+1;obj={os:'Windows',gpus:[{name:'RTX fixture',vram_mib:8192}],cpu_threads:12,ram_mib:16384,data_disk_free_mib:51200,ollama_running:window.setupChecks>1,models:window.setupChecks>2?['qwen3:4b']:[],recommended_model:'qwen3:4b',vrm_renderer:false,meeting_client_mode:'builtin-http',model_work:{busy:window.setupChecks===1,operation:window.setupChecks===1?'download':null}};}else if(url==='/api/models/pull'){throw Error('Setup must not auto-download');}else if(url==='/api/models/benchmark'){const q=JSON.parse(opt.body);if(q.endpoint!=='http://127.0.0.1:11434'||q.key||!q.consent)throw Error('Benchmark leaked settings');obj={model:q.model,first_text_ms:240,total_ms:1420,characters:128,characters_per_second:90.1};}else if(url==='/api/chat'){const req=JSON.parse(opt.body);(window.contextRequests??=[]).push(req.messages.map(m=>({role:m.role,size:Array.from(m.content).length})));return new Response('{"delta":"Fixture answer."}\\n{"done":true}\\n');}else if(url==='/api/speech')return new Response(Uint8Array.from(atob(wav),c=>c.charCodeAt(0)),{headers:{'X-OP-Visemes':JSON.stringify(timeline)}});else if(url.endsWith('/preflight')){const data=JSON.parse(opt.body);if(!data.consent||meeting!=='idle')throw Error('Unapproved compatibility check');obj={compatible:true,protocol:'2025-06-18',missing_tools:[],incompatible_tools:[],transcript_resource:true};}else if(url.endsWith('/join')){if(window.delayJoin)await new Promise(resolve=>setTimeout(resolve,300));meeting='connected';obj={state:meeting}}else if(url.endsWith('/leave')){meeting='idle';obj={state:meeting}}else if(url.endsWith('/assist')){let request=JSON.parse(opt.body);obj=request.cursor?{cursor:'next',text:'New local answer.',question:'What is next?'}:{cursor:'base',text:null};}else if(url.endsWith('/draft'))obj={text:'Approved draft.'};else if(url.endsWith('/participants'))obj={names:['Alex','Nova (AI)']};else if(url.endsWith('/transcript'))obj={text:'Participant: Hello'};else if(url.endsWith('/speak'))obj={submitted:true};else obj={state:meeting,client_installed:true};return new Response(JSON.stringify(obj),{headers:{'Content-Type':'application/json'}})}}''',{'wav':wav,'timeline':timeline})
    page.add_script_tag(content=js)
    page.wait_for_function("document.querySelector('#voiceStatus').textContent.includes('Local speech')")
    page.keyboard.press('Alt+s');assert page.locator('#studio').is_visible()
    assert page.locator('#profileSelect').evaluate('(el)=>el===document.activeElement')
    page.keyboard.press('Alt+m');assert page.locator('#companion').is_visible()
    assert page.locator('#prompt').evaluate('(el)=>el===document.activeElement')
    assert page.locator('#stage').get_attribute('data-state')=='idle'
    if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.locator('#openSetup').click();page.wait_for_function("!document.querySelector('#setupReport').hidden")
    assert page.locator('#setupRAM').inner_text()=='16.0 GiB'
    assert 'AI engine is busy' in page.locator('#diagnosticText').inner_text()
    assert page.locator('#setupInstall').is_visible() and page.locator('#setupRecommended').is_disabled()
    page.locator('#diagnose').click();page.wait_for_function("!document.querySelector('#setupRecommended').disabled")
    assert 'AI engine is available' in page.locator('#diagnosticText').inner_text()
    page.locator('#setupRecommended').click();assert page.locator('#downloadModel').input_value()=='qwen3:4b'
    assert page.locator('#pullModel').evaluate('(el)=>el===document.activeElement')
    page.locator('#diagnose').click();page.get_by_role('button',name='Use qwen3:4b',exact=True).wait_for()
    page.locator('#model').fill('previous-model');page.locator('#setupRecommended').click();assert page.locator('#model').input_value()=='qwen3:4b'
    if os.getenv('OP_SETUP_SCREENSHOT'):page.locator('#setupReport').screenshot(path=os.environ['OP_SETUP_SCREENSHOT'])
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.set_viewport_size({'width':1440,'height':900})
    page.locator('[data-page=companion]').click()
    if wav:
        page.locator('#voicePreview').click();page.wait_for_function("document.querySelector('#stage').dataset.state==='speaking'");page.wait_for_function("document.querySelector('#mouth').getAttribute('fill')==='var(--accent)'");
        if timeline:
            page.wait_for_function("['wide','round','teeth'].includes(document.querySelector('#stage').dataset.viseme)")
        page.locator('#stop').click();assert page.locator('#stage').get_attribute('data-state')=='idle'
    page.locator('[data-page=studio]').click();page.locator('[data-avatar=miso]').click();assert page.locator('#stage').get_attribute('data-character')=='miso';page.locator('[data-avatar=orbit]').click();assert page.locator('#stage').get_attribute('data-character')=='orbit'
    assert page.locator('#studioStageMount #stage').is_visible();page.locator('[data-expression=happy]').click();page.wait_for_function("document.querySelector('#mouth').getAttribute('d')==='M162 182 Q180 205 198 182'");assert page.locator('#stageStatus').inner_text()=='Preview: Smile';page.locator('[data-expression=surprised]').click();page.wait_for_function("document.querySelector('#mouth').getAttribute('fill')==='var(--accent)'");assert page.locator('#stageStatus').inner_text()=='Preview: Surprised';page.locator('[data-expression=neutral]').click();
    if os.getenv('OP_STUDIO_SCREENSHOT'):page.screenshot(path=os.environ['OP_STUDIO_SCREENSHOT'],full_page=True)
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.set_viewport_size({'width':1440,'height':900})
    page.locator('[data-page=engine]').click();page.locator('#key').fill('fixture-secret');page.locator('#endpoint').fill('http://127.0.0.1:1234/v1');assert page.locator('#key').input_value()=='';page.locator('#endpoint').fill('http://127.0.0.1:11434');page.locator('#benchmarkModel').click();page.wait_for_function("!document.querySelector('#benchmarkResult').hidden");assert page.locator('#benchmarkFirst').inner_text()=='0.24 s'
    if os.getenv('OP_BENCHMARK_SCREENSHOT'):page.screenshot(path=os.environ['OP_BENCHMARK_SCREENSHOT'],full_page=True)
    page.locator('[data-page=companion]').click();page.locator('#speak').uncheck();page.locator('#prompt').fill('Hello');page.locator('#send').click();page.get_by_text('Fixture answer.').wait_for();page.wait_for_function("document.querySelector('#stage').dataset.state==='idle'")
    # Three long turns used to overflow the saved-chat budget. Verify the
    # actual outgoing browser request and honest UI state after trimming.
    page.locator('#clear').click()
    for i in range(3):
        page.locator('#prompt').fill(chr(65+i)*10000)
        page.locator('#send').click()
        page.wait_for_function("document.querySelector('#stage').dataset.state==='idle'")
    assert page.locator('#contextNotice').is_visible()
    assert page.locator('#messages').inner_text().count('Fixture answer.')==3
    assert page.evaluate("window.contextRequests.every(ms=>ms.length<=23&&ms.reduce((n,m)=>n+m.size,0)<=32000&&ms[0].role==='user'&&ms.at(-1).role==='user')")
    page.locator('#clear').click();assert page.locator('#contextNotice').is_hidden()
    page.locator('[data-page=meetings]').click();page.locator('#meetingPreflight').click();page.get_by_text('Advertised capabilities match (MCP 2025-06-18).',exact=False).wait_for();page.locator('#meetingUrl').fill('https://meet.google.com/abc-defg-hij');assert page.locator('#joinMeeting').is_disabled();page.locator('#meetingConsent').check();page.locator('#meetingUrl').fill('https://meet.google.com/xyz-abcd-efg');assert not page.locator('#meetingConsent').is_checked();assert page.locator('#joinMeeting').is_disabled();page.locator('#meetingConsent').check();page.locator('#joinMeeting').click();assert page.locator('#meetingUrl').is_disabled();page.locator('#meetingQuestion').fill('What should I say?');assert page.locator('#meetingPreflight').is_disabled();page.locator('#draftMeeting').click();page.wait_for_function("document.querySelector('#meetingReply').value==='Approved draft.'");page.locator('#speakMeeting').click();page.locator('#readTranscript').click();page.get_by_text('Participant: Hello').wait_for();page.locator('#liveTranscript').check();page.wait_for_function("document.querySelector('#transcriptStatus').textContent.startsWith('Updated')");assert page.locator('#downloadTranscript').is_enabled()
    if os.getenv('OP_MEETING_SCREENSHOT'):page.locator('.meeting-connection').screenshot(path=os.environ['OP_MEETING_SCREENSHOT'])
    with page.expect_download() as downloaded:page.locator('#downloadTranscript').click()
    assert downloaded.value.path().read_text(encoding='utf-8').strip()=='Participant: Hello'
    page.locator('#liveTranscript').uncheck();page.locator('#readParticipants').locator('..').locator('..').locator('summary').click();page.locator('#readParticipants').click();page.locator('#participantsList').get_by_text('Nova (AI)').wait_for();page.locator('#meetingAssist').check();page.wait_for_function("document.querySelector('#meetingReply').value==='New local answer.'",timeout=12000);page.get_by_text('Draft ready. Review before speaking or sending.').wait_for();page.locator('#meetingConsent').uncheck();page.get_by_text('No transcript loaded.').wait_for();assert page.locator('#joinMeeting').is_disabled();assert page.locator('#meetingUrl').is_enabled();assert page.locator('#downloadTranscript').is_disabled();assert not page.locator('#liveTranscript').is_checked();assert page.locator('#participantsList').is_hidden();
    page.evaluate('window.delayJoin=true');page.locator('#meetingConsent').check();page.locator('#joinMeeting').click();page.locator('#meetingConsent').uncheck();page.wait_for_function("document.querySelector('#meetingStatus').textContent.endsWith('idle')");assert page.locator('#joinMeeting').is_disabled();assert page.locator('#speakMeeting').is_disabled()
    page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors,errors
    browser.close()
print('PASS: isolated UI fixture, character switching, chat, consent, draft/speak/transcript/local-assist/leave, mobile viewport.')
