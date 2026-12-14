"""Offline two-tab presenter check using the development server, no provider connection."""
import io
import math
import struct
import wave

from playwright.sync_api import expect
from direct_room_ui import run


def tone():
    data = io.BytesIO()
    with wave.open(data, 'wb') as snd:
        snd.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
        snd.writeframes(b''.join(struct.pack('<h', round(7000*math.sin(i*.17))) for i in range(48000)))
    return data.getvalue()


def verify_lobby(host, drafts, live):
    # Change only provider responses, keeping the actual controls and polling.
    session = {'state':'idle'}
    restored = []
    def join(route):
        session.update(state='waiting')
        route.fulfill(json=dict(session,controller_id='c'*32))

    def confirm(route):
        restored.append(route.request.post_data_json)
        session.update(state='connected')
        route.fulfill(json=dict(session))

    def status(route):
        if session['state'] != 'idle':
            assert route.request.headers['x-op-controller'] == 'c'*32
        route.fulfill(json=dict(session))

    def leave(route):
        session.clear()
        session.update(state='idle')
        route.fulfill(json=dict(session))

    for path, handler in [
        ('status',status),
        ('join',join),('confirm-visible',confirm),('leave',leave)
    ]:
        host.route('**/api/meetings/'+path, handler)
    host.fill('#meetingUrl','https://meet.google.com/abc-defg-hij')
    host.check('#meetingConsent')
    host.click('#joinMeeting')
    host.get_by_text('Waiting for the host to admit',exact=False).wait_for()
    assert host.is_disabled('#speakMeeting') and not host.is_disabled('#leaveMeeting')
    session.update(state='confirming',visibility_id='b'*32,expected_name='Nova (AI)')
    host.wait_for_selector('#confirmVisibility:enabled')
    assert host.is_disabled('#readTranscript')
    assert host.is_disabled('#meetingVoiceAsk')
    host.click('#confirmVisibility')
    host.wait_for_selector('#speakMeeting:enabled')
    assert restored==[dict(visibility_id='b'*32,consent=True)]
    if not live:
        host.route('**/api/transcribe',lambda route: route.fulfill(json={'text':'When is the demo?'}))
        before = len(drafts)
        host.click('#meetingVoiceAsk')
        host.wait_for_selector('#meetingVoiceAsk[aria-pressed=true]')
        host.wait_for_timeout(300)
        host.click('#meetingVoiceAsk')
        expect(host.locator('#meetingReply')).to_have_value('Private draft for review.')
        assert len(drafts) == before + 1
        assert drafts[-1]['include_transcript'] and drafts[-1]['question'] == 'When is the demo?'
        assert session['state'] == 'connected'
    host.fill('#meetingQuestion','Private question')
    host.check('#meetingKnowledge')
    host.click('#leaveMeeting')
    host.wait_for_selector('#meetingUrl:enabled')
    assert not host.input_value('#meetingQuestion') and not host.is_checked('#meetingKnowledge')
    host.fill('#meetingUrl','https://meet.google.com/abc-defg-hij')
    host.check('#meetingConsent')
    host.click('#joinMeeting')
    host.get_by_text('Waiting for the host to admit',exact=False).wait_for()
    with host.expect_request('**/api/meetings/leave') as leaving:
        host.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
    assert leaving.value.headers.get('x-op-controller')=='c'*32
    assert leaving.value.headers.get('x-op-token')
    print('PASS provider fixture, lobby, identity check, private cleanup and scoped exit.')


