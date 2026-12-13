"""Offline host dictation. Real Web Audio/MediaRecorder, synthetic tones, stub peer and STT."""
import os
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:8765/'


HOST = """async () => {
  const {createMeetingMic} = await import('/meeting-mic.js');
  const {startDirectRoom} = await import('/direct-room.js');
  const el = key => document.getElementById('dr'+key);
  const check = (condition, name) => { if (!condition) throw Error(name); };
  async function wait(predicate, name) {
    for (let i=0; i<250; i++) {
      if (predicate()) return;
      await new Promise(resolve => setTimeout(resolve,20));
    }
    throw Error('Timed out: '+name+' / '+el('DictationStatus').textContent);
  }

  const recordings = [], sent = [];
  const tone = new AudioContext();
  const oscillator = tone.createOscillator(), level = tone.createGain();
  oscillator.connect(level);
  oscillator.start();
  await tone.resume();
  Object.defineProperty(navigator, 'mediaDevices', {value:{getUserMedia:async options=>{
    check(options.audio && !options.video,'Unexpected media request');
    const mixer = tone.createMediaStreamDestination();
    level.connect(mixer);
    recordings.push(mixer.stream.getAudioTracks()[0]);
    return mixer.stream;
  }}});
  // Observe the host's sole incoming audio gain without touching hardware.
  let playback, events, id;
  const gain = AudioContext.prototype.createGain;
  AudioContext.prototype.createGain = function() {
    const node = gain.call(this);
    playback ||= node;
    return node;
  };
  class Peer {
    constructor(options) { events=options; }
    async invite() { return 'INVITE'; }
    async accept() {
      events.onState('connected');
      events.onMessage({type:'hello',name:'Guest'});
    }
    send(message) { sent.push(message); }
    close() { events.audio.stop(); events.video.stop(); }
  }
  const receive = (type,fields={}) => events.onMessage({type,id,...fields});
  const partner = {
    name:'Nova', tasks:async()=>[],
    createAvatar:async()=>({start(){},dispose(){}}),
    createMic:options=>createMeetingMic({...options,
      headers:()=>({'x-op-token':'test-only','Content-Type':'application/json'})})
  };
  const dialog=document.querySelector('dialog');
  startDirectRoom(dialog,Peer,partner);
  el('Name').value='Host';
  await el('Connect').onclick();
  el('Input').value='REPLY';
  await el('Connect').onclick();
  el('Invite').click();
  id=sent.at(-1).id;
  el('Dictate').click();
  check(!recordings.length && el('Dictation').hidden,'Capture before consent');
  receive('allow');
  await wait(()=>!el('Dictation').hidden,'Consent');
  await el('Mute').onclick();
  check(el('Dictate').disabled && recordings.length===1,'Simultaneous microphones');
  el('Dictate').click();
  check(recordings.length===1,'Live call mic entered STT');
  el('Mute').click();
  check(!el('Dictate').disabled && recordings[0].readyState==='ended','Call mic not released');

  el('Question').value='Typed';
  el('Dictate').click();
  await wait(()=>el('Dictate').textContent==='Finish','Listening');
  check(el('Mute').disabled && !playback.gain.value,'Call not isolated');
  await el('Mute').onclick();
  check(recordings.length===2,'Unexpected unmute');
  receive('ask',{text:'Unexpected',turn:crypto.randomUUID()});
  check(sent.at(-1).type==='declined','Guest interrupted the host');
  el('AskForm').requestSubmit();
  check(!el('Asked').textContent,'Question submitted mid-recording');
  await new Promise(resolve=>setTimeout(resolve,600));
  level.gain.value=0;
  await wait(()=>el('Question').value==='Typed private question','Automatic stop');
  check(recordings[1].readyState==='ended' && playback.gain.value===1,'Call playback did not resume');
  check(!el('Asked').textContent && document.activeElement===el('Question'),'Skipped review');
  receive('ask',{text:'Unexpected during review',turn:crypto.randomUUID()});
  check(sent.at(-1).type==='declined' && !el('AskForm').hidden,'Guest interrupted review');
  el('Question').value='Edited private question';
  el('AskForm').requestSubmit();
  check(el('Asked').textContent==='Edited private question','Edits ignored');
  check(!JSON.stringify(sent).includes('private question'),'Private transcript sent to guest');
  el('Skip').click();

  el('Dictate').click();
  await wait(()=>el('Dictate').textContent==='Finish','Listening again');
  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true}));
  check(dialog.open && recordings.at(-1).readyState==='ended','Escape did not discard');
  el('Dictate').click();
  await wait(()=>el('Dictate').textContent==='Finish','Listening for revocation');
  receive('remove');
  check(el('Dictation').hidden && recordings.at(-1).readyState==='ended','Revocation leak');
  check(!el('Question').value && playback.gain.value===1,'Call not restored');
  el('Invite').click();
  id=sent.at(-1).id;
  receive('allow');
  await wait(()=>!el('Dictation').hidden,'Re-admission');
  check(dialog.scrollWidth<=dialog.clientWidth,'Dialog overflow');
  window.closeRoom = async () => {
    el('Dictate').click();
    await wait(()=>el('Dictate').textContent==='Finish','Listening before leave');
    el('End').click();
    check(recordings.every(t=>t.readyState==='ended'),'Live track after disconnect');
    oscillator.stop();
    await tone.close();
  };
}"""


def run():
    clips, errors = [], []

    def handle(route):
        request = route.request
        path = urlparse(request.url).path[1:]
        if request.url == ORIGIN:
            return route.fulfill(content_type='text/html', body='<link rel="stylesheet" href="/direct.css">' +
                                 (ROOT / 'web/direct-room.html').read_text(encoding='utf-8'))
        if request.url == ORIGIN + 'api/transcribe':
            clips.append((request.headers, request.post_data_buffer))
            return route.fulfill(json={'text': 'private question'})
        if request.url.startswith(ORIGIN) and path in ('direct.css', 'direct-room.js', 'meeting-mic.js', 'voice-turn.js'):
            return route.fulfill(path=ROOT / 'web' / path, content_type='text/css' if path.endswith('.css') else 'text/javascript')
        errors.append(request.url)
        route.abort()

    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=[
            '--mute-audio', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'])
        try:
            page = browser.new_page()
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.route('**/*', handle)
            page.goto(ORIGIN)
            page.evaluate(HOST)
            page.set_viewport_size({'width': 375, 'height': 790})
            assert page.locator('#directRoom').evaluate('(el)=>el.scrollWidth<=el.clientWidth')
            page.evaluate('closeRoom()')
            assert not errors, errors
            assert len(clips) == 1
            headers, clip = clips[0]
            assert headers['x-op-token'] == 'test-only' and headers['content-type'].startswith('multipart/form-data;')
            assert b'name="audio"' in clip and b'audio/webm' in clip and len(clip) > 1000
            print(f'PASS offline dictation, real MediaRecorder ({len(clip)} bytes including multipart), '
                  'silence stop, review, consent, mic isolation, revoke and leave.')
        finally:
            browser.close()


if __name__ == '__main__':
    run()
