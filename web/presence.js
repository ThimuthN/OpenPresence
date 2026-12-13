import {characters} from './characters.js';
import {loadAster} from './aster.js';
import {validFrame,mouthPath} from './presentation-channel.js';
const $=id=>document.getElementById(id);
const initial=characters.nova;
const labels={idle:'At rest',thinking:'Thinking',speaking:'Speaking',recording:'Listening',requesting:'Requesting microphone',transcribing:'Transcribing',preparing:'Preparing voice','meeting-speaking':'Meeting speech · audio not available here'};
let latest=null,last=0,selected=null,avatar=null,revision=0,channel=null;
async function choose(name){
  selected=name;$('stage').dataset.character=name;const run=++revision;avatar?.dispose();avatar=null;$('character').removeAttribute('hidden');$('character').innerHTML=characters.resolve(name);
  if(name==='ink'||name.startsWith('ink-')||name.startsWith('f1-')){
    $('character').innerHTML=characters.miso;
    try{
      const mod=await import('/assets/vendor/vrm.js');
      if(run!==revision)return;
      avatar=name.startsWith('ink')?mod.createInk($('avatarMount'),name):mod.createFriend($('avatarMount'),name);
      $('character').setAttribute('hidden','');
    }catch{if(run===revision)$('presenceState').textContent='3D unavailable. Showing Miso.'}
  }
  if(name==='aster')try{const response=await fetch('/assets/characters/aster.vrm');if(!response.ok)throw Error('Asset unavailable');const candidate=await loadAster(await response.blob(),$('avatarMount'));if(run!==revision){candidate.dispose();return}avatar=candidate;$('character').setAttribute('hidden','');}catch{if(run===revision)$('presenceState').textContent='3D asset unavailable; showing fallback.'}
}
function receive(event){if(validFrame(event.data)){latest=event.data;last=performance.now();if(selected!==latest.character)void choose(latest.character)}}
const key=location.hash.slice(1);
if(/^[0-9a-f]{32}$/.test(key)){channel=new BroadcastChannel('op-character-'+key);channel.onmessage=receive;}
else $('presenceState').textContent='Open Character view from the companion.';
function render(){
  const live=latest&&performance.now()-last<3000;
  if(live){const f=latest;$('presenceName').textContent=f.name;$('presenceState').textContent=labels[f.state];$('stage').dataset.state=f.state;document.documentElement.style.setProperty('--accent',f.accent);document.body.classList.toggle('reduce-motion',f.reduced);const mouth=$('mouth');mouth?.setAttribute('d',mouthPath(f.mouth,f.pose));mouth?.setAttribute('fill',f.mouth>.07?(f.character==='miso'?'#4d3833':f.character==='sage'?'#6a343b':'var(--accent)'):'none');avatar?.update(f.state,f.mouth,f.reduced,"neutral",f.pose);}
  else if(latest){$('stage').dataset.state='idle';$('presenceState').textContent='Companion disconnected';$('mouth')?.setAttribute('d','M166 184 Q180 193 194 184');$('mouth')?.setAttribute('fill','none');avatar?.update('idle',0,true);}
  requestAnimationFrame(render);
}
render();window.addEventListener('pagehide',()=>{channel?.close();avatar?.dispose()});
