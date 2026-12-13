import {wardrobe} from './presentation-channel.js';

const labels={ink:'Ink',cyber:'Humanoid',portrait:'Portrait'};
const starters=['af_heart','am_michael','bf_emma','bm_george'];
const engines={studio:'Studio',kitten:'Kitten Nano',kokoro:'Kokoro',system:'System'};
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
  return voiceName(id)+(id.startsWith('kt_')?'':id.startsWith('a')?' · US':' · UK');
}

export function availableEngines(session){
  const result={};
  if(session?.studio_voice)result.studio=session.studio_voices||starters;
  if(session?.kitten_voices?.length)result.kitten=session.kitten_voices;
  if(session?.neural_speech_installed)result.kokoro=starters;
  if(session?.speech)result.system=['af_heart'];
  return result;
}

export function spokenSettings(settings){
  const {voice_provider,voice,rate,mix_voice,mix_percent}=settings;
  const base={voice_provider,voice,rate};
  return voice_provider==='studio'&&mix_voice?{...base,mix_voice,mix_percent}:base;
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
export function setupCharacterVoice({current,preview,stop,commit,restoreStage}){
  const $=id=>document.getElementById(id);
  const dialog=$('voiceChooser'),engine=$('characterEngine'),voices=$('voiceChoices');
  const second=$('secondVoice'),weight=$('secondWeight'),pace=$('characterRate');
  const persona=$('characterPersona'),hello=$('characterHello');
  const status=$('voiceChoiceStatus'),listen=$('audition'),form=$('voiceForm');
  const suggestions=[...form.querySelectorAll('[data-tone]')];
  let profile,available,saving=false,playing=false,revision=0;

  function fill(select,items,format,value){
    select.replaceChildren(...items.map(id=>new Option(format(id),id)));
    if(items.includes(value))select.value=value;
  }
  function cancelPlayback(){
    if(!playing)return;
    revision++;
    stop();
    playing=false;
    listen.textContent='Hear a sample';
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
  }
  function settings(){
    const mix=engine.value==='studio'&&second.value;
    return {voice_provider:engine.value,voice:voices.value,rate:Number(pace.value),
      ...(mix?{mix_voice:mix,mix_percent:Number(weight.value)}:{})};
  }
  function update(){
    cancelPlayback();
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
    const label=labels[key]||title(key);
    available=availableEngines(session);
    const selected=custom?.voice||voice;
    $('voiceFor').textContent=name+' · '+label+' · All outfits';
    $('voiceSave').textContent='Save for '+label;
    $('voiceReset').hidden=!custom;
    fill(engine,Object.keys(available),v=>engines[v],selected.voice_provider);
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
    dialog.scrollTop=0;
  }

  for(const button of suggestions)button.onclick=()=>{
    persona.value=moods[button.dataset.tone];
    update();
  };
  engine.onchange=()=>{selectEngine();update()};
  voices.onchange=()=>{selectBlend();update()};
  second.onchange=update;
  for(const el of [weight,pace,persona,hello])el.oninput=update;
  listen.onclick=async()=>{
    if(playing){cancelPlayback();return}
    if(!voices.value)return;
    const ticket=++revision;
    status.textContent='';
    playing=true;
    listen.textContent='Stop preview';
    try{
      await preview(helloSample(profile.key,profile.name,hello.value,persona.value),settings());
    }finally{
      if(ticket===revision){playing=false;listen.textContent='Hear a sample'}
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
    cancelPlayback();
    restoreStage();
    profile=null;
    persona.value=hello.value=$('voiceSample').textContent='';
  });
  $('voiceSetup').onclick=$('studioCustomize').onclick=open;
}
