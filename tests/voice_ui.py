"""Real Chromium AudioContext/MediaRecorder, synthetic input + controlled API fixtures.
No physical microphone, STT model, LLM or live meeting is required or claimed.
"""
import base64
import os
from pathlib import Path
from companion_fixture import companion_script
from playwright.sync_api import sync_playwright
from openpresence.voice import synthesize, voice_available
ROOT=Path(__file__).resolve().parent.parent
html=(ROOT/'web/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="/assets/style.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
js=companion_script()
if not voice_available():raise SystemExit('System speech required for the voice browser test.')
wav=base64.b64encode(synthesize('Hello.')).decode()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html);page.add_style_tag(content=(ROOT/'web/style.css').read_text(encoding='utf-8'))
    page.evaluate('''wav=>{
      window.voiceStats={mic:0,tracks:[],stt:0,chat:0,tts:[],streamDone:false,micDuringSpeech:false};
      const stats=window.voiceStats;
      stats.delays=[];stats.bufferedTracks=[];stats.recordings=[];
      const createDelay=AudioContext.prototype.createDelay,start=MediaRecorder.prototype.start;
      AudioContext.prototype.createDelay=function(limit){
        const delay=createDelay.call(this,limit),connect=delay.connect.bind(delay);
        stats.delays.push(limit);
        delay.connect=target=>{
          stats.bufferedTracks.push(target.stream.getAudioTracks()[0]);
          return connect(target);
        };
        return delay;
      };
      MediaRecorder.prototype.start=function(...args){
        stats.recordings.push(this.stream.getAudioTracks()[0]);
        return start.apply(this,args);
      };
      Object.defineProperty(navigator,'mediaDevices',{configurable:true,value:{enumerateDevices:async()=>[{kind:'audioinput',deviceId:'synthetic-mic',label:'Synthetic microphone'},{kind:'audiooutput',deviceId:'speaker',label:'Speaker'}],getUserMedia:async(constraints)=>{stats.requestedDevice=constraints.audio.deviceId?.exact;
        const ctx=new AudioContext();await ctx.resume();const osc=ctx.createOscillator(),gain=ctx.createGain(),dest=ctx.createMediaStreamDestination();
        osc.connect(gain);gain.connect(dest);gain.gain.value=.12;osc.start();stats.mic++;stats.tracks.push(dest.stream.getAudioTracks()[0]);
        if(stats.mic===1)gain.gain.setValueAtTime(0,ctx.currentTime+.5);else if(stats.autoInterrupt&&stats.mic===2){gain.gain.value=0;gain.gain.setValueAtTime(.14,ctx.currentTime+.1);gain.gain.setValueAtTime(0,ctx.currentTime+1.2);}else gain.gain.value=0;
        const track=dest.stream.getAudioTracks()[0],stop=track.stop.bind(track);track.stop=()=>{stop();osc.stop();ctx.close()};return dest.stream;
      }}});
      window.fetch=async(url,opt={})=>{
        let obj={};
        if(url==='/api/session')obj={token:'test',speech:true,transcription_installed:true,remote_enabled:false};
        else if(url==='/api/agents')obj=[{id:'default',name:'Nova',avatar:'nova',personality:'Concise',accent:'#a9f5c2'}];
        else if(url.endsWith('/documents'))obj=[];
        else if(url==='/api/transcribe'){stats.stt++;if(!opt.body.get('audio').size)throw Error('Empty recording');obj={text:stats.transcript||'Synthetic question'};}
        else if(url==='/api/chat'){stats.lastChat=JSON.parse(opt.body);stats.chat++;stats.streamDone=false;return new Response(new ReadableStream({start(c){const enc=new TextEncoder();c.enqueue(enc.encode('{"delta":"First sentence. Next"}\\n'));setTimeout(()=>{stats.streamDone=true;c.enqueue(enc.encode('{"delta":" sentence."}\\n{"done":true}\\n'));c.close()},1800)}}));}
        else if(url==='/api/speech'){stats.tts.push({text:JSON.parse(opt.body).text,beforeDone:!stats.streamDone});if(stats.tracks.some(t=>t.readyState==='live'))stats.micDuringSpeech=true;return new Response(Uint8Array.from(atob(wav),c=>c.charCodeAt(0)));}
        else obj={state:'idle',client_installed:false};
        return new Response(JSON.stringify(obj),{headers:{'Content-Type':'application/json'}});
      };
    }''',wav)
    page.add_script_tag(content=js)
    page.wait_for_function("!document.querySelector('#voiceMode').disabled")
    page.locator('[data-page=engine]').click();page.locator('#refreshMics').click();page.locator('#micDevice').select_option('synthetic-mic');assert page.locator('#micDevice option').count()==2;page.locator('[data-page=companion]').click()
    page.locator('#voiceMode').click()
    page.wait_for_function('window.voiceStats.mic===2',timeout=15000)
    stats=page.evaluate('({mic:voiceStats.mic,stt:voiceStats.stt,chat:voiceStats.chat,tts:voiceStats.tts,micDuringSpeech:voiceStats.micDuringSpeech})')
    assert stats['stt']==1 and stats['chat']==1,stats
    assert page.evaluate('voiceStats.requestedDevice')=='synthetic-mic'
    assert [x['text'] for x in stats['tts']]==['First sentence.','Next sentence.'],stats
    assert stats['tts'][0]['beforeDone'] and not stats['micDuringSpeech'],stats
    page.locator('#voiceMode').click();page.wait_for_function("document.querySelector('#stage').dataset.state==='idle'")
    assert page.evaluate("voiceStats.tracks.every(t=>t.readyState==='ended')")
    assert page.locator('#voiceMode').get_attribute('aria-pressed')=='false'
    # Second session: interrupt an active model reply, then start a new capture.
    page.evaluate('voiceStats.mic=0;voiceStats.stt=0;voiceStats.chat=0;voiceStats.tts=[]')
    page.locator('#voiceMode').click()
    page.wait_for_function("document.querySelector('#stage').dataset.state==='speaking'")
    page.locator('#interruptVoice').click(timeout=3000)
    page.wait_for_function("voiceStats.mic===2 && document.querySelector('#stage').dataset.state==='recording'")
    page.wait_for_timeout(2200) # old stream completes, must not stop the new turn
    assert page.evaluate("voiceStats.tracks.filter(t=>t.readyState==='live').length===1")
    assert page.evaluate('voiceStats.tts.length===1')
    assert page.locator('#voiceMode').get_attribute('aria-pressed')=='true'
    assert '[Interrupted]' in page.locator('#messages').inner_text()
    page.locator('#voiceMode').click()
    assert page.evaluate("voiceStats.tracks.every(t=>t.readyState==='ended')")
    # Explicit headphone mode: a second input stream detects sustained sound
    # during inference, interrupts, and is reused for the fresh recording.
    assert page.evaluate('voiceStats.delays.length===0')
    page.evaluate('voiceStats.mic=0;voiceStats.stt=0;voiceStats.chat=0;voiceStats.tts=[];voiceStats.autoInterrupt=true')
    page.locator('[data-page=engine]').click();page.locator('#headphoneInterrupt').check();page.locator('[data-page=companion]').click()
    page.locator('#voiceMode').click()
    page.wait_for_function("voiceStats.mic===2 && document.querySelector('#stage').dataset.state==='recording' && voiceStats.chat===1",timeout=15000)
    assert page.evaluate("voiceStats.tracks.filter(t=>t.readyState==='live').length===1")
    assert page.locator('#messages').inner_text().count('[Interrupted]')>=2
    assert page.evaluate('voiceStats.delays.length===1 && voiceStats.delays[0]===.6')
    assert page.evaluate('voiceStats.recordings.at(-1)===voiceStats.bufferedTracks[0]')
    page.evaluate("voiceStats.transcript='And on Friday?'")
    page.wait_for_function("voiceStats.chat===2",timeout=10000)
    sent=page.evaluate('voiceStats.lastChat')
    assert sent['messages'][-3:]==[
        {'role':'user','content':'Synthetic question'},
        {'role':'assistant','content':'[Interrupted]'},
        {'role':'user','content':'And on Friday?'}
    ],sent['messages']
    assert 'spoken' in sent['personality']
    page.evaluate("voiceStats.transcript=''")
    page.keyboard.press('Escape')
    assert page.evaluate("voiceStats.tracks.every(t=>t.readyState==='ended')")
    assert page.evaluate("voiceStats.bufferedTracks.every(t=>t.readyState==='ended')")
    assert page.locator('#voiceMode').get_attribute('aria-pressed')=='false'
    # A cancelled monitor must also discard its delay before any trigger.
    page.evaluate('voiceStats.autoInterrupt=false;voiceStats.mic=0;voiceStats.delays=[];voiceStats.bufferedTracks=[]')
    page.locator('#voiceMode').click()
    page.wait_for_function('voiceStats.delays.length===1',timeout=10000)
    assert page.evaluate('!voiceStats.recordings.includes(voiceStats.bufferedTracks[0])')
    page.keyboard.press('Escape')
    assert page.evaluate("voiceStats.tracks.concat(voiceStats.bufferedTracks).every(t=>t.readyState==='ended')")
    # A normal reply hands the open headphones input to the next turn.
    # Quiet playback must not count as an interruption or send a blank turn.
    page.evaluate("Object.assign(voiceStats,{mic:0,stt:0,chat:0,delays:[],bufferedTracks:[]})")
    page.locator('#voiceMode').click()
    page.wait_for_function("voiceStats.streamDone && voiceStats.chat===1 && document.querySelector('#stage').dataset.state==='recording'",timeout=15000)
    assert page.evaluate("voiceStats.mic===2 && voiceStats.recordings.at(-1)===voiceStats.tracks.at(-1)")
    page.wait_for_timeout(1050)
    assert page.evaluate("voiceStats.stt===1 && voiceStats.chat===1")
    page.keyboard.press('Escape')
    assert page.evaluate("voiceStats.tracks.concat(voiceStats.bufferedTracks).every(t=>t.readyState==='ended')")
    # Hands-free stop is local and must not restart capture or submit to the model.
    page.evaluate("Object.assign(voiceStats,{mic:0,chat:0,stt:0,transcript:'Can you pause for a moment?'})")
    page.locator('#voiceMode').click()
    page.wait_for_function("voiceStats.stt===1 && document.querySelector('#voiceMode').getAttribute('aria-pressed')==='false'")
    assert page.evaluate("voiceStats.chat===0 && voiceStats.mic===1 && voiceStats.tracks.every(t=>t.readyState==='ended')")
    assert 'microphone is off' in page.locator('#interruptMonitorStatus').inner_text()
    before_manual=page.evaluate('voiceStats.mic')
    # Manual recordings must also stop when navigating away.
    page.locator('#mic').click()
    page.wait_for_function("document.querySelector('#stage').dataset.state==='recording'")
    page.locator('[data-page=engine]').click()
    assert page.evaluate("voiceStats.tracks.every(t=>t.readyState==='ended')")
    page.locator('#endpoint').fill('https://example.org/v1');page.locator('[data-page=companion]').click();page.locator('#voiceMode').click()
    assert page.evaluate('voiceStats.mic')==before_manual+1 and page.locator('#error').is_visible()
    assert not errors,errors
    browser.close()
print('PASS: real browser recording, synthetic voice endpoint detection, STT fixture, early ordered speech, microphone release, manual and experimental automatic interruption, Escape and navigation cleanup, remote-mode refusal.')
