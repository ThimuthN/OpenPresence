import {DirectPeer} from './direct-peer.js';
import {startDirectRoom} from './direct-room.js';
import {createMeetingMic} from './meeting-mic.js';
import {startLocalClip, bufferReply, fetchMeetingSpeech, studioPhrases} from './meeting-speech.js';
import {CameraRenderer} from './camera-output.js';
import {characters} from './characters.js';
import {loadAster} from './aster.js';
import {presentationFrame,parseVisemes,visemeAt} from './presentation-channel.js';

async function asset(file) {
  const response = await fetch('/assets/' + file);
  if (!response.ok) throw Error('Reinstall the meeting files and reopen the app.');
  return response.text();
}

// The guest can open this file offline. Never interpolate a profile, code, URL,
// model settings or a desktop authorization token into this page.
export async function exportGuest() {
  const [body,css,rtc,ui] = await Promise.all(['direct-room.html','direct.css','direct-peer.js','direct-room.js'].map(asset));
  const source = [rtc.replace('export class DirectPeer','class DirectPeer'),
    ui.replace('export function startDirectRoom','function startDirectRoom'),
    "startDirectRoom(document.querySelector('dialog'),DirectPeer);"].join('\n').replace(/\r\n?/g,'\n');
  const digest = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(source));
  const hash = btoa(String.fromCharCode(...new Uint8Array(digest)));
  const csp = "default-src 'none'; base-uri 'none'; form-action 'none'; media-src blob:; style-src 'unsafe-inline'; script-src 'sha256-"+hash+"'";
  const file = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
    '<meta http-equiv="Content-Security-Policy" content="'+csp+'"><title>OpenPresence · Guest</title>'+
    '<style>body{background:#edece6}'+css+'</style><body>'+body+'<script>'+source+'</script></body></html>';
  const url = URL.createObjectURL(new Blob([file],{type:'text/html;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'OpenPresence-Guest.html';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),15000);
}

export async function openRoom(options,checkReady,mic) {
  const template = document.createElement('template');
  template.innerHTML = await asset('direct-room.html');
  checkReady();
  const dialog = template.content.querySelector('dialog');
  document.body.append(dialog);
  dialog.addEventListener('close',()=>dialog.remove(),{once:true});
  try {
    // Both installed callers can transcribe locally. The exported guest
    // page receives neither the microphone factory nor the owner's headers.
    const createMic = mic ? config => createMeetingMic({...config,...mic}) : null;
    if (options) {
      const {name,frame,tasks,draft,headers,voice} = options;
      startDirectRoom(dialog, DirectPeer, {name,tasks,draft,memories:options.memories,
        createMic,
        createAvatar:()=>callAvatar(frame),
        prepare:args=>prepare({...args,voice,headers}),
        speak:args=>speak({...args,voice,headers})});
    } else startDirectRoom(dialog, DirectPeer, null, createMic);
  } catch (e) {
    dialog.remove();
    throw e;
  }
}

async function callAvatar(frame) {
  const renderer = new CameraRenderer({characters,loadAster,width:960,height:540});
  let timer, disposed = false, meter = null, failure = () => {};
  async function paint(canvas) {
    const {mouth,pose} = meter ? meter() : {mouth:0,pose:null};
    await renderer.render(presentationFrame({...frame,state:meter?'speaking':'idle',mouth,pose}),false);
    if (disposed) return;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(renderer.canvas,0,0,canvas.width,canvas.height);
    timer = setTimeout(()=>void paint(canvas).catch(failure),frame.reduced && !meter ? 220 : 40);
  }
  function dispose() {
    disposed = true;
    clearTimeout(timer);
    renderer.dispose();
  }
  try {
    await renderer.render(presentationFrame({...frame,state:'idle',mouth:0}),false);
    return {
      start(canvas,onFailure) {
        canvas.dataset.character = frame.character;
        failure = () => { if (!disposed) { dispose(); onFailure?.(); } };
        void paint(canvas).catch(failure);
      },
      dispose,setMeter:value=>{meter=value;}
    };
  } catch (e) { dispose(); throw e; }
}

// Local synthesis and decoding only. Audio nodes and captions belong to the
// separate, explicitly approved playback path.
async function prepare(options) {
  const {voice,text,signal} = options;
  const phrases = ['studio','kitten'].includes(voice.voice_provider) ? studioPhrases(text) : [text];
  const startedAt = performance.now();
  async function prepareAt(index) {
    signal.throwIfAborted();
    const clip = await prepareClip({...options,text:phrases[index]});
    signal.throwIfAborted();
    if (index === 0) {
      clip.phrases = phrases;
      clip.readyAt = performance.now();
      clip.elapsed = clip.readyAt - startedAt;
    }
    // One synthesis at a time. Only the approved playback path creates nodes.
    if (index + 1 < phrases.length) clip.next = prepareAt(index + 1).catch(() => null);
    return clip;
  }
  return prepareAt(0);
}

async function prepareClip({ctx,text,signal,headers,voice}) {
  const response = await fetchMeetingSpeech({voice,text,headers,signal});
  if (response.status === 409) throw Error('Voice is still busy. Wait a moment and approve again.');
  if (!response.ok) throw Error('Speech is unavailable. Check your local voice in Settings.');
  const audio = await ctx.decodeAudioData(await response.arrayBuffer());
  signal.throwIfAborted();
  return {audio,kitten:voice.voice_provider === 'kitten',timeline:parseVisemes(response.headers.get('x-op-visemes'),audio.duration)};
}

async function speak({ctx,mix,avatar,text,signal,started,headers,voice,prepared}) {
  await ctx.resume();
  const cached = prepared ? await prepared : null;
  signal.throwIfAborted();
  const first = cached || await prepare({ctx,text,signal,headers,voice});
  await bufferReply(first, signal);
  await playClip(first, {ctx,mix,avatar,signal,started});
  let current = first;
  while (current.next && !signal.aborted) {
    const next = await current.next;
    signal.throwIfAborted();
    if (!next) throw Error('Speech stopped early. The full approved text is in the call.');
    current = next;
    await playClip(next, {ctx,mix,avatar,signal});
  }
}

async function playClip({audio,timeline,kitten}, {ctx,mix,avatar,signal,started}) {
  signal.throwIfAborted();
  const source = ctx.createBufferSource(), analyser = ctx.createAnalyser();
  source.buffer = audio;
  analyser.fftSize = 1024;
  const data = new Float32Array(analyser.fftSize);
  source.connect(analyser);
  analyser.connect(mix);
  analyser.connect(ctx.destination);
  const start = ctx.currentTime;
  avatar.setMeter(()=>{
    analyser.getFloatTimeDomainData(data);
    const rms = Math.sqrt(data.reduce((sum,v)=>sum+v*v,0)/data.length);
    return {mouth:Math.min(1,rms*5.5),pose:visemeAt(timeline,1000*(ctx.currentTime-start))};
  });
  const stop = () => source.stop();
  try {
    const done = new Promise(resolve=>{source.onended = resolve;});
    started?.();
    startLocalClip(source,kitten && !timeline.length);
    signal.addEventListener('abort',stop,{once:true});
    await done;
  } finally {
    signal.removeEventListener('abort',stop);
    source.disconnect();
    analyser.disconnect();
    avatar.setMeter(null);
  }
}
