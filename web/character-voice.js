import {wardrobe} from './presentation-channel.js';

// Looks have descriptive labels. The assistant keeps its own chosen name.
const labels={ink:'Cat',cyber:'Humanoid',aster:'Robot',nova:'Classic',orbit:'Orb',miso:'Paper fox',sage:'Sketch'};
export function lookName(key){return labels[key]||title(key)}
const starters=['af_heart','am_michael','bf_emma','bm_george'];
const engines={studio:'Studio',kitten:'Kitten Nano',kokoro:'Kokoro',system:'System',qwen:'Voice Design'};
const moods={
  playful:'Playful and warm. Use gentle humor, then give me a clear answer. Keep it short.',
  warm:'Warm and thoughtful. Acknowledge how I feel, then help me take one small step.',
  direct:'Direct and practical. Lead with the answer. Give me the most useful detail first.',
  curious:'Curious and friendly. Explore another angle and ask one useful question when it helps.'
};

export function characterKey(code){
  if(code?.startsWith('p1-'))return 'portrait';
  const look=wardrobe(code);
  if(!look)return code;
  if(look.base==='ink')return 'ink';
  if(look.base[3]==='5')return ['human','anime','cyber','presenter'][Number(look.style)];
  return ['fox','bear','rabbit','dragon','unicorn'][Number(look.base[3])];
}

const title=value=>value.charAt(0).toUpperCase()+value.slice(1);
export function voiceName(id){return id?title(id.slice(3)):'Voice'}
export function voiceLabel(id){
  return voiceName(id)+(/^(kt|qd)_/.test(id)?'':id.startsWith('a')?' · US':' · UK');
}

export function availableEngines(session){
  const result={};
  if(session?.studio_voice)result.studio=session.studio_voices||starters;
  if(session?.kitten_voices?.length)result.kitten=session.kitten_voices;
  if(session?.neural_speech_installed)result.kokoro=starters;
  if(session?.speech)result.system=['af_heart'];
  if(session?.qwen_voices?.length)result.qwen=session.qwen_voices;
  return result;
}

export function spokenSettings(settings){
  const {voice_provider,voice,rate,mix_voice,mix_percent,voice_design}=settings;
  if(voice_provider==='qwen')return {voice_provider,voice,rate:165,...(voice_design?{voice_design}:{})};
  const base={voice_provider,voice,rate};
  return voice_provider==='studio'&&mix_voice?{...base,mix_voice,mix_percent}:base;
}

// Qwen emits 24 kHz signed, little-endian mono PCM. Schedule contiguous
// buffers on the audio clock rather than waiting for each ended callback.
export async function playDesignStream(response,ctx,output,signal,started,buffered){
  const invalid=()=>Error('The local voice stream was incomplete. Please try again.');
  signal.throwIfAborted();
  if(!response.body)throw invalid();
  const reader=response.body.getReader(),decoder=new TextDecoder();
  const active=new Set();
  let pending='',complete=false,frames=0,packets=0,next=0,drained;
  function release(){
    reader.cancel().catch(()=>{});
    for(const node of active){
      node.onended=null;
      node.stop();
      node.disconnect();
    }
    active.clear();
    drained?.();
  }
  function receive(line){
    if(!line.trim())return;
    if(complete||++packets>12000)throw invalid();
    let packet;
    try{packet=JSON.parse(line)}catch{throw invalid()}
    if(typeof packet?.error==='string')throw Error(packet.error.slice(0,500));
    if(packet?.done===true){complete=true;return}
    if(typeof packet?.pcm!=='string')throw invalid();
    let pcm;
    try{pcm=atob(packet.pcm)}catch{throw invalid()}
    const length=pcm.length/2;
    if(!length||!Number.isInteger(length)||frames+length>24000*180)throw invalid();
    const buffer=ctx.createBuffer(1,length,24000);
    const data=buffer.getChannelData(0);
    for(let i=0;i<length;i++){
      const value=pcm.charCodeAt(2*i)|(pcm.charCodeAt(2*i+1)<<8);
      data[i]=(value>=32768?value-65536:value)/32768;
    }
    const node=ctx.createBufferSource();
    node.buffer=buffer;
    node.connect(output);
    active.add(node);
    node.onended=()=>{
      node.disconnect();
      active.delete(node);
      if(!active.size)drained?.();
    };
    // A small lead on the first packet absorbs ordinary transport jitter.
    const at=Math.max(next,ctx.currentTime+(frames?0:.09));
    node.start(at);
    next=at+buffer.duration;
    if(!frames)started();
    frames+=length;
  }
  signal.addEventListener('abort',release,{once:true});
  try{
    while(true){
      const {value,done}=await reader.read();
      signal.throwIfAborted();
      pending+=decoder.decode(value,{stream:!done});
      if(pending.length>12000000)throw invalid();
      const lines=pending.split('\n');
      pending=done?'':lines.pop();
      for(const line of lines)receive(line);
      if(done)break;
    }
    if(!complete||!frames)throw invalid();
    buffered?.();
    if(active.size)await new Promise(resolve=>{drained=resolve});
  }finally{
    signal.removeEventListener('abort',release);
    release();
  }
}

