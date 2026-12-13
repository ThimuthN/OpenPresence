import {CameraRenderer} from './camera-output.js';
import {characters} from './characters.js';
import {loadAster} from './aster.js';
import {validFrame,parseVisemes,visemeAt} from './presentation-channel.js';

const $=id=>document.getElementById(id);
const key=location.hash.slice(1);
history.replaceState(null,'',location.pathname);
const viewer=crypto.randomUUID();
const channel=/^[0-9a-f]{32}$/.test(key)?new BroadcastChannel('op-stage-'+key):null;
let last=Date.now(), frame, renderer, source, sound, level, timer, closed=false, revision=0;
const send=(type,id)=>channel?.postMessage({type,id,viewer});
const badge=text=>{$('badge').textContent=text;};

function stop(){
  revision++;
  if(source){
    source.onended=null;
    source.stop();
    source.disconnect();
  }
  source=level=null;
  delete document.body.dataset.speaking;
  $('caption').textContent='';
  badge('Ready');
}
function end(message='Presentation ended'){
  if(closed)return;
  closed=true;
  clearTimeout(timer);
  clearInterval(heartbeat);
  stop();
  send('closed');
  channel?.close();
  void sound?.close();
  renderer?.dispose();
  $('enable').hidden=true;
  $('identity').textContent='AI presenter';
  $('character').replaceChildren();
  badge(message);
}
async function paint(){
  try{
    const pose=level?level():{state:'idle',mouth:0};
    await renderer.render({...frame,...pose},false);
    if(!closed)timer=setTimeout(paint,frame.reduced&&!level?220:33);
  }catch{end('Character unavailable');}
}
async function play({id,text,wav,timing}){
  if(!frame||!sound||source||typeof text!=='string'||!text||text.length>700||
    !(wav instanceof ArrayBuffer)||!Number.isSafeInteger(id))return;
  const ticket=++revision;
  try{
    await sound.resume();
    const decoded=await sound.decodeAudioData(wav);
    if(closed||ticket!==revision)return;
    const poses=parseVisemes(timing,decoded.duration);
    const analyser=sound.createAnalyser();
    analyser.fftSize=1024;
    const samples=new Float32Array(analyser.fftSize);
    source=sound.createBufferSource();
    source.buffer=decoded;
    source.connect(analyser);
    analyser.connect(sound.destination);
    const start=sound.currentTime;
    level=()=>{
      analyser.getFloatTimeDomainData(samples);
      const rms=Math.sqrt(samples.reduce((a,b)=>a+b*b,0)/samples.length);
      return {state:'speaking',mouth:Math.min(1,rms*5.5),pose:visemeAt(poses,1000*(sound.currentTime-start))};
    };
    source.onended=()=>{
      if(ticket!==revision)return;
      source.disconnect();
      analyser.disconnect();
      source=level=null;
      $('caption').textContent='';
      delete document.body.dataset.speaking;
      badge('Ready');
      send('done',id);
    };
    source.start();
    $('caption').toggleAttribute('data-long',text.length>112);
    $('caption').textContent=text;
    $('words').scrollTop=0;
    document.body.dataset.speaking='';
    badge('Speaking');
    send('playing',id);
  }catch{
    if(!closed&&ticket===revision){stop();send('error',id);badge('Sound unavailable');}
  }
}
$('enable').onclick=async()=>{
  try{
    sound??=new AudioContext();
    await sound.resume();
    if(closed)return;
    $('enable').hidden=true;
    badge('Ready');
    send('ready');
  }catch{badge('Check your audio output and try again');}
};
const heartbeat=setInterval(()=>{
  if(Date.now()-last>9000){end('Controller disconnected');return;}
  send(frame?'alive':'hello');
},1000);
if(channel){
  channel.onmessage=({data})=>{
    if(closed||!data)return;
    if(data.type==='pulse'){last=Date.now();return;}
    if(data.type==='end'){end();return;}
    if(!frame&&data.type==='show'&&data.viewer===viewer&&validFrame(data.frame)){
      frame=data.frame;
      document.body.toggleAttribute('data-portrait',frame.character.startsWith('f1-5'));
      $('identity').textContent='AI presenter · '+frame.name;
      renderer=new CameraRenderer({characters,loadAster,width:1155,height:880});
      $('character').append(renderer.canvas);
      void paint();
      badge('Enable sound before sharing');
      $('enable').hidden=false;
    }
    if(data.type==='stop')stop();
    if(data.type==='say')void play(data);
  };
  addEventListener('pagehide',()=>end(),{once:true});
  addEventListener('keydown',event=>{if(event.key==='Escape')end();});
  send('hello');
}else end('Open a new presenter from Meetings');
