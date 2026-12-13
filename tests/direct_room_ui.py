"""Exercise a host with an offline guest over real WebRTC on one PC.

Normal runs isolate the server and use fixture model text and a generated tone. Set
OP_MEETING_PACKAGE to verify an actual private Windows Studio build instead.
"""
import io
import math
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen
import wave

from playwright.sync_api import sync_playwright


def tone_wav():
    data = io.BytesIO()
    with wave.open(data, 'wb') as wav:
        wav.setparams((1, 2, 16000, 0, 'NONE', ''))
        wav.writeframes(b''.join(struct.pack('<h', int(7000*math.sin(math.pi*i/16))) for i in range(32000)))
    return data.getvalue()


def exercise(browser, address, key, temp, live=False):
    errors, requests = [], []
    host = browser.new_page(viewport={'width':1440,'height':900},accept_downloads=True)
    guest = browser.new_page(viewport={'width':1180,'height':800})
    guest.add_init_script("""(()=>{
      const connect=AudioNode.prototype.connect;
      window.remotePeak=0;
      AudioNode.prototype.connect=function(target,...args){
        const result=connect.call(this,target,...args);
        if(target===this.context.destination){
          const meter=this.context.createAnalyser();
          connect.call(this,meter);
          const buf=new Float32Array(meter.fftSize);
          const timer=setInterval(()=>{
            if(meter.context.state==='closed')return clearInterval(timer);
            meter.getFloatTimeDomainData(buf);
            remotePeak=Math.max(remotePeak,...buf);
          },35);
        }
        return result;
      };
    })()""")
    for page in (host,guest):
        page.set_default_timeout(12000)
        page.on('pageerror',lambda err: errors.append(str(err)))
    guest.on('request',lambda r: errors.append('Guest contacted a server') if r.url.startswith('http') else None)
    host.on('request',lambda r: requests.append(r.url.split('/')[-1]) if '/api/' in r.url else None)
    try:
        host.goto(address+'#op='+key)
        host.wait_for_selector('#todayStart')
        host.click('#todayStart')
        note = 'The launch is June 18. Priya is running the demo.'
        host.fill('#taskTitle',note)
        host.click('#taskSubmit')
        host.wait_for_selector('#dailyList li')
        host.keyboard.press('Escape')
        host.click('[data-page=meetings]')
        if live:
            assert host.get_attribute('#stage','data-character')=='ink'
            host.select_option('#callOutfit','1')
        with host.expect_download() as result:
            host.click('#exportGuest')
        path = temp / 'guest.html'
        result.value.save_as(path)
        html = path.read_text(encoding='utf-8')
        assert key not in html and note not in html and 'x-op-token' not in html
        guest.goto(path.as_uri())
        guest.fill('#drName','Maya')
        # Navigate away while the template is in flight. A stale invitation
        # must not appear over another profile or a new conversation.
        def change_view(route):
            host.evaluate("document.querySelector('[data-page=studio]').click()")
            route.continue_()
        host.route('**/assets/direct-room.html',change_view,times=1)
        host.click('#newDirect')
        host.wait_for_selector('#directRoom, #meetingError:not([hidden])',state='attached')
        assert host.locator('#directRoom').count()==0, 'Stale call opened after navigation'
        host.click('[data-page=meetings]')
        host.click('#newDirect')
        host.fill('#drName','Alex')
        host.click('#drConnect')
        host.wait_for_selector('#drCode')
        guest.fill('#drInput',host.input_value('#drCode'))
        guest.click('#drConnect')
        guest.wait_for_selector('#drCode')
        host.fill('#drInput',guest.input_value('#drCode'))
        host.click('#drConnect')
        guest.wait_for_selector('#drRoom')
        host.click('#drInvite')
        guest.wait_for_selector('#drConsentBox')
        assert not host.is_visible('#drAgent') and not guest.is_visible('#drVideo')
        assert 'partner-answer' not in requests and 'speech' not in requests
        guest.click('#drDecline')
        host.click('#drInvite')
        guest.click('#drAllow')
        guest.wait_for_selector('#drAgent')
        assert guest.inner_text('#drAIName')=='Nova'
        if live:
            assert host.get_attribute('#drFeed canvas','data-character')=='ink-01'
        for _ in range(60):
            if guest.evaluate("document.querySelector('#drVideo').videoWidth>0"):break
            guest.wait_for_timeout(100)
        else:raise AssertionError('No avatar video delivered')
        host.click('#drNotes summary')
        host.wait_for_selector('#drTasks option:nth-child(2)',state='attached')
        host.select_option('#drTasks',index=1)
        host.click('#drAdd')
        assert host.input_value('#drContext')==note
        assert 'Priya' not in guest.content()
        if not live:
            host.route('**/api/speech',lambda route: route.fulfill(content_type='audio/wav',body=tone_wav()))
            host.route('**/api/meetings/partner-answer',lambda route: route.fulfill(
                json={'text':'Priya leads the demo.', 'agent_id':'default','name':'Nova','used_transcript':False}))
        guest.fill('#drQuestion','When is the launch, and who is running the demo?')
        guest.click('#drAsk')
        host.wait_for_selector('#drAsked')
        assert 'When is the launch' in host.inner_text('#drAsked')
        with host.expect_response('**/api/speech',timeout=90000) as prepared:
            host.click('#drDraft')
        assert prepared.value.ok
        host.wait_for_selector('#drSpeak:enabled',timeout=65000)
        reply=host.input_value('#drReply')
        guest.wait_for_timeout(350)
        assert 'Priya' in reply and 'Priya' not in guest.content()
        assert guest.evaluate('window.remotePeak') < .01 and not guest.inner_text('#drSpoken')
        host.click('#drSpeak')
        guest.wait_for_selector('#drRoom[data-speaking]')
        assert guest.inner_text('#drSpoken')==reply
        for _ in range(65):
            if guest.evaluate('window.remotePeak') > .01:break
            guest.wait_for_timeout(60)
        else:raise AssertionError('No audible samples received after approval.')
        assert requests.count('speech') == 1, 'Prepared speech was synthesized again'
        print('Received approved caption and non-silent remote audio from a single preparation',flush=True)
        guest.click('#drRemove')
        host.wait_for_selector('#drAgent',state='hidden')
        assert not host.input_value('#drReply') and not host.input_value('#drContext')
        assert not guest.is_visible('#drQA') and guest.is_visible('#drRoom')
        host.click('#drEnd')
        if live:
            assert host.get_attribute('#stage','data-character')=='ink'
        guest.wait_for_selector('#drRoom',state='hidden')
        assert not errors, errors
        print('PASS direct call, decline, consent, live video, private draft, revocation and leave.')
    except Exception:
        for role,page in [('host',host),('guest',guest)]:
            print(role, 'visible controls', page.locator('#directRoom button:visible').evaluate_all(
                '(buttons) => buttons.map(b => b.id)'))
        print(errors)
        raise
    finally:
        host.close()
        guest.close()


def run(check=exercise):
    package = os.getenv('OP_MEETING_PACKAGE')
    with TemporaryDirectory() as folder, sync_playwright() as driver:
        temp = Path(folder)
        key = secrets.token_urlsafe(32)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port = sock.getsockname()[1]
        address = f'http://127.0.0.1:{port}/'
        command = [package] if package else [sys.executable, 'run.py']
        proc = subprocess.Popen([*command,'--no-browser','--port',str(port)],
            env=dict(os.environ,OPENPRESENCE_BOOTSTRAP=key,OPENPRESENCE_DB=str(temp/'test.db')),
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for _ in range(140):
                try:
                    if urlopen(address+'health',timeout=.5).status==200:break
                except OSError:time.sleep(.15)
            else:raise RuntimeError('App did not start.')
            browser=driver.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                args=['--mute-audio','--use-gl=angle',*(['--use-angle=d3d11','--enable-gpu'] if package else ['--use-angle=swiftshader','--enable-unsafe-swiftshader'])])
            try: check(browser,address,key,temp,bool(package))
            finally: browser.close()
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__=='__main__': run()