export function helloSample(key,name,greeting,personality){
  const opening=greeting?.trim();
  const prefix=opening?opening+' ':'';
  if(personality===moods.direct)return prefix+"Let's get you ready for that call.";
  if(personality===moods.curious)return prefix+"What if we tried it the other way around?";
  if(personality===moods.warm)return prefix+"Take your time. I'm listening.";
  if(opening)return opening+' '+(key==='ink'?'What are we working on today?':"What's on your mind?");
  return "Hey, I'm "+name+". What's on your mind?";
}

// A modal audition never changes the saved agent or enters chat history.
// Borrow the live stage so the sample uses the same renderer and speech clock.
export function setupCharacterVoice({headers,current,preview,stop,commit,restoreStage}){
  const $=id=>document.getElementById(id);
  const dialog=$('voiceChooser'),engine=$('characterEngine'),voices=$('voiceChoices');
  const second=$('secondVoice'),weight=$('secondWeight'),pace=$('characterRate');
  const persona=$('characterPersona'),hello=$('characterHello');
  const direction=$('voiceDesign'),resetDirection=$('voiceUsePreset');
  const status=$('voiceChoiceStatus'),listen=$('audition'),form=$('voiceForm');
  const suggestions=[...form.querySelectorAll('[data-tone]')];
  let profile,available,saving=false,playing=false,revision=0;
  const directions=new Map();
  let designId;

  function fill(select,items,format,value){
    select.replaceChildren(...items.map(id=>new Option(format(id),id)));
    if(items.includes(value))select.value=value;
  }
  function cancelPlayback(){
    if(!playing)return;
    revision++;
    stop();
    playing=false;
    $('voicePreviewState').textContent='';
    listen.textContent='Hear a sample';
  }
  const designing=()=>engine.value==='qwen'&&!!voices.value;
  // Query the worker without starting it or sending the unsaved voice direction.
  let modelCheck;
  const note=$('voiceDesignNote'),idleNote=note.textContent;
  function watchModel(){
    if(!dialog.open||!designing()){
      modelCheck?.abort();
      modelCheck=null;
      note.textContent=idleNote;
      return;
    }
    if(modelCheck)return;
    modelCheck=new AbortController();
    const {signal}=modelCheck;
    async function refresh(){
      let loaded=false;
      try{
        const r=await fetch('/api/speech/design-status',{headers:headers(),signal,redirect:'error'});
        loaded=r.ok&&(await r.json()).ready===true;
      }catch{}
      if(signal.aborted)return;
      const message=loaded?'Voice model loaded on this device. The sound can vary between samples.':idleNote;
      if(note.textContent!==message)note.textContent=message;
      setTimeout(()=>{if(!signal.aborted)refresh()},loaded?10000:2000);
    }
    refresh();
  }
  const preset=()=>profile.session.qwen_presets?.[voices.value]||'';
  function selectDesign(){
    if(!designing())return;
    designId=voices.value;
    direction.value=directions.get(designId)??preset();
  }
  function selectBlend(id){
    const options=(available.studio||[]).filter(v=>v!==voices.value&&v[0]===voices.value[0]);
    fill(second,['',...options],v=>v?voiceName(v):'Single voice',id);
    $('voiceBlend').hidden=engine.value!=='studio'||!voices.value||!options.length;
  }
  function selectEngine(id,mix){
    fill(voices,available[engine.value]||[],v=>engine.value==='system'?'Device default':voiceLabel(v),id);
    voices.disabled=voices.options.length<2;
    selectBlend(mix);
    selectDesign();
  }
  function settings(){
    if(designing()){
      const text=direction.value.trim();
      return spokenSettings({voice_provider:'qwen',voice:voices.value,voice_design:text===preset()?'':text});
    }
    const mix=engine.value==='studio'&&second.value;
    return {voice_provider:engine.value,voice:voices.value,rate:Number(pace.value),
      ...(mix?{mix_voice:mix,mix_percent:Number(weight.value)}:{})};
  }
  function update(){
    cancelPlayback();
    const design=designing();
    $('voiceDesignGroup').hidden=!design;
    watchModel();
    $('voicePace').hidden=design||!voices.value;
    $('voiceChoiceLabel').textContent=design?'Preset':'Voice';
    if(design){
      resetDirection.disabled=direction.value===preset();
      $('voiceDesignCount').textContent=direction.value.length+'/300';
    }
    $('voiceRatio').hidden=!second.value;
    $('voiceRatio').querySelector('output').textContent=weight.value+'%';
    form.querySelector('output[for=characterRate]').textContent=(pace.value/165).toFixed(2)+'×';
    for(const button of suggestions)button.setAttribute('aria-pressed',String(persona.value===moods[button.dataset.tone]));
    $('voiceSample').textContent='“'+helloSample(profile.key,profile.name,hello.value,persona.value)+'”';
    listen.disabled=saving||!voices.value;
    engine.disabled=!engine.options.length;
    status.textContent=voices.value?'':profile.custom?.voice?
      'Your saved voice is unavailable here. Choose another to replace it, or keep it for later.':
      'Voice playback is unavailable. You can still edit the personality.';
  }
  function open(){
    if(dialog.open||saving)return;
    profile=current();
    if(!profile)return;
    const {key,name,voice,custom,session}=profile;
    const label=lookName(key);
    available=availableEngines(session);
    const selected=custom?.voice||voice;
    designId=selected.voice_provider==='qwen'?selected.voice:undefined;
    if(designId&&selected.voice_design)directions.set(designId,selected.voice_design);
    $('voiceFor').textContent=name+' · '+label+' look · All outfits';
    $('voiceSave').textContent='Save for this look';
    $('voiceReset').hidden=!custom;
    fill(engine,Object.keys(available),v=>engines[v],selected.voice_provider);
    // A personality-only save must never silently enable a generative voice.
    if(engine.value==='qwen'&&selected.voice_provider!=='qwen'){
      engine.add(new Option('Choose an engine',''),0);
      engine.value='';
    }
    selectEngine(selected.voice,selected.mix_voice);
    weight.value=selected.mix_voice?selected.mix_percent:35;
    pace.value=selected.rate;
    persona.value=custom?.personality||'';
    // A suggestion becomes a real greeting only on Save.
    hello.value=custom?.greeting??(key==='ink'?'Meow!':'');
    if(custom?.voice&&(engine.value!==selected.voice_provider||
      (engine.value!=='system'&&voices.value!==selected.voice)||
      (selected.mix_voice&&second.value!==selected.mix_voice))){
      voices.add(new Option('Keep saved voice',''),0);
      voices.value='';
      voices.disabled=voices.options.length===1;
      selectBlend();
    }
    update();
    $('voiceStage').append($('stage'));
    dialog.showModal();
    watchModel();
    dialog.scrollTop=0;
  }

  for(const button of suggestions)button.onclick=()=>{
    persona.value=moods[button.dataset.tone];
    update();
  };
  engine.onchange=()=>{selectEngine(engine.value==='qwen'?designId:undefined);update()};
  voices.onchange=()=>{selectBlend();selectDesign();update()};
  second.onchange=update;
  direction.oninput=()=>{
    // A pasted paragraph remains readable and fits the single-line API field.
    const text=direction.value.replace(/[\u0000-\u001f\u007f\u2028\u2029]/g,' ');
    if(text!==direction.value){
      const cursor=direction.selectionStart;
      direction.value=text;
      direction.setSelectionRange(cursor,cursor);
    }
    directions.set(designId,text);
    update();
  };
  resetDirection.onclick=()=>{
    directions.delete(designId);
    selectDesign();
    update();
    direction.focus();
  };
  for(const el of [weight,pace,persona,hello])el.oninput=update;
  listen.onclick=async()=>{
    if(playing){cancelPlayback();return}
    if(!voices.value)return;
    const ticket=++revision;
    status.textContent='';
    playing=true;
    if(designing())$('voicePreviewState').textContent='Generating a sample on this device…';
    listen.textContent='Stop preview';
    try{
      await preview(helloSample(profile.key,profile.name,hello.value,persona.value),settings());
    }finally{
      if(ticket===revision){
        playing=false;
        listen.textContent='Hear a sample';
        $('voicePreviewState').textContent='';
      }
    }
  };
  async function save(reset){
    if(!profile||saving)return;
    cancelPlayback();
    const data=reset?null:{
      personality:persona.value.trim(),greeting:hello.value.trim(),
      voice:voices.value?settings():profile.custom?.voice||null
    };
    saving=true;
    const controls=[...form.elements].filter(el=>!el.disabled);
    for(const el of controls)el.disabled=true;
    try{
      await commit(profile,data);
      dialog.close();
    }catch(e){status.textContent=e.message}
    finally{
      saving=false;
      for(const el of controls)el.disabled=false;
    }
  }
  form.onsubmit=event=>{event.preventDefault();void save(false)};
  $('voiceReset').onclick=()=>save(true);
  $('voiceClose').onclick=()=>dialog.close();
  dialog.addEventListener('cancel',event=>{if(saving)event.preventDefault()});
  dialog.addEventListener('close',()=>{
    watchModel();
    cancelPlayback();
    restoreStage();
    profile=null;
    directions.clear();
    designId=undefined;
    direction.value=persona.value=hello.value=$('voiceSample').textContent='';
  });
  $('voiceSetup').onclick=$('studioCustomize').onclick=open;
}
