"""Two real Chromium peers using synthetic audio and canvas video. No device access."""
import base64
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
MODULE = (ROOT / 'web/direct-peer.js').read_text(encoding='utf-8')


def guest_html():
    script = MODULE.replace('export class DirectPeer', 'class DirectPeer') + '\nwindow.DirectPeer=DirectPeer;'
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return ('<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
            f'content="default-src \'none\'; script-src \'sha256-{digest}\'; media-src blob:">'
            f'<script>{script}</script>')


SETUP = """async role=>{
  const ctx=new AudioContext();await ctx.resume();
  const mix=ctx.createMediaStreamDestination();
  for (const hz of role==='host'?[440,660]:[880]){
    const tone=ctx.createOscillator(),gain=ctx.createGain();
    tone.frequency.value=hz;gain.gain.value=.17;tone.connect(gain).connect(mix);tone.start();
  }
  const audio=mix.stream.getAudioTracks()[0], canvas=document.createElement('canvas');
  canvas.width=160;canvas.height=96;
  const pen=canvas.getContext('2d');
  window.color='red';
  const timer=setInterval(()=>{pen.fillStyle=color;pen.fillRect(0,0,160,96)},60);
  const video=role==='host'?canvas.captureStream(15).getVideoTracks()[0]:null;
  const screen=document.createElement('video');screen.muted=true;screen.autoplay=true;
  document.body.appendChild(screen);
  const playback=document.createElement('audio');playback.muted=true;playback.autoplay=true;
  document.body.appendChild(playback);
  window.local=video?[audio,video]:[audio];window.tracks=[];window.messages=[];window.states=[];
  window.peer=new DirectPeer({role,audio,video,
    onState:(state,reason)=>{states.push(state);if(state==='closed'){clearInterval(timer);ctx.close()}},
    onMessage:value=>messages.push(value),
    onTrack:(track,stream)=>{
      tracks.push(track);
      if(track.kind==='video')screen.srcObject=new MediaStream([track]);
      if(track.kind==='audio'){
        playback.srcObject=new MediaStream([track]);
        const analyser=ctx.createAnalyser();analyser.fftSize=4096;
        const source=ctx.createMediaStreamSource(playback.srcObject);
        source.connect(analyser);
        const mute=ctx.createGain();mute.gain.value=0;
        analyser.connect(mute).connect(ctx.destination);
        window.toneAt=hz=>{
          const data=new Float32Array(analyser.frequencyBinCount);
          analyser.getFloatFrequencyData(data);
          return data[Math.round(hz*analyser.fftSize/ctx.sampleRate)]>-48;
        };
      }
    }});
  window.pixel=()=>{
    if(screen.videoWidth!==160||screen.videoHeight!==96||screen.readyState<2)return [];
    const check=document.createElement('canvas').getContext('2d');
    check.drawImage(screen,0,0);
    return Array.from(check.getImageData(20,20,1,1).data);
  };
}"""


def wait_for(page, expression, timeout):
    # Playwright's wait_for_function uses eval inside the guest page. Preserve
    # the real guest CSP and poll externally through the browser test driver.
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if page.evaluate(expression):
            return
        page.wait_for_timeout(40)
    raise AssertionError(f'{expression} timed out, states {page.evaluate("states")}')


def exercise(browser, guest_url, closer):
    contexts = [browser.new_context() for _ in range(2)]
    host, guest = [context.new_page() for context in contexts]
    errors = []
    for page in (host, guest):
        page.on('pageerror', lambda e: errors.append(str(e)))
    host.route('http://127.0.0.1:8765/', lambda r: r.fulfill(
        content_type='text/html', body='<script type="module">import {DirectPeer} from "/peer.js";'
                                      'window.DirectPeer=DirectPeer;</script>'))
    host.route('http://127.0.0.1:8765/peer.js', lambda r: r.fulfill(
        content_type='text/javascript', body=MODULE))
    try:
        host.goto('http://127.0.0.1:8765/')
        guest.goto(guest_url)
        for page, role in ((host, 'host'), (guest, 'guest')):
            page.evaluate(SETUP, role)
        invite = host.evaluate('peer.invite()')
        reply = guest.evaluate('code=>peer.answer(code)', invite)
        host.evaluate('code=>peer.accept(code)', reply)
        for page in (host, guest):
            wait_for(page, "peer.state==='connected'", 12)
        host.evaluate("peer.send({text:'Hello guest'})")
        guest.evaluate("peer.send({text:'Hello host'})")
        wait_for(host, "messages[0]?.text==='Hello host' && toneAt(880)", 7)
        wait_for(guest, "messages[0]?.text==='Hello guest' && toneAt(440) && toneAt(660)"
                 " && pixel()[0]>200", 7)
        host.evaluate("color='blue'")
        wait_for(guest, 'pixel()[2]>200 && pixel()[0]<40', 3)
        assert host.evaluate("tracks.map(t=>t.kind)") == ['audio']
        assert guest.evaluate("tracks.map(t=>t.kind).sort()") == ['audio', 'video']
        assert host.evaluate("peer.accept('').then(()=>false,()=>true)")
        (host if closer == 'host' else guest).evaluate("peer.close();peer.close()")
        for page in (host, guest):
            wait_for(page, "peer.state==='closed'", 3.5)
            assert page.evaluate("local.concat(tracks).every(t=>t.readyState==='ended')")
            assert page.evaluate("states.filter(s=>s==='closed').length") == 1
        assert not errors, errors
        print(f'PASS {closer} hangup, two-way messages, 440+660/880 Hz streams, live red/blue video and track cleanup.')
    finally:
        for context in contexts:
            context.close()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as driver:
        path = Path(tmp) / 'guest.html'
        path.write_bytes(guest_html().encode())
        browser = driver.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                                         args=['--mute-audio', '--autoplay-policy=no-user-gesture-required'])
        for closer in ['host', 'guest']:
            exercise(browser, path.as_uri(), closer)
        browser.close()
