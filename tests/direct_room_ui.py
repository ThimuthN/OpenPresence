"""Exercise a host with an offline guest over real WebRTC on one PC.

Normal runs isolate the server and use a synthetic capture device, fixture
transcription and answer, and a generated tone. Set OP_MEETING_PACKAGE to
verify a private Windows Studio build with typed questions instead.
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


def check_layout(page, state):
    original = page.viewport_size
    for width, height in [(1440, 900), (390, 844)]:
        page.set_viewport_size({'width': width, 'height': height})
        sizes = page.locator('#directRoom').evaluate("""dialog => {
            const box = dialog.getBoundingClientRect();
            return [dialog.scrollWidth - dialog.clientWidth, dialog.scrollHeight - dialog.clientHeight,
                    box.left, box.right, box.top, box.bottom];
        }""")
        dx, dy, left, right, top, bottom = sizes
        assert dx <= 1 and 0 <= left < right <= width and 0 <= top < bottom <= height, (state, width, sizes)
        if width == 1440:
            assert dy <= 1, (state, sizes)
        if output := os.getenv('OP_ROOM_SCREENSHOTS'):
            page.screenshot(path=Path(output) / f'{state}-{width}.png')
    page.set_viewport_size(original)


def installed_guest(browser, address, key):
    '''Only an explicit voice question or Send shares a transcript.'''
    host, guest = browser.new_page(), browser.new_page()
    errors, transcriptions = [], []

    def session(route):
        r = route.fetch()
        route.fulfill(response=r, json={**r.json(), 'transcription_installed': True})

    def transcribe(route):
        transcriptions.append(route.request.headers.get('x-op-token'))
        route.fulfill(json={'text': 'Unreviewed guest words'})

    try:
        for page in (host, guest):
            page.set_default_timeout(12000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.route('**/api/session', session)
            page.goto(address+'#op='+key)
            page.wait_for_selector('#todayStart')
            page.click('[data-page=meetings]')
        guest.route('**/api/transcribe', transcribe)
        host.click('#newDirect')
        guest.click('#joinDirect')
        host.fill('#drName', 'Alex')
        guest.fill('#drName', 'Maya')
        host.click('#drConnect')
        host.wait_for_selector('#drCode')
        guest.fill('#drInput', host.input_value('#drCode'))
        guest.click('#drConnect')
        guest.wait_for_selector('#drCode')
        host.fill('#drInput', guest.input_value('#drCode'))
        host.click('#drConnect')
        host.click('#drInvite')
        guest.wait_for_selector('#drAllow')
        assert guest.is_hidden('#drDictate')
        assert guest.is_hidden('#drVoiceAsk')
        guest.click('#drAllow')
        guest.wait_for_selector('#drAgent')
        assert guest.is_visible('#drDictate')
        guest.click('#drMute')
        guest.wait_for_selector('#drMute[aria-pressed=true]')
        assert guest.is_disabled('#drDictate')
        assert guest.is_disabled('#drVoiceAsk')
        guest.click('#drMute')
        guest.click('#drDictate')
        guest.wait_for_selector('#drDictate[aria-pressed=true]')
        assert guest.is_disabled('#drMute') and guest.is_disabled('#drAsk')
        assert host.inner_text('#drRemoteMic') == 'Call mic off'
        guest.wait_for_timeout(250)
        guest.click('#drDictate')
        guest.wait_for_selector('#drDictationStatus:has-text("before sending")')
        assert len(transcriptions) == 1 and transcriptions[0]
        assert guest.input_value('#drQuestion') == 'Unreviewed guest words'
        assert guest.is_disabled('#drVoiceAsk')
        assert 'Unreviewed guest words' not in host.content()
        assert host.is_hidden('#drAsked')
        check_layout(guest, 'guest-review')
        guest.fill('#drQuestion', 'When is the launch?')
        guest.press('#drQuestion', 'Enter')
        host.wait_for_selector('#drAsked')
        assert host.inner_text('#drAsked') == 'When is the launch?'
        assert host.inner_text('#drAsker') == 'Maya'
        host.click('#drSkip')
        assert 'Alex' in guest.inner_text('#drVoiceHint')
        guest.click('#drVoiceAsk')
        guest.wait_for_selector('#drVoiceAsk[aria-pressed=true]')
        assert guest.is_disabled('#drDictate')
        guest.wait_for_timeout(300)
        guest.click('#drVoiceAsk')
        host.wait_for_selector('#drAsked')
        assert host.inner_text('#drAsked') == 'Unreviewed guest words'
        assert host.inner_text('#drAsker') == 'Maya'
        host.click('#drSkip')
        host.route('**/api/transcribe', lambda route: route.fulfill(json={'text':'Private voice question'}))
        host.route('**/api/meetings/partner-answer', lambda route: route.fulfill(
            json={'text':'Private answer', 'agent_id':'default','name':'Nova','used_transcript':False}))
        host.route('**/api/speech', lambda route: route.fulfill(content_type='audio/wav', body=tone_wav()))
        host.click('#drVoiceAsk')
        host.wait_for_selector('#drVoiceAsk[aria-pressed=true]')
        host.wait_for_timeout(300)
        host.click('#drVoiceAsk')
        host.wait_for_selector('#drSpeak:enabled')
        assert host.input_value('#drReply') == 'Private answer'
        assert 'Private voice question' not in guest.content() and not guest.inner_text('#drSpoken')
        host.click('#drSkip')
        host.check('#drAutoDraft')
        guest.check('#drListen')
        guest.fill('#drQuestion', 'What about next week?')
        guest.click('#drAsk')
        host.wait_for_selector('#drSpeak:enabled')
        assert 'Private answer' not in guest.content()
        assert not guest.inner_text('#drListening')
        # Feed sustained input only into the guest's interruption detector.
        guest.evaluate("""() => {
          const ctx = new AudioContext(), mic = ctx.createMediaStreamDestination();
          const oscillator = ctx.createOscillator();
          oscillator.connect(mic);
          window.testMic = mic.stream;
          const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia = async () => {
            navigator.mediaDevices.getUserMedia = original;
            oscillator.start(ctx.currentTime + .16);
            oscillator.stop(ctx.currentTime + .65);
            return mic.stream;
          };
        }""")
        host.click('#drSpeak')
        guest.wait_for_selector('#drRoom[data-speaking]')
        guest.wait_for_selector('#drVoiceAsk[aria-pressed=true]', timeout=5000)
        assert host.inner_text('#drRemoteMic') == 'Call mic off'
        host.wait_for_selector('#drRoom[data-speaking]', state='hidden')
        host.wait_for_selector('#drSpeak:enabled')
        assert host.inner_text('#drAsked') == 'Unreviewed guest words'
        assert not guest.evaluate('testMic.active')
        assert not guest.inner_text('#drSpoken')
        guest.uncheck('#drListen')
        host.click('#drSpeak')
        guest.click('#drInterrupt')
        guest.wait_for_selector('#drVoiceAsk[aria-pressed=true]')
        guest.click('#drRemove')
        host.wait_for_selector('#drAgent', state='hidden')
        assert guest.is_hidden('#drDictate') and not guest.input_value('#drQuestion')
        assert len(transcriptions) == 3
        assert not host.is_checked('#drAutoDraft') and not guest.is_checked('#drListen')
        guest.click('#drEnd')
        host.wait_for_selector('#drRoom', state='hidden')
        assert not errors, errors
        print('PASS guest mic, consent, review before sending, attribution and removal.')
    finally:
        guest.close()
        host.close()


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
        if not live:
            def with_dictation(route):
                session = route.fetch()
                route.fulfill(response=session, json={**session.json(), 'transcription_installed': True})

            host.route('**/api/session', with_dictation)
            host.route('**/api/transcribe', lambda route: route.fulfill(
                json={'text': 'Private question for this organizer'}))
        host.goto(address+'#op='+key)
        host.wait_for_selector('#todayStart')
        host.fill('#prompt','Remember that I prefer mornings.')
        host.click('#send')
        host.wait_for_selector('#factSave:enabled')
        assert host.input_value('#factText')=='I prefer mornings.'
        assert not host.locator('#factList li').count()
        host.click('#factSave')
        host.wait_for_selector('#factList li')
        host.click('#factList button:has-text("Edit")')
        host.fill('#factText','Private preference for mornings.')
        host.click('#factSave')
        host.get_by_text('Private preference for mornings.',exact=True).wait_for()
        host.click('#memoryDone')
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
        for page, organizer, visitor in [(host,'Local','Remote'), (guest,'Remote','Local')]:
            page.wait_for_selector('#drRemote:not(:empty)')
            assert page.inner_text(f'#dr{organizer}Role') == 'Organizer'
            assert page.inner_text(f'#dr{visitor}Role') == 'Guest'
            assert page.inner_text(f'#dr{organizer}').startswith('Alex')
            assert page.inner_text(f'#dr{visitor}').startswith('Maya')
            assert page.inner_text('#drLocalMic') == page.inner_text('#drRemoteMic') == 'Call mic off'
            assert page.locator('.dr-people > div:first-child strong').inner_text().startswith('Alex')
        host.click('#drInvite')
        guest.wait_for_selector('#drConsentBox')
        assert 'Alex' in guest.inner_text('#drNotice') and 'Nova' in guest.inner_text('#drConsentTitle')
        check_layout(guest, 'consent')
        assert not host.is_visible('#drAgent') and not guest.is_visible('#drVideo')
        assert 'partner-answer' not in requests and 'speech' not in requests
        guest.click('#drDecline')
        host.click('#drInvite')
        guest.click('#drAllow')
        guest.wait_for_selector('#drAgent')
        assert guest.inner_text('#drAIName')=='Nova'
        assert guest.is_hidden('#drDictate')  # No local service on the offline page.
        assert host.inner_text('#drAskLabel') == 'Ask Nova privately'
        assert 'shared with Alex' in guest.inner_text('#drAskLabel')
        assert 'Maya hears Nova' in host.inner_text('#drAudience')
        if live:
            assert host.get_attribute('#drFeed canvas','data-character')=='ink-01'
        for _ in range(60):
            if guest.evaluate("document.querySelector('#drVideo').videoWidth>0"):break
            guest.wait_for_timeout(100)
        else:raise AssertionError('No avatar video delivered')
        host.click('#drNotes summary')
        host.wait_for_selector('#drTasks > option:nth-of-type(2)',state='attached')
        host.wait_for_selector('#drTasks optgroup option',state='attached')
        assert not host.input_value('#drContext')
        host.select_option('#drTasks',label='Private preference for mornings.')
        host.click('#drAdd')
        assert host.input_value('#drContext')=='Private preference for mornings.'
        assert 'Private preference for mornings.' not in guest.content()
        host.fill('#drContext','')
        host.select_option('#drTasks',label=note)
        host.click('#drAdd')
        assert host.input_value('#drContext')==note
        assert 'Priya' not in guest.content()
        check_layout(host, 'context')
        host.click('#drNotes summary')
        if live:
            host.fill('#drQuestion','Private question for this organizer')
        else:
            assert host.inner_text('#drDictate') == 'Dictate & review'
            host.click('#drDictate')
            host.wait_for_selector('#drDictate[aria-pressed=true]')
            assert host.is_disabled('#drMute') and host.is_disabled('#drAsk')
            assert guest.inner_text('#drRemoteMic') == 'Call mic off'
            host.wait_for_timeout(300)
            host.click('#drDictate')
            host.get_by_text('Review your question before asking.').wait_for()
            assert host.input_value('#drQuestion') == 'Private question for this organizer'
            assert guest.evaluate('window.remotePeak') < .01 and guest.is_visible('#drAskForm')
        host.click('#drAsk')
        guest.wait_for_selector('#drAskForm',state='hidden')
        assert 'Private question for this organizer' not in guest.content()
        assert 'Alex' in guest.inner_text('#drNotice')
        host.click('#drSkip')
        guest.wait_for_selector('#drAskForm')
        if not live:
            host.route('**/api/speech',lambda route: route.fulfill(content_type='audio/wav',body=tone_wav()))
            host.route('**/api/meetings/partner-answer',lambda route: route.fulfill(
                json={'text':"Hey Nova, we're launching on June 18. Priya leads the demo.",
                      'agent_id':'default','name':'Nova','used_transcript':False}))
        guest.fill('#drQuestion','Hey, Nova! When is the launch, and who is running the demo?')
        guest.press('#drQuestion', 'Enter')
        host.wait_for_selector('#drAsked')
        assert 'When is the launch' in host.inner_text('#drAsked')
        with host.expect_response('**/api/speech',timeout=90000) as prepared:
            host.click('#drDraft')
        assert prepared.value.ok
        host.wait_for_selector('#drSpeak:enabled',timeout=65000)
        reply=host.input_value('#drReply')
        if not live:
            assert host.inner_text('#drAsked').startswith('Hey, Nova!')
            assert reply == "We're launching on June 18. Priya leads the demo."
            assert prepared.value.request.post_data_json['text'] == reply
        guest.wait_for_timeout(350)
        assert 'Priya' in reply and 'Priya' not in guest.content()
        assert guest.evaluate('window.remotePeak') < .01 and not guest.inner_text('#drSpoken')
        check_layout(host, 'review')
        host.focus('#drReply')
        host.keyboard.press('Tab')
        assert host.locator('#drSpeak:focus-visible').count() == 1
        host.keyboard.press('Enter')
        guest.wait_for_selector('#drRoom[data-speaking]')
        assert guest.inner_text('#drSpoken')==reply
        for _ in range(65):
            if guest.evaluate('window.remotePeak') > .01:break
            guest.wait_for_timeout(60)
        else:raise AssertionError('No audible samples received after approval.')
        assert requests.count('speech') == 1, 'Prepared speech was synthesized again'
        print('Received approved caption and non-silent remote audio from a single preparation',flush=True)
        guest.wait_for_selector('#drRoom[data-speaking]',state='hidden',timeout=65000)
        host.fill('#drQuestion','A follow-up for my eyes only')
        host.click('#drAsk')
        guest.wait_for_selector('#drAskForm',state='hidden')
        assert not guest.text_content('#drAsked') and not guest.text_content('#drAsker')
        assert 'A follow-up for my eyes only' not in guest.content()
        guest.click('#drRemove')
        host.wait_for_selector('#drAgent',state='hidden')
        assert not host.input_value('#drReply') and not host.input_value('#drContext')
        assert not guest.is_visible('#drQA') and guest.is_visible('#drRoom')
        host.click('#drEnd')
        if live:
            assert host.get_attribute('#stage','data-character')=='ink'
        guest.wait_for_selector('#drRoom',state='hidden')
        assert not errors, errors
        if not live:
            installed_guest(browser, address, key)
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
                args=['--mute-audio','--use-gl=angle',*(['--use-angle=d3d11','--enable-gpu'] if package else
                      ['--use-angle=swiftshader','--enable-unsafe-swiftshader',
                       '--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])])
            try: check(browser,address,key,temp,bool(package))
            finally: browser.close()
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__=='__main__': run()
