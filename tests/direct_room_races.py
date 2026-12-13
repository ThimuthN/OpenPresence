"""Chromium room-controller tests with delayed speech, renderer and peer fixtures.

No capture permissions or live peers. direct_peer_ui.py covers actual WebRTC.
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
HOST = """async () => {
  const el = id => document.getElementById('dr'+id);
  const tick = () => new Promise(resolve=>setTimeout(resolve,0));
  const sent = [];
  let events, id, rendererFailed, finishDraft, finishSpeech, signal, startSpeech;
  let failSend = false, drafts = 0, speeches = 0;
  let preparation, prepared;
  function check(value, label) { if (!value) throw Error(label); }
  class Peer {
    constructor(options) { events = options; }
    async invite() { return 'invite'; }
    async accept() {
      events.onState('connected');
      events.onMessage({type:'hello', name:'Guest'});
    }
    send(message) {
      if (failSend) throw Error('Simulated send failure');
      sent.push(message);
    }
    close() { events.audio.stop(); events.video.stop(); }
  }
  const partner = {
    name:'Nova', tasks:async()=>['PRIVATE_TASK'],
    createAvatar:async()=>({start(canvas, onFailure){ rendererFailed=onFailure; },dispose(){}}),
    draft(text,context,abort) {
      drafts++;
      signal = abort;
      return new Promise(resolve=>finishDraft=resolve);
    },
    async prepare({text,signal}) {
      preparation = signal;
      return text;
    },
    speak(options) {
      prepared = options.prepared;
      speeches++;
      startSpeech = options.started;
      signal = options.signal;
      return new Promise(resolve=>finishSpeech=resolve);
    }
  };
  function receive(type,fields={}) { events.onMessage({type,id,...fields}); }
  function ask(text) { receive('ask',{text,turn:crypto.randomUUID()}); }
  async function join() {
    el('Invite').click();
    id = sent.at(-1).id;
    const count = drafts;
    ask('untrusted before approval');
    check(!el('Asked').textContent && drafts===count,'Pre-consent question leaked');
    receive('allow');
    await tick();
  }
  function review(text) {
    el('Reply').value = text;
    el('Reply').oninput();
    el('Speak').click();
  }
  startDirectRoom(document.querySelector('dialog'),Peer,partner);
  el('Name').value='Host';
  await el('Connect').onclick();
  check(!el('CodeBox').closest('label'),'Invitation nested in display name label');
  el('Input').value='reply';
  await el('Connect').onclick();
  await join();
  el('Context').value='PRIVATE_CONTEXT';
  ask('first');
  ask('second');
  receive('answer',{text:'unauthorized',turn:crypto.randomUUID()});
  check(el('Asked').textContent==='first' && !drafts && !speeches,'Unexpected automatic action');
  el('Draft').click();
  const old = signal;
  el('Skip').click();
  check(old.aborted && !el('Ask').disabled,'Skip must cancel a pending draft');
  finishDraft('PRIVATE_TEXT');
  await tick();
  check(!el('Reply').value,'Stale draft became visible');
  el('Question').value='PRIVATE_QUESTION';
  el('AskForm').requestSubmit();
  check(!JSON.stringify(sent).includes('PRIVATE_'),'Private host data sent to guest');
  el('Skip').click();
  async function prepare() {
    ask('question');
    el('Draft').click();
    finishDraft('PRIVATE_DRAFT');
    await tick();
    check(preparation && !preparation.aborted && !JSON.stringify(sent).includes('PRIVATE_DRAFT'),
      'Private preparation missing or shared');
  }
  await prepare();
  check(!speeches,'Preparation triggered playback');
  el('Skip').click();
  check(preparation.aborted,'Skip retained prepared speech');
  await prepare();
  review('edited');
  check(preparation.aborted && !prepared,'Edited speech reused stale audio');
  el('Stop').click();
  finishSpeech();
  el('Skip').click();
  await prepare();
  el('Speak').click();
  check(await prepared==='PRIVATE_DRAFT','Approved speech did not reuse preparation');
  el('Stop').click();
  check(preparation.aborted && signal.aborted,'Stop failed to cancel preparation');
  finishSpeech();
  el('Skip').click();
  await prepare();
  receive('remove');
  check(preparation.aborted,'Revoke retained prepared speech');
  await join();
  ask('third');
  review('approved');
  startSpeech();
  ask('fourth');
  check(el('Asked').textContent==='third' && el('Ask').disabled,'Question replaced during speech');
  el('Stop').click();
  check(signal.aborted && !el('Ask').disabled,'Stop must immediately release the turn');
  finishSpeech();
  await tick();
  ask('next');
  review('review');
  receive('remove');
  check(signal.aborted && el('Agent').hidden && !el('Context').value && !el('Reply').value,
        'Revocation did not immediately clear data');
  let blocked = false;
  try { startSpeech(); } catch { blocked=true; }
  finishSpeech();
  await tick();
  check(blocked && !sent.some(m=>m.text==='review'),'Late speech started after revoke');
  await join();
  await prepare();
  rendererFailed();
  check(preparation.aborted && el('Agent').hidden && sent.at(-1).type==='remove','Renderer failure did not clear AI');
  await join();
  ask('final');
  el('Draft').click();
  failSend = true;
  el('Remove').click();
  check(signal.aborted && el('Room').hidden && events.audio.readyState==='ended' &&
        events.video.readyState==='ended','Failed send did not release media');
}"""


def run():
    html = (ROOT / 'web/direct-room.html').read_text(encoding='utf-8')
    script = (ROOT / 'web/direct-room.js').read_text(encoding='utf-8')
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                                         args=['--mute-audio', '--autoplay-policy=no-user-gesture-required'])
        try:
            page = browser.new_page()
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            origin = 'http://127.0.0.1:8765/'
            page.route(origin, lambda r: r.fulfill(content_type='text/html', body=html))
            page.goto(origin)
            page.add_script_tag(content=script.replace('export function startDirectRoom', 'function startDirectRoom'))
            page.evaluate(HOST)
            assert not errors, errors
            print('PASS private drafts, prepared audio reuse, edit, skip, stop, revoke, renderer and send failures.')
        finally:
            browser.close()


if __name__ == '__main__':
    run()