def exercise(browser, address, key, temp, live):
    context = browser.new_context(viewport={'width': 1380, 'height': 860})
    errors, speech, drafts = [], [], []
    context.on('page', lambda p: p.on('pageerror', lambda e: errors.append(str(e))))
    context.on('request', lambda r: errors.append('Off-device request') if
               r.url.startswith('http') and not r.url.startswith(address) else None)
    context.set_default_timeout(16000)
    host = context.new_page()
    try:
        if not live:
            def enable_voice(route):
                response = route.fetch()
                route.fulfill(response=response,json={**response.json(),'transcription_installed':True})
            host.route('**/api/session',enable_voice)
        host.goto(address+'#op='+key)
        host.wait_for_selector('#todayStart')
        host.click('[data-page=meetings]')
        host.click('#presentSetup')
        host.wait_for_selector('#presenterRoom[open]')
        assert host.is_disabled('#presentLaunch')
        host.fill('#presentUrl','https://zoom.us.invalid/j/123456789')
        host.click('#presentCheck')
        host.get_by_text('Use a Google Meet, Microsoft Teams or Zoom invitation.').wait_for()
        assert not host.is_visible('#presentVisit')
        host.fill('#presentUrl','https://teams.cloud.microsoft/meet/123456789?p=private')
        host.click('#presentCheck')
        host.wait_for_selector('#presentVisit')
        assert 'Microsoft Teams' in host.inner_text('#presentVisit')
        host.check('#presentConsent')
        host.fill('#presentUrl','')
        assert host.is_disabled('#presentLaunch') and not host.get_attribute('#presentVisit','href')
        host.check('#presentConsent')
        with context.expect_page() as opened:
            host.click('#presentLaunch')
        audience = opened.value
        audience.click('#enable')
        host.get_by_text('Sound enabled.', exact=False).wait_for()
        assert '#' not in audience.url and key not in audience.content()
        host.locator('#presentContext summary').click()
        host.fill('#presentNotes','Private planning details. The demo is on June 18.')
        if not live:
            def answer(route):
                drafts.append(route.request.post_data_json)
                route.fulfill(json={'agent_id':'default','text':'Private draft for review.'})
            def synthesize(route):
                speech.append(route.request.post_data_json['text'])
                if speech[-1]=='Join us on June 18.' and speech.count(speech[-1])==1:
                    # Aborting a draft fetch cannot interrupt a native speech worker.
                    return route.fulfill(status=409, json={'detail':'Still busy.'})
                route.fulfill(body=tone(),content_type='audio/wav')
            host.route('**/api/meetings/partner-answer',answer)
            host.route('**/api/speech',synthesize)
            host.route('**/api/transcribe',lambda route: route.fulfill(json={'text':'What day is the demo?'}))
            host.check('#presentAuto')
            host.click('#presentMic')
            host.wait_for_selector('#presentMic[aria-pressed=true]')
            host.wait_for_timeout(300)
            host.click('#presentMic')
        else:
            host.fill('#presentQuestion','What day is the demo?')
            host.click('#presentDraft')
        host.wait_for_selector('#presentSpeak:enabled', timeout=75000)
        if not live:
            assert len(drafts)==1 and drafts[0]['include_transcript'] is False
            assert drafts[0]['question']=='What day is the demo?'
        assert audience.inner_text('#caption')=='' and 'Private' not in audience.content()
        host.fill('#presentAnswer','Join us on June 18.')
        host.click('#presentSpeak')
        audience.wait_for_selector('body[data-speaking]')
        assert audience.inner_text('#caption')=='Join us on June 18.'
        if not live:
            assert speech[-2:]==['Join us on June 18.']*2
        host.click('#presentStop')
        audience.wait_for_selector('body:not([data-speaking])')
        assert audience.inner_text('#caption')==''
        host.set_viewport_size({'width':390,'height':770})
        assert host.locator('#presenterRoom').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        host.click('#presentFinish')
        audience.get_by_text('Presentation ended').wait_for()
        assert host.input_value('#presentNotes')==host.input_value('#presentAnswer')==''
        host.click('#presentSetup')
        host.wait_for_selector('#presenterRoom[open]')
        assert host.is_disabled('#presentLaunch')
        host.keyboard.press('Escape')
        host.wait_for_selector('#presenterRoom',state='hidden')
        host.set_viewport_size({'width':1440,'height':900})
        verify_lobby(host, drafts, live)
        assert not errors, errors
        print('PASS link checks, consent reset, private drafting, edited approval, stop, narrow layout, end.')
    finally:
        context.close()


if __name__ == '__main__':
    run(exercise)
