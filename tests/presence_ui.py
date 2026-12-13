"""Real BroadcastChannel between same-origin Chromium document and iframe.
The test intercepts window.open to avoid navigating restricted local hosts.
"""
import base64, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpresence.voice import synthesize
ROOT=Path(__file__).resolve().parent.parent

def content(name):
    return (ROOT/'web'/name).read_text(encoding='utf-8')

def strip_module(source):
    return '\n'.join(line for line in source.splitlines() if not line.startswith('import ')).replace('export class','class').replace('export function','function').replace('export async function','async function').replace('export const characters','const characters')

html=content('index.html').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
js='\n'.join(strip_module(content(n)) for n in ['presentation-channel.js','voice-turn.js','speech-segments.js','aster.js','characters.js','camera-output.js','app.js'])
js=(ROOT/'web/conversation-context.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+js.replace("import {recentContext} from './conversation-context.js';",'')
presence_html=content('presence.html').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<link rel="stylesheet" href="/assets/presence.css">','').replace('<script type="module" src="/assets/presence.js"></script>','')
voice=base64.b64encode(synthesize('This is a real system voice. The companion is speaking with synchronized mouth movement.')).decode()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html);page.add_style_tag(content=content('style.css')+content('presence.css'))
    page.evaluate('''voice=>{window.open=(url)=>{window.opened=url;return null};window.fetch=async(url,opt={})=>{let d={};if(url==='/api/session')d={token:'fixture',speech:true,transcription_installed:false};else if(url==='/api/agents')d=[{id:'default',name:'Nova',avatar:'nova',personality:'Concise',accent:'#a9f5c2'}];else if(url.endsWith('/documents'))d=[];else if(url==='/api/speech')return new Response(Uint8Array.from(atob(voice),c=>c.charCodeAt(0)));else d={state:'idle'};return new Response(JSON.stringify(d),{headers:{'Content-Type':'application/json'}})}}''',voice)
    page.add_script_tag(content=js);page.wait_for_function("document.querySelector('#voiceStatus').textContent.includes('available')")
    page.locator('#presentationOpen').click();url=page.evaluate('window.opened');assert url.startswith('/assets/presence.html#') and len(url.split('#')[1])==32 and 'fixture' not in url
    key=url.split('#')[1];page.evaluate('html=>{const f=document.createElement("iframe");f.id="presentationFixture";f.style.cssText="position:fixed;right:0;bottom:0;width:480px;height:270px;z-index:200;background:#182629;pointer-events:none";f.srcdoc=html;document.body.append(f)}',presence_html)
    page.wait_for_function("document.querySelector('#presentationFixture').contentDocument?.getElementById('presenceState')")
    frame=page.locator('#presentationFixture').element_handle().content_frame();frame.add_style_tag(content=content('style.css')+content('presence.css'))
    source='\n'.join(strip_module(content(n)) for n in ['presentation-channel.js','aster.js','characters.js','presence.js']).replace('const key=location.hash.slice(1);',f'const key="{key}";')
    frame.add_script_tag(content=source);frame.get_by_text('At rest',exact=True).wait_for()
    assert frame.evaluate("Math.abs(document.querySelector('#character').getBoundingClientRect().left+document.querySelector('#character').getBoundingClientRect().width/2-innerWidth/2)<4")
    page.locator('#voicePreview').click();frame.get_by_text('Speaking',exact=True).wait_for();frame.wait_for_function("document.querySelector('#mouth').getAttribute('fill')==='var(--accent)'")
    if os.getenv('OP_SCREENSHOT'):page.locator('#presentationFixture').screenshot(path=os.environ['OP_SCREENSHOT'])
    page.locator('#stop').click();frame.get_by_text('At rest',exact=True).wait_for();page.locator('[data-page=studio]').click();page.locator('[data-avatar=sage]').click();frame.wait_for_function("document.querySelector('#stage').dataset.character==='sage' && !!document.querySelector('#sageSkin')");page.locator('#studioVoice').click();frame.get_by_text('Speaking',exact=True).wait_for();frame.wait_for_function("document.querySelector('#mouth').getAttribute('fill')==='#6a343b'");page.locator('#stop').click();page.locator('#presentationOpen').click();frame.get_by_text('Companion disconnected').wait_for(timeout=6000)
    assert not errors,errors
    browser.close()
print('PASS: real Chromium BroadcastChannel, separate visual view, real waveform mouth movement, disconnect timeout; no native camera or meeting tested.')
