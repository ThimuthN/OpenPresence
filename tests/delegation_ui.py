"""Actual Chromium UI + FastAPI API bridge with a controlled meeting engine."""
import os
import json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from openpresence.app import app,BOOTSTRAP_TOKEN
from openpresence.meetings import MeetingSession
from test_meetings import MockClient
ROOT=Path(__file__).resolve().parent.parent

def source(name):return (ROOT/'web'/name).read_text(encoding='utf-8')

def strip_module(s):return '\n'.join(l for l in s.splitlines() if not l.startswith('import ')).replace('export class','class').replace('export function','function').replace('export async function','async function').replace('export const characters','const characters')
html=source('index.html').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
js='\n'.join(strip_module(source(n)) for n in ['presentation-channel.js','voice-turn.js','speech-segments.js','aster.js','characters.js','camera-output.js','app.js'])
js=(ROOT/'web/conversation-context.js').read_text(encoding='utf-8').replace('export function','function')+'\n'+js.replace("import {recentContext} from './conversation-context.js';",'')
engine=MockClient();meeting=MeetingSession(lambda name:engine)
async def brief_model(provider,endpoint,model,messages,key):
    assert key is None and messages[1]['role']=='user'
    payload=json.loads(messages[1]['content'])
    if 'assignment' in payload:
        assert payload=={'assignment':'Check the greeting evidence.'}
        assert provider=='ollama' and endpoint=='http://127.0.0.1:11434'
        yield 'A proposed answer from a paired client.'
    else:
        assert '[1] A: Hello' in messages[1]['content']
        yield 'Summary: A greeted the group. [1]'
with patch('openpresence.app.stream_answer',brief_model), patch('openpresence.app.meeting',meeting),TestClient(app) as client,sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
    def bridge(req):
        headers=req['headers']
        r=client.request(req['method'],req['url'],headers=headers,content=req['body'] or None)
        return {'status':r.status_code,'body':r.text,'type':r.headers.get('Content-Type','text/plain')}
    page.expose_function('bridge',bridge);page.goto('about:blank#op='+BOOTSTRAP_TOKEN);page.set_content(html);page.add_style_tag(content=source('style.css'))
    page.evaluate('''()=>{window.fetch=async(url,opt={})=>{const r=await bridge({url,method:opt.method||'GET',headers:opt.headers||{},body:opt.body||null});return new Response(r.body,{status:r.status,headers:{'Content-Type':r.type}})}}''')
    page.add_script_tag(content=js);page.locator('[data-page=meetings]').click();page.locator('#meetingUrl').fill('https://meet.google.com/abc-defg-hij');page.locator('#meetingConsent').check();page.locator('#joinMeeting').click()
    page.wait_for_function("!document.querySelector('#generateBrief').disabled")
    page.locator('#briefPanel summary').first.click();page.locator('#generateBrief').click()
    page.wait_for_function("document.querySelector('#briefText').value.includes('A greeted the group')")
    assert page.locator('#briefEvidence').text_content()=='[1] A: Hello'
    page.locator('#briefText').fill('Reviewed: greeting only.')
    with page.expect_download() as download:
        page.locator('#downloadBrief').click()
    assert download.value.suggested_filename=='OpenPresence-meeting-notes.txt'
    assert 'Reviewed: greeting only.' in Path(download.value.path()).read_text(encoding='utf-8')
    page.locator('#briefPanel summary').first.click()
    page.locator('#delegateSummary').click();page.wait_for_function("!document.querySelector('#delegatePair').disabled")
    page.locator('#delegateName').fill('Research');page.locator('#delegateLocalWorker').check();page.locator('#delegatePair').click();page.wait_for_function("document.querySelector('#delegateToken').value.length>30")
    ext={'x-op-delegate':page.locator('#delegateToken').input_value()}
    assert client.get('/api/delegation/transcript',headers=ext).status_code==403
    page.locator('#delegateName').fill('Engineering');page.locator('#delegateTranscript').check();page.locator('#delegatePair').click();page.wait_for_function("document.querySelector('#delegateAgents').textContent.includes('Engineering')");ext2={'x-op-delegate':page.locator('#delegateToken').input_value()};assert ext2!=ext;assert client.get('/api/delegation/transcript',headers=ext2).status_code==200;assert client.get('/api/delegation/transcript',headers=ext).status_code==403
    page.get_by_role('button',name='Revoke Engineering').focus();page.wait_for_timeout(2800);assert page.get_by_role('button',name='Revoke Engineering').evaluate('e=>document.activeElement===e')
    row=page.locator('#delegateAgents .paired-agent').filter(has_text='Research')
    row.locator('summary').click();row.get_by_label('Task for Research').fill('Check the greeting evidence.')
    row.get_by_role('button',name='Assign task to Research').click()
    page.get_by_text('Task assigned. The agent can retrieve it using meeting_status.').wait_for()
    assignment=client.get('/api/delegation/status',headers=ext).json()['assignment']
    assert assignment['text']=='Check the greeting evidence.'
    assert client.get('/api/delegation/status',headers=ext).json()['allow_local_worker']
    assert not client.get('/api/delegation/status',headers=ext2).json()['allow_local_worker']
    assert client.get('/api/delegation/status',headers=ext2).json()['assignment'] is None
    assert client.post('/api/delegation/run-assignment',headers=ext,json={'assignment_id':assignment['id']}).status_code==200
    page.get_by_text('A proposed answer from a paired client.',exact=True).wait_for(timeout=10000)
    if os.getenv('OP_SCREENSHOT'):
        page.locator('#delegateSecret').evaluate('el=>el.hidden=true')
        page.locator('#delegatePanel').scroll_into_view_if_needed();page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.locator('#delegateAccept').click();page.wait_for_function("document.querySelector('#meetingReply').value==='A proposed answer from a paired client.'")
    assert client.get('/api/delegation/status',headers=ext).json()['assignment']['completed']
    assert not any(n=='speak_text' for n,_ in engine.calls)
    page.get_by_role('button',name='Revoke Engineering').click();page.wait_for_function("!document.querySelector('#delegateAgents').textContent.includes('Engineering')");assert client.get('/api/delegation/status',headers=ext2).status_code==403;assert client.get('/api/delegation/status',headers=ext).status_code==200
    page.locator('#delegateRevoke').click();page.wait_for_function("document.querySelector('#delegateToken').value===''&&document.querySelector('#delegateRevoke').disabled")
    assert client.get('/api/delegation/status',headers=ext).status_code==403
    page.locator('#leaveMeeting').click();page.get_by_text('No transcript loaded.').wait_for();assert page.locator('#briefText').input_value()=='';assert page.locator('#briefEvidence').text_content()=='';assert not errors,errors
    browser.close()
print('PASS: real Chromium + FastAPI paired draft, owner-only review, transcript scope and revocation; controlled meeting fixture.')
