import {recentContext} from './conversation-context.js';
import {CameraRenderer} from './camera-output.js';
import {characters} from './characters.js';
import {loadAster} from './aster.js';
import {SpeechQueue,streamingSpeechQueue} from './speech-segments.js';
import {VoiceTurn,SpeechInterrupt,isVoiceStop,PauseTranscript,headphonePreview} from './voice-turn.js';
import {presentationFrame,parseVisemes,visemeAt,mouthPath,wardrobe,dressCharacter} from './presentation-channel.js';
import {characterKey,lookName,availableEngines,voiceLabel,helloSample,setupCharacterVoice,spokenSettings,voiceName,playDesignStream} from './character-voice.js';
import {startLocalClip,bufferReply,fetchMeetingSpeech} from './meeting-speech.js';
const $=id=>document.getElementById(id);
let importedAvatar=false;
let activeAgent='default', profiles=[], profileBusy=false, documentBusy=false;
const fields=['name','personality','accent','reduceMotion','provider','endpoint','model','speak','speechRate','voiceProvider','neuralVoice','knowledgeMode'];
let config={}, hadLegacyConfig=false;try{const raw=localStorage.getItem('op.config');hadLegacyConfig=!!raw;config=JSON.parse(raw||'{}')}catch{}
for(const id of fields){const el=$(id);if(id in config){if(el.type==='checkbox')el.checked=!!config[id];else el.value=config[id]}el.addEventListener('change',save)}
const hadStarter=config.provider==='bundled';
const preferredVoice=config.voiceProvider;
const preferredId=config.neuralVoice;
function defaultVoiceList(id){
  const provider=$('voiceProvider').value;
  const list=$('neuralVoice');
  const voices=availableEngines(session)[provider];
  // An imported profile can already own a designed default. New designs are
  // opt-in through the character editor only.
  list.disabled=$('speechRate').disabled=provider==='qwen';
  if(provider==='qwen'){
    list.replaceChildren(new Option(voiceName(id)+(voices?.includes(id)?'':' · unavailable'),id));
    return;
  }
  $('voiceProvider').querySelector('[value=qwen]')?.remove();
  if(provider==='system'||!voices?.length){
    if(!list.value||/^(kt|qd)_/.test(list.value)){
      list.replaceChildren(new Option('Heart · US','af_heart'));
    }
    return;
  }
  list.replaceChildren(...voices.map(v=>new Option(voiceLabel(v),v)));
  if(voices.includes(id))list.value=id;
}
$('voiceProvider').addEventListener('change',()=>{defaultVoiceList($('neuralVoice').value);save()});
function voiceReady(voice){
  const ids=availableEngines(session)[voice.voice_provider];
  if(!ids)return false;
  if(voice.voice_provider==='system')return true;
  return ids.includes(voice.voice)&&(!voice.mix_percent||ids.includes(voice.mix_voice));
}
const bundledEngine={provider:'bundled',endpoint:'http://127.0.0.1',model:'Qwen3 0.6B',knowledge_mode:'keyword'};
let keyDestination=null;
function inferenceDestination(){return $('provider').value+'|'+$('endpoint').value.trim()}
function clearMismatchedKey(){if($('key').value&&keyDestination!==inferenceDestination()){$('key').value='';keyDestination=null;$('credentialHint').textContent='Destination changed. Enter a key for the new endpoint if required.';}}
$('key').addEventListener('input',()=>{keyDestination=$('key').value?inferenceDestination():null;$('credentialHint').textContent='Keys are kept for the current endpoint only and cleared when the destination changes.';});
$('endpoint').addEventListener('input',clearMismatchedKey);
function credential(){clearMismatchedKey();return $('key').value||null;}
function save(){clearMismatchedKey();for(const id of fields){const el=$(id);config[id]=el.type==='checkbox'?el.checked:el.value}try{localStorage.setItem('op.config',JSON.stringify(config))}catch{}document.documentElement.style.setProperty('--accent',$('accent').value);document.body.classList.toggle('reduce-motion',$('reduceMotion').checked);$('avatarName').textContent=$('name').value||'Nova';$('avatarSub').textContent=importedAvatar?'AI companion':('AI companion · '+lookName(characterKey(config.character||'nova'))+' look');$('prompt').placeholder='Message '+$('avatarName').textContent+'…';const bundled=$('provider').value==='bundled';
  for(const id of ['endpoint','model','key'])$(id).disabled=bundled;
  $('starterInfo').hidden=!bundled;
  if($('openSetup'))$('openSetup').hidden=bundled;
  $('engineBadge').textContent=bundled?'On device · '+bundledEngine.model:$('provider').value==='ollama'?'Ollama selected':'API endpoint selected';
  $('speechRateValue').textContent=$('speechRate').value;$('neuralVoiceLabel').hidden=$('voiceProvider').value==='system';
  const v=voiceOptions();
  $('voiceName').textContent=v.voice_provider==='system'?'Voice':voiceName(v.voice);
}save();
for(const id of ['provider','endpoint','model','speak','voiceProvider'])$(id).addEventListener('change',()=>{if(handsFree)stop()});
$('provider').addEventListener('change',()=>{
  if($('provider').value==='bundled'){setEngine(bundledEngine);return;}
  if($('endpoint').value===bundledEngine.endpoint){
    $('endpoint').value=defaultEngine.endpoint;
    $('model').value=defaultEngine.model;
  }
  if($('provider').value==='compatible'&&$('endpoint').value==='http://127.0.0.1:11434')$('endpoint').value='http://127.0.0.1:1234/v1';else if($('provider').value==='ollama'&&$('endpoint').value==='http://127.0.0.1:1234/v1')$('endpoint').value='http://127.0.0.1:11434';save()});
let previewExpression='neutral';
function clearExpression(){previewExpression='neutral';$('stage').dataset.preview='neutral';for(const b of document.querySelectorAll('[data-expression]'))b.setAttribute('aria-pressed',String(b.dataset.expression==='neutral'));if(state==='idle'){$('stage').dataset.state='idle';$('stageStatus').textContent=stateLabels.idle;}}
function moveCharacterStage(page){if(page==='studio')$('studioStageMount').append($('stage'));else if($('stage').parentElement!==$('companion'))$('companion').prepend($('stage'));clearExpression();}
const headings={companion:'Companion',studio:'Character studio',engine:'Settings',meetings:'Meetings',knowledge:'Library'};
for(const b of document.querySelectorAll('[data-page]'))b.addEventListener('click',()=>{document.body.dataset.view=b.dataset.page;for(const p of document.querySelectorAll('.page'))p.hidden=p.id!==b.dataset.page;for(const n of document.querySelectorAll('.nav')){n.classList.toggle('active',n===b);if(n===b)n.setAttribute('aria-current','page');else n.removeAttribute('aria-current')};$('heading').textContent=headings[b.dataset.page];$('crumb').textContent=b.dataset.page.toUpperCase();moveCharacterStage(b.dataset.page);if(b.dataset.page==='knowledge'){refreshSemanticIndex();loadPrivacy()}else{$('backupPassword').value='';$('restoreFile').value=''}});
let token='', session, history=[], controller=null, epoch=0, audioContext=null, source=null, analyser=null, recorder=null, micStream=null, chunks=[], state='idle', vrm=null, recordTimer=null, pendingHistory=null, speechQueue=null, pendingAnswer=null;
function resetContextNotice(){$('contextNotice').hidden=true;}
function noteContextTrim(){ $('contextNotice').hidden=false; }
let handsFree=false, voiceTimer=null, micNode=null, micMeter=null;
let interruptMonitor=null,interruptMonitorGeneration=0,recordingMonitor=null;
let lastDestination=null, restoredHistory=false, timedSpeech=null, mouthPose=null;
let profileLoaded=false;
const stateLabels={idle:'Ready',thinking:'Thinking',speaking:'Speaking',requesting:'Requesting microphone',recording:'Listening · recording',transcribing:'Transcribing',preparing:'Preparing voice'};
function setState(s){state=s;document.body.dataset.activity=s;if(s!=='idle')clearExpression();$('studioVoice').disabled=$('hearFriend').disabled=s!=='idle';for(const b of document.querySelectorAll('[data-expression]'))b.disabled=s!=='idle';$('stage').dataset.state=s;$('stageStatus').textContent=stateLabels[s]||s;$('stop').disabled=s==='idle'&&!handsFree;$('send').disabled=s!=='idle';$('voiceSetup').disabled=(!profileLoaded||s!=='idle'||handsFree)&&!$('voiceChooser').open;$('mic').disabled=handsFree||!session?.transcription_installed||!['idle','recording'].includes(s);$('voiceMode').disabled=!handsFree&&(!session?.transcription_installed||s!=='idle');$('voiceMode').setAttribute('aria-pressed',String(handsFree));$('voiceMode').textContent=handsFree?'End voice mode':'Voice mode';$('voiceModeHint').hidden=!handsFree;$('interruptVoice').hidden=!(handsFree&&['thinking','preparing','speaking'].includes(s));}
function error(msg){$('error').textContent=msg||'';$('error').hidden=!msg}
function bootstrap(){let key='';try{key=new URLSearchParams(location.hash.slice(1)).get('op')||sessionStorage.getItem('op.bootstrap')||'';if(key){sessionStorage.setItem('op.bootstrap',key);if(location.hash.startsWith('#op='))window.history.replaceState(null,'',location.pathname+location.search)}}catch{}return key}
function storageNotice(){
  return session?.protected_memory
    ? 'Windows protects saved chats, memories, document contents and task titles for this account. Export a backup before moving devices.'
    : 'Saved chats, memories, documents and tasks are not encrypted on this device.';
}
async function init(){try{const r=await fetch('/api/session',{headers:{'x-op-bootstrap':bootstrap()}});if(!r.ok)throw Error('Open OpenPresence using its launcher to authorize this window.');session=await r.json();token=session.token;
$('chatProtection').textContent=storageNotice();
$('dataProtection').textContent=storageNotice()+' Profiles, dates and completion status remain visible. Backups use a separate password.';
if(typeof session.version==='string')$('appVersion').textContent='Developer preview · '+session.version;$('voiceStatus').textContent=`Local speech: ${session.speech?'available':'not installed'} · Neural voice: ${session.neural_speech_installed?'installed':'optional'} · Transcription: ${session.transcription_installed?'installed':'optional dependency missing'}`;$('remoteHint').textContent=session.remote_enabled?'Remote HTTPS endpoints enabled for this process.':'Remote endpoints disabled. Restart with OPENPRESENCE_ALLOW_REMOTE=1 to opt in.';setState('idle');$('diagnose').disabled=false;if($('openSetup'))$('openSetup').disabled=false}catch(e){error(e.message||'Local service is unavailable. Restart OpenPresence.')}}
function addMessage(role,text){$('messages').querySelector('.empty')?.remove();let box=document.createElement('div');box.className='message '+role;let label=document.createElement('small');label.textContent=role==='user'?'You':$('name').value||'Nova';let body=document.createElement('div');body.textContent=text;box.append(label,body);$('messages').append(box);scroll();return body}
function scroll(){$('messages').scrollTop=$('messages').scrollHeight}
function headers(){return {'Content-Type':'application/json','x-op-token':token}}
function ensureAudio(){if(!audioContext)audioContext=new AudioContext();if(audioContext.state==='suspended')audioContext.resume().catch(()=>{});return audioContext}
function haltAudio(){timedSpeech=null;mouthPose=null;if(source){const player=source;source=null;try{player.stop()}catch{}try{player.disconnect()}catch{}}if(analyser){try{analyser.disconnect()}catch{}analyser=null}}
function releaseMicrophone(){
  clearInterval(voiceTimer);voiceTimer=null;clearTimeout(recordTimer);
  if(recordingMonitor){discardMonitor(recordingMonitor);recordingMonitor=null;}
  else{
    try{micNode?.disconnect();micMeter?.disconnect()}catch{}
    micStream?.getTracks().forEach(t=>t.stop());
  }
  micNode=null;micMeter=null;micStream=null;
}
function stop(){handsFree=false;epoch++;stopInterruptMonitor();speechQueue?.cancel();speechQueue=null;if(pendingHistory){history=pendingHistory;pendingHistory=null;if(pendingAnswer)pendingAnswer.textContent=(pendingAnswer.textContent?pendingAnswer.textContent+' ':'')+'[Interrupted]';}pendingAnswer=null;controller?.abort();controller=null;haltAudio();if(recorder?.state==='recording'){recorder.onstop=null;recorder.stop()}releaseMicrophone();recorder=null;$('mic').textContent='Record';$('mic').setAttribute('aria-pressed','false');setState('idle')}
$('speak').addEventListener('change',()=>{
  if(!$('speak').checked&&speechQueue){
    speechQueue.cancel();
    haltAudio();
  }
});
$('stop').addEventListener('click',stop);$('clear').addEventListener('click',()=>{stop();history=[];resetContextNotice();restoredHistory=false;$('messages').replaceChildren();addMessage('assistant','Conversation cleared. What would you like to talk about?');error('')});
function activeCharacter(){
  const profile=profiles.find(p=>p.id===activeAgent);
  return profile?.character_settings?.[characterKey(config.character)];
}
function voiceOptions(){
  const voice=activeCharacter()?.voice;
  return voice?spokenSettings(voice):defaultVoice();
}
function defaultVoice(){
  const selected={rate:Number($('speechRate').value),voice_provider:$('voiceProvider').value,voice:$('neuralVoice').value};
  const saved=profiles.find(p=>p.id===activeAgent)?.voice_settings;
  if(selected.voice_provider==='qwen'&&saved?.voice_provider==='qwen')return spokenSettings(saved);
  if(saved?.mix_voice&&saved.voice_provider===selected.voice_provider&&saved.voice===selected.voice){
    selected.mix_voice=saved.mix_voice;
    selected.mix_percent=saved.mix_percent;
  }
  return selected;
}
async function prepareSpeech(text,run,options){
  if(run!==epoch)return;
  const signal=controller?.signal;
  if(!voiceReady(options))throw Error('This voice is unavailable. Choose an installed voice in Voice & personality.');
  if(!source)setState('preparing');
  const startedAt=performance.now();
  const r=await fetchMeetingSpeech({text:text.slice(0,3000),voice:options,headers,signal});
  if(!r.ok){const d=await r.json().catch(()=>null);throw Error(typeof d?.detail==='string'?d.detail:'Speech synthesis failed. Check your local voice engine.');}
  const buffer=await r.arrayBuffer();if(run!==epoch||signal?.aborted)return;
  const ctx=ensureAudio();await ctx.resume();if(run!==epoch||signal?.aborted)return;
  const decoded=await ctx.decodeAudioData(buffer);if(run!==epoch||signal?.aborted)return;
  const readyAt=performance.now();
  return {ctx,decoded,text,kitten:options.voice_provider==='kitten',readyAt,elapsed:readyAt-startedAt,timeline:parseVisemes(r.headers.get('X-OP-Visemes'),decoded.duration)};
}
// Only the saved local direction is needed to prepare the synthetic voice.
// Preparation is optional. Playback still reports real generation failures.
function prepareDesign(options){
  if(options?.voice_provider!=='qwen'||!voiceReady(options))return;
  prepareVoiceEngine(options);
}
function prepareVoiceEngine(options){
  void fetch('/api/speech/prepare',{method:'POST',headers:headers(),redirect:'error',
    body:JSON.stringify(options)}).catch(()=>{});
}
async function requestDesign(text,options,signal){
  if(!voiceReady(options))throw Error('Voice Design is unavailable. Choose an installed voice in Voice & personality.');
  if(!analyser)setState('preparing');
  const response=await fetch('/api/speech/stream',{method:'POST',headers:headers(),signal,
    redirect:'error',body:JSON.stringify({...options,text:text.slice(0,3000)})});
  if(!response.ok){
    const data=await response.json().catch(()=>null);
    throw Error(typeof data?.detail==='string'?data.detail:'Voice Design failed. Try again or choose another voice.');
  }
  return response;
}
async function playDesign(response,run,signal,duringResponse,buffered){
  const ctx=ensureAudio();
  let meter;
  try{
    await ctx.resume();
    signal.throwIfAborted();
    meter=analyser=ctx.createAnalyser();
    meter.fftSize=256;
    meter.connect(ctx.destination);
    await playDesignStream(response,ctx,meter,signal,()=>{
      if($('voiceChooser').open)$('voicePreviewState').textContent='Playing sample';
      setState('speaking');
    },buffered);
  }catch(e){
    if(!signal.aborted)throw e;
  }finally{
    meter?.disconnect();
    if(analyser===meter)analyser=null;
    if(run===epoch)setState(duringResponse?'thinking':'idle');
  }
}
async function streamDesign(text,run,options){
  if(run!==epoch||controller?.signal.aborted)return;
  const signal=controller.signal;
  const response=await requestDesign(text,options,signal);
  if(run===epoch&&!signal.aborted)await playDesign(response,run,signal,false);
}
async function say(text,run,options=voiceOptions()){
  if(options.voice_provider==='qwen')return streamDesign(text,run,options);
  const prepared=await prepareSpeech(text,run,options);
  await playSpeech(prepared,run,false);
}
async function playSpeech(prepared,run,duringResponse){
  const signal=controller?.signal;
  if(!prepared||run!==epoch||signal?.aborted||(duringResponse&&!$('speak').checked))return;
  const {ctx,decoded,timeline}=prepared;
  const player=ctx.createBufferSource(),meter=ctx.createAnalyser();
  source=player;analyser=meter;meter.fftSize=256;player.buffer=decoded;player.connect(meter);meter.connect(ctx.destination);setState('speaking');
  try{await new Promise(resolve=>{player.onended=resolve;timedSpeech=timeline.length?{player,timeline,start:ctx.currentTime}:null;startLocalClip(player,prepared.kitten&&!timeline.length)})}
  finally{try{player.disconnect()}catch{}try{meter.disconnect()}catch{}if(source===player){source=null;timedSpeech=null;mouthPose=null;}if(analyser===meter)analyser=null;}
  if(run===epoch&&!signal?.aborted)setState(duringResponse?'thinking':'idle');
}
function replyPersonality(character){
  const style=character?.personality||$('personality').value;
  if(!handsFree)return style;
  const guidance='This is a live spoken conversation. Use everyday phrasing. Give the answer in one short sentence unless more detail is requested. Skip canned introductions. On follow-ups, apply the change to the original facts and keep the other constraints. For calculations, briefly state the updated inputs and check the result. Avoid adding unstated details. Follow corrections without restarting the previous answer.';
  return [style,guidance].join(' ').trim().slice(0,2000);
}

// Only a deliberate follow-up keeps the question. Ordinary Stop, navigation
// and permission changes must still discard an unfinished exchange.
function interruptAndListen(monitor=null){
  const question=pendingHistory&&history.at(-1);
  stop();
  if(question?.role==='user'){
    history=recentContext([...history,question,{role:'assistant',content:'[Interrupted]'}]).messages;
  }
  handsFree=true;
  setState('idle');
  void recordVoice(true,monitor);
}
async function submit(text){if(benchmarkBusy||modelPullController){error('Wait for the local model test or download to finish.');return}if(state!=='idle'||profileBusy||memoryBusy||privacyBusy||!text.trim())return;if(!token){error('Service not ready. Reload the page.');return}if(Array.from(text).length>12000){error('Enter a message of up to 12,000 characters.');return}const remember=text.trim().match(/^(?:please )?remember that\s+([\s\S]{1,500})$/i);
if(remember){
  if(handsFree)stop();
  openMemories(remember[1]);
  if($('memories').open)$('prompt').value='';
  return;
}
const destination=$('endpoint').value.trim()+'|'+$('provider').value;if(lastDestination!==null&&lastDestination!==destination&&history.length){if(!confirm('Inference destination changed. Clear conversation before continuing to prevent sending previous messages to the new provider?'))return;history=[];resetContextNotice();restoredHistory=false;$('messages').replaceChildren();}lastDestination=destination;if(restoredHistory&&history.length){let external;try{external=!['localhost','127.0.0.1','[::1]'].includes(new URL($('endpoint').value).hostname)}catch{error('Enter a valid inference endpoint.');return}if(external&&!confirm('Send this restored private conversation to the selected external model?'))return;}const useKnowledge=$('useKnowledge').checked;let allowExternal=false;if(useKnowledge){try{allowExternal=!['localhost','127.0.0.1','[::1]'].includes(new URL($('endpoint').value).hostname)}catch{error('Enter a valid inference endpoint.');return}if(allowExternal&&!confirm('Send relevant private knowledge excerpts to this external model for this question?'))return;}restoredHistory=false;if($('speak').checked)ensureAudio();error('');const run=++epoch;controller=new AbortController();const oldHistory=history.slice();pendingHistory=oldHistory;history.push({role:'user',content:text});addMessage('user',text);$('prompt').value='';const answer=addMessage('assistant','');pendingAnswer=answer;setState('thinking');if(handsFree&&$('headphoneInterrupt').checked)void startInterruptMonitor(run);let result='';
const character=activeCharacter();
const greeting=character?.greeting?.trim()||'';
const opening=oldHistory.length||(handsFree&&/^meow[.!]?$/i.test(greeting))?'':greeting;
const voiceSettings=voiceOptions();
// Generate a short private greeting with the first sentence. Otherwise the
// designer would need a separate inference just for "Meow!".
const designed=voiceSettings.voice_provider==='qwen';
if(designed&&$('speak').checked)prepareDesign(voiceSettings);
let firstLine=true;
const current=()=>run===epoch&&!controller?.signal.aborted;
const withGreeting=text=>{
  const line=firstLine&&opening?opening+' '+text:text;
  firstLine=false;
  return line;
};
const queue=!$('speak').checked?null:designed?streamingSpeechQueue(
  (text,signal)=>requestDesign(withGreeting(text),voiceSettings,signal),
  (response,signal,buffered)=>playDesign(response,run,signal,true,buffered),current
):new SpeechQueue(async (clip,next)=>{
    if(clip && next?.ready && ['studio','kitten'].includes(voiceSettings.voice_provider)){
      await bufferReply({audio:clip.decoded,phrases:[clip.text,next.text],elapsed:clip.elapsed,
        readyAt:clip.readyAt,next:next.ready},controller.signal);
    }
    if(queue.active())return playSpeech(clip,run,true);
  },current,
  text=>prepareSpeech(withGreeting(text),run,voiceSettings),voiceSettings.voice_provider==='studio');
speechQueue=queue;try{const r=await fetch('/api/chat',{method:'POST',headers:headers(),signal:controller.signal,body:JSON.stringify({provider:$('provider').value,endpoint:$('endpoint').value,model:$('model').value,name:$('name').value,personality:replyPersonality(character),recall:$('provider').value==='bundled',key:credential(),messages:recentContext(history,true).messages,agent_id:activeAgent,use_knowledge:useKnowledge,knowledge_mode:$('knowledgeMode').value,allow_external_knowledge:allowExternal})});if(!r.ok){const d=await r.json();throw Error(typeof d.detail==='string'?d.detail:`Request failed (${r.status}).`)}let reader=r.body.getReader(),decoder=new TextDecoder(),pending='',doneEvent=false;while(true){const {value,done}=await reader.read();if(run!==epoch)return;if(done)break;pending+=decoder.decode(value,{stream:true});const lines=pending.split('\n');pending=lines.pop();for(const line of lines){if(!line.trim())continue;const e=JSON.parse(line);if(e.error)throw Error(e.error);if(e.sources)renderSources(answer,e.sources);if(e.done)doneEvent=true;if(e.delta){
  const chunk=(!result&&opening?opening+' ':'')+e.delta;
  result+=chunk;answer.textContent=result;queue?.push(e.delta);scroll()
}}}if(!doneEvent||!result.trim())throw Error('Model returned an incomplete or empty answer.');daily?.attachTaskAction(answer);scroll();history.push({role:'assistant',content:result});const retained=recentContext(history);history=retained.messages;if(retained.omitted)noteContextTrim();pendingHistory=null;pendingAnswer=null;if(queue)await queue.finish();
  // Keep the headphones input open across the playback boundary. An older
  // reply must never detach the monitor belonging to a newer turn.
  if(run===epoch&&handsFree&&interruptMonitor)return stopInterruptMonitor(true);
}catch(e){if(run===epoch&&e.name!=='AbortError'){queue?.cancel();controller?.abort();haltAudio();if(pendingHistory){history=oldHistory;pendingHistory=null;answer.textContent=result?result+' [Incomplete response]':'No response received.'}error(e.message)}}finally{if(run===epoch){stopInterruptMonitor();pendingAnswer=null;speechQueue=null;controller=null;setState('idle')}}}
$('composer').addEventListener('submit',e=>{e.preventDefault();submit($('prompt').value)});$('prompt').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit($('prompt').value)}});
for(const b of document.querySelectorAll('[data-prompt]'))b.addEventListener('click',()=>submit(b.dataset.prompt));
function previewVoice(){
  const key=characterKey(config.character), custom=activeCharacter();
  return speakPreview(helloSample(key,$('name').value||'Nova',custom?.greeting??'',custom?.personality));
}
async function speakPreview(text,options){if(state!=='idle'||privacyBusy)return;clearExpression();$('studioFeedback').textContent='';ensureAudio();error('');const run=++epoch;controller=new AbortController();try{await say(text,run,options)}catch(e){if(run===epoch){error(e.message);if($('voiceChooser').open)$('voiceChoiceStatus').textContent=e.message;$('studioFeedback').textContent=e.message}}finally{if(run===epoch){setState('idle');controller=null}}}
$('voicePreview').addEventListener('click',previewVoice);$('studioVoice').addEventListener('click',previewVoice);
for(const b of document.querySelectorAll('[data-expression]'))b.addEventListener('click',()=>{if(state!=='idle')return;clearExpression();previewExpression=b.dataset.expression;$('stage').dataset.preview=previewExpression;$('stage').dataset.state=['listening','thinking'].includes(previewExpression)?previewExpression:'idle';$('stageStatus').textContent=previewExpression==='neutral'?'At rest':`Preview: ${b.textContent}`;for(const option of document.querySelectorAll('[data-expression]'))option.setAttribute('aria-pressed',String(option===b))});
function localVoiceDestination(){try{return ['localhost','127.0.0.1','[::1]'].includes(new URL($('endpoint').value).hostname)}catch{return false}}
function voiceModeAllowed(){return !benchmarkBusy&&!modelPullController&&localVoiceDestination()&&$('speak').checked&&voiceReady(voiceOptions())&&!document.hidden&&meetingState==='idle'}
async function refreshMicrophones(){const field=$('micDevice'),status=$('micDeviceStatus'),previous=field.value,b=$('refreshMics');b.disabled=true;try{if(!navigator.mediaDevices?.enumerateDevices)throw Error('Microphone selection is unavailable in this window. Use the browser launcher.');const devices=(await navigator.mediaDevices.enumerateDevices()).filter(d=>d.kind==='audioinput'&&d.deviceId&&d.deviceId!=='default');field.replaceChildren(new Option('System default',''));for(const [i,d] of devices.entries())field.add(new Option(d.label||`Microphone ${i+1}`,d.deviceId));if(previous&&devices.some(d=>d.deviceId===previous))field.value=previous;else if(previous){field.add(new Option('Previously selected — unavailable',previous));field.value=previous;}status.textContent=devices.length?`${devices.length} input${devices.length===1?'':'s'} found. Device labels may require microphone access.`:'No named inputs found. Allow microphone access or use the system default.';}catch(e){status.textContent=e.message;}finally{b.disabled=false;}}
$('refreshMics').addEventListener('click',refreshMicrophones);$('micDevice').addEventListener('change',()=>{if(handsFree||['recording','requesting','transcribing'].includes(state))stop()});
function microphoneConstraints(){const selected=$('micDevice').value;return {audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true,...(selected?{deviceId:{exact:selected}}:{})}};}
function discardMonitor(m){
  if(!m)return;
  clearInterval(m.timer);
  m.preview?.discard();
  for(const node of [m.node,m.meter,m.delay]){try{node?.disconnect()}catch{}}
  for(const stream of [m.output?.stream,m.stream])stream?.getTracks().forEach(t=>t.stop());
}
function stopInterruptMonitor(retain=false){
  interruptMonitorGeneration++;
  const m=interruptMonitor;interruptMonitor=null;
  $('interruptMonitorStatus').textContent='';
  if(!retain){discardMonitor(m);return null;}
  clearInterval(m.timer);
  return m;
}
async function startInterruptMonitor(run){
  if(!handsFree||!$('headphoneInterrupt').checked||!voiceModeAllowed())return;
  stopInterruptMonitor();const generation=interruptMonitorGeneration;
  const monitor={};
  const current=()=>generation===interruptMonitorGeneration&&run===epoch&&handsFree&&$('headphoneInterrupt').checked&&voiceModeAllowed();
  $('interruptMonitorStatus').textContent='Opening microphone for headphone interruption…';
  try{
    const ctx=ensureAudio();await ctx.resume();if(!current())return;
    monitor.stream=await navigator.mediaDevices.getUserMedia(microphoneConstraints());
    if(!current()){discardMonitor(monitor);return;}
    const node=monitor.node=ctx.createMediaStreamSource(monitor.stream);
    const meter=monitor.meter=ctx.createAnalyser();meter.fftSize=1024;node.connect(meter);
    // Keep the previous 600 ms in Web Audio only. Record the delayed branch
    // after detection, while the live meter still times the end of the turn.
    monitor.delay=ctx.createDelay(.6);monitor.delay.delayTime.value=.6;
    monitor.output=ctx.createMediaStreamDestination();
    node.connect(monitor.delay).connect(monitor.output);
    const detector=SpeechInterrupt.headphones(),buffer=new Float32Array(meter.fftSize);
    const timer=setInterval(()=>{
      if(!current()){if(generation===interruptMonitorGeneration)stopInterruptMonitor();return;}
      meter.getFloatTimeDomainData(buffer);let sum=0;for(const v of buffer)sum+=v*v;
      if(detector.observe(Math.sqrt(sum/buffer.length),performance.now())){
        monitor.interrupted=true;
        interruptAndListen(stopInterruptMonitor(true));
      }
    },20);
    monitor.detector=detector;monitor.timer=timer;interruptMonitor=monitor;
    headphonePreview(ctx,node).then(preview=>{
      if(current())monitor.preview=preview;
      else preview?.discard();
    }).catch(()=>{}); // Delayed recording still works without AudioWorklet.
    $('interruptMonitorStatus').textContent='Listening for interruption · 0.6 seconds buffered locally.';
  }catch(e){discardMonitor(monitor);if(current())$('interruptMonitorStatus').textContent='Automatic interruption unavailable. Use Interrupt and listen.';}
}
$('headphoneInterrupt').addEventListener('change',()=>{if(handsFree)stop()});
async function recordVoice(automatic=false,monitor=null){
  if(state!=='idle'||privacyBusy){discardMonitor(monitor);return;}
  if(automatic&&(!handsFree||!voiceModeAllowed())){discardMonitor(monitor);stop();error('Voice mode needs local inference, enabled speech and no active meeting.');return;}
  error('');const run=++epoch;setState('requesting');
  try{
    $('interruptMonitorStatus').textContent='';
    recordingMonitor=monitor;
    // Reuse the live track when quiet. If speech began just before playback
    // ended, preserve its onset without treating a single spike as a turn.
    const buffered=monitor&&(monitor.interrupted||monitor.detector.last!==null);
    const stream=monitor?(buffered?monitor.output.stream:monitor.stream)
      :await navigator.mediaDevices.getUserMedia(microphoneConstraints());
    if(run!==epoch){stream.getTracks().forEach(t=>t.stop());return}
    micStream=stream;const capture=new MediaRecorder(stream);recorder=capture;const recorded=[];
    const early=automatic&&!buffered;
    const live=buffered && monitor.preview;
    if(live)live.start();
    else monitor?.preview?.discard();
    let endedOnPause=false;
    const request=controller=new AbortController();
    const preview=new PauseTranscript(async clip=>{
      request.signal.throwIfAborted();
      const data=new FormData();data.append('audio',clip,'recording');
      const r=await fetch('/api/transcribe',{method:'POST',headers:{'x-op-token':token},body:data,signal:request.signal});
      const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Transcription failed.');
      return String(d.text||'').trim();
    });
    capture.ondataavailable=e=>{if(e.data.size)recorded.push(e.data)};
    capture.onerror=()=>{if(run===epoch){stop();error('Recording failed. Check your microphone.')}};
    capture.onstop=async()=>{
      if(run!==epoch)return;
      releaseMicrophone();recorder=null;$('mic').textContent='Record';$('mic').setAttribute('aria-pressed','false');
      setState('transcribing');let transcript='';
      try{
        transcript=await preview.finish(new Blob(recorded,{type:capture.mimeType}),endedOnPause);
        if(run!==epoch)return;
        if(!transcript)throw Error('No speech detected. Try again.');
      }catch(e){if(run===epoch){stop();error(e.message)}return}
      if(run!==epoch)return;controller=null;setState('idle');
      if(!automatic){$('prompt').value=transcript;$('prompt').focus();return;}
      if(!handsFree||!voiceModeAllowed()){stop();return;}
      if(isVoiceStop(transcript)){
        stop();
        $('interruptMonitorStatus').textContent='Voice mode ended. The microphone is off.';
        return;
      }
      const nextInput=await submit(transcript);
      // A user interruption owns the newer capture. An older turn may finish later.
      if(epoch>run+1){discardMonitor(nextInput);return;}
      if(handsFree&&state==='idle'&&$('error').hidden&&voiceModeAllowed()){
        void recordVoice(true,nextInput);
      }else{
        discardMonitor(nextInput);
        if(handsFree)stop();
      }
    };
    if(automatic){
      const ctx=ensureAudio();await ctx.resume();if(run!==epoch)return;
      if(monitor){micNode=monitor.node;micMeter=monitor.meter;}
      else{micNode=ctx.createMediaStreamSource(stream);micMeter=ctx.createAnalyser();micMeter.fftSize=512;micNode.connect(micMeter);}
      const buffer=new Float32Array(micMeter.fftSize),turn=new VoiceTurn(performance.now(),{interrupted:!!monitor?.interrupted});
      voiceTimer=setInterval(()=>{
        if(run!==epoch||!voiceModeAllowed()){if(run===epoch)stop();return;}
        micMeter.getFloatTimeDomainData(buffer);let sum=0;for(const v of buffer)sum+=v*v;
        const now=performance.now();
        const progress=turn.observe(Math.sqrt(sum/buffer.length),now);
        if(early||live)preview.observe(turn,now,recorded,capture.mimeType,live?.snapshot);
        if(progress==='timeout'){stop();error('No speech detected. Start voice mode when you are ready.');}
        else if(progress==='complete'&&capture.state==='recording'){endedOnPause=true;clearInterval(voiceTimer);capture.stop()}
      },40);
    }
    if(early)capture.start(100);else capture.start();
    setState('recording');$('mic').textContent='Finish';$('mic').setAttribute('aria-pressed','true');
    recordTimer=setTimeout(()=>{if(run===epoch&&capture.state==='recording'){if(automatic){stop();error('Voice turn timed out. Start voice mode again.')}else capture.stop()}},automatic?46000:60000);
  }catch(e){if(run===epoch){stop();error('Microphone unavailable: '+e.message+'. Check the selected input in AI engine settings.')}}
}
$('mic').addEventListener('click',()=>{if(handsFree)return;if(state==='recording'){recorder?.stop();return}void recordVoice()});
$('voiceMode').addEventListener('click',()=>{if(handsFree){stop();return}if(!voiceModeAllowed()){error('Enable local inference and speech, install transcription, and leave any meeting before starting voice mode.');return}handsFree=true;setState('idle');ensureAudio();
  const options=voiceOptions();
  if(options.voice_provider==='kitten')prepareVoiceEngine(options);
  void recordVoice(true)
});
$('interruptVoice').addEventListener('click',()=>{if(!handsFree||!['thinking','preparing','speaking'].includes(state)||!voiceModeAllowed())return;interruptAndListen()});
function microphoneActive(){return handsFree||['requesting','recording','transcribing'].includes(state);}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&microphoneActive())stop()});
window.addEventListener('pagehide',()=>{if(state!=='idle'||handsFree)stop()});
for(const b of document.querySelectorAll('[data-page]'))b.addEventListener('click',()=>{if(microphoneActive()&&b.dataset.page!=='companion')stop()});
document.addEventListener('keydown',e=>{if(e.defaultPrevented||e.isComposing||$('memories')?.open||$('directRoom')?.open||$('presenterRoom')?.open)return;if(e.key==='Escape'&&(state!=='idle'||handsFree)){e.preventDefault();stop();return;}
  if(!e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.repeat)return;
  // App-local shortcuts only; no microphone or external actions on a key press.
  const key=e.key.toLowerCase();if(key==='m'){e.preventDefault();document.querySelector('[data-page=companion]').click();$('prompt').focus();}
  else if(key==='s'){e.preventDefault();document.querySelector('[data-page=studio]').click();$('profileSelect').focus();}
});
let presentationChannel=null,presentationTimer=null,presentationNative=false,presentationRevision=0,presentationKey=null;
const expandIcon=$('presentationOpen').firstElementChild;
function closePresentation(){presentationRevision++;clearInterval(presentationTimer);presentationTimer=null;presentationChannel?.close();presentationChannel=null;if(presentationNative&&presentationKey)window.pywebview?.api?.close_character?.(presentationKey).catch(()=>{});presentationNative=false;presentationKey=null;$('presentationOpen').setAttribute('aria-pressed','false');$('presentationOpen').replaceChildren(expandIcon);$('presentationOpen').setAttribute('aria-label','Character view');$('presentationOpen').disabled=false}
$('presentationOpen').addEventListener('click',async()=>{
  if(presentationChannel){closePresentation();return}
  if(!token){error('Open the authorized companion first.');return}
  const revision=++presentationRevision;
  try{const key=Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');presentationKey=key;presentationChannel=new BroadcastChannel('op-character-'+key);const api=window.pywebview?.api;if(api?.open_character){$('presentationOpen').disabled=true;presentationNative=true;const result=await api.open_character(key);if(revision!==presentationRevision){await api.close_character(key);return}if(!result?.opened)throw Error('Native character window could not open.');}else window.open('/assets/presence.html#'+key,'_blank','noopener,noreferrer');presentationTimer=setInterval(publishPresentation,100);publishPresentation();$('presentationOpen').setAttribute('aria-pressed','true');$('presentationOpen').textContent='End character view';$('presentationOpen').setAttribute('aria-label','End character view');$('presentationOpen').disabled=false;}
  catch{if(revision!==presentationRevision)return;closePresentation();error('Character view is unavailable. Try the browser launcher instead.');$('studioFeedback').textContent='Character view could not open. Try browser mode.'}
});
window.addEventListener('pagehide',closePresentation);
let samples=new Uint8Array(256), openness=0;
function publishPresentation(){
  if(!presentationChannel)return;
  const visualState=state==='idle'&&meetingState==='speaking'?'meeting-speaking':state;
  try{presentationChannel.postMessage(presentationFrame({character:config.character,name:$('name').value,accent:$('accent').value,state:visualState,mouth:openness,pose:mouthPose,reduced:$('reduceMotion').checked||motionPreference.matches}));}catch{closePresentation()}
}
// Integrate in elapsed time so gaze and speech have the same response at 30/60/120 Hz.
const motionPreference=matchMedia('(prefers-reduced-motion: reduce)');
const attention={x:0,y:0,until:0};
let gazeX=0,gazeY=0,lastFrame=0;
$('stage').addEventListener('pointermove',event=>{
  if(event.pointerType==='touch'||motionPreference.matches||$('reduceMotion').checked)return;
  const box=$('stage').getBoundingClientRect();
  attention.x=12*((event.clientX-box.left)/box.width-.5);
  attention.y=8*((event.clientY-box.top)/box.height-.5);
  attention.until=performance.now()+1550;
});
$('stage').addEventListener('pointerleave',()=>{attention.until=0});
function animate(now=performance.now()){
  const dt=Math.min(100,Math.max(1,now-lastFrame||16));
  lastFrame=now;
  const reduced=motionPreference.matches||$('reduceMotion').checked;
  let target=0;mouthPose=null;
  if(analyser&&state==='speaking'){
    analyser.getByteTimeDomainData(samples);let total=0;for(const v of samples)total+=((v-128)/128)**2;target=Math.min(1,Math.sqrt(total/samples.length)*5);
    if(timedSpeech&&timedSpeech.player===source&&audioContext){
      mouthPose=visemeAt(timedSpeech.timeline,(audioContext.currentTime-timedSpeech.start)*1000);
      if(mouthPose==='closed')target=0;else if(mouthPose==='open')target=.65+.35*target;else if(mouthPose==='round')target=.35+.45*target;else if(mouthPose==='wide')target=.2+.4*target;else if(mouthPose==='teeth')target=.1+.2*target;
    }
  }
  const expression=state==='idle'?previewExpression:'neutral';if(expression==='surprised')target=.7;
  openness+=(target-openness)*(1-Math.exp(-dt/(mouthPose==='closed'?15:target>openness?31:52)));
  const path=expression==='happy'?'M162 182 Q180 205 198 182':mouthPath(openness,mouthPose);
  $('mouth')?.setAttribute('d',path);$('mouth')?.setAttribute('fill',openness>.07?(config.character==='miso'?'#4d3833':config.character==='sage'?'#6a343b':'var(--accent)'):'none');
  $('stage').dataset.viseme=mouthPose||'amplitude';
  const visualState=['listening','thinking'].includes(expression)?expression:state;
  const gaze=$('character').querySelector('.gaze');
  if(gaze||vrm?.configure){
    const following=now<attention.until&&visualState==='idle';
    const lookingAway=visualState==='thinking'||visualState==='transcribing';
    const x=following?attention.x:lookingAway?5:0;
    const y=following?attention.y:lookingAway?-4:0;
    const step=1-Math.exp(-dt/90);
    gazeX=reduced?0:gazeX+(x-gazeX)*step;
    gazeY=reduced?0:gazeY+(y-gazeY)*step;
    const scale=gaze?.closest('.portrait') ? .32 : 1;
    const transform='translate('+(gazeX*scale).toFixed(1)+' '+(gazeY*scale).toFixed(1)+')';
    if(gaze&&gaze.getAttribute('transform')!==transform)gaze.setAttribute('transform',transform);
  }
  vrm?.update(visualState,openness,reduced,expression,mouthPose,gazeX,gazeY);requestAnimationFrame(animate);
}animate();
let avatarEpoch=0;
function showPortraitControls(human){
  $('friendOptions').hidden=true;
  $('friendStatus').hidden=true;
  $('makeFriend').setAttribute('aria-pressed','false');
  $('makeFriend').textContent='Create a 3D companion';
  $('makePortrait').setAttribute('aria-pressed',String(human));
  $('portraitOptions').hidden=!human;
}
async function importAvatar(file){const revision=++avatarEpoch;if(!file)return;if(file.size>50*1024*1024){$('vrmStatus').textContent='Model exceeds 50 MB.';return}try{const mod=await import('/assets/vendor/vrm.js');const candidate=await mod.loadAvatar(file,$('avatarMount'));if(revision!==avatarEpoch){candidate.dispose();return}vrm?.dispose();vrm=candidate;importedAvatar=true;if(cameraJob)void stopAvatarCamera('Imported avatars are not supported by camera output.');showPortraitControls(false);$('character').setAttribute('hidden','');$('vrmStatus').textContent='Character loaded. Return to Companion to see it.'}catch(e){if(revision===avatarEpoch)$('vrmStatus').textContent='Could not load VRM. Check the optional renderer, file compatibility and asset size.'}}
$('vrmFile').addEventListener('change',()=>importAvatar($('vrmFile').files[0]));
async function selectAster(){const revision=++avatarEpoch;$('vrmStatus').textContent='Loading the bundled 3D character…';try{const r=await fetch('/assets/characters/aster.vrm');if(!r.ok)throw Error('Bundled character is unavailable.');const candidate=await loadAster(await r.blob(),$('avatarMount'));if(revision!==avatarEpoch){candidate.dispose();return}vrm?.dispose();vrm=candidate;importedAvatar=false;config.character='aster';showPortraitControls(false);$('character').setAttribute('hidden','');$('stage').dataset.character='aster';for(const b of document.querySelectorAll('[data-avatar]'))b.setAttribute('aria-pressed','false');$('asterAvatar').setAttribute('aria-pressed','true');$('vrmStatus').textContent='Aster loaded with the built-in 3D renderer. Preview it here or return to Companion.';save()}catch(e){if(revision===avatarEpoch)$('vrmStatus').textContent=e.message}}
$('asterAvatar').addEventListener('click',selectAster);
const originalCharacter=characters.nova;
// Avatar camera is independent of microphone, meeting bot and desktop capture.
let cameraJob=null;
function cameraControls(active){
  $('startCamera').disabled=active;$('stopCamera').disabled=!active;$('cameraStopGlobal').hidden=!active;
}
async function stopAvatarCamera(message='Camera stopped.'){
  const job=cameraJob;if(!job)return;
  cameraJob=null;clearTimeout(job.timer);job.abort.abort();job.renderer?.dispose();cameraControls(false);
  $('cameraStatus').textContent=job.sid?'Stopping camera…':message;
  if(job.sid){try{const r=await fetch('/api/camera/stop',{method:'POST',headers:{...headers(),'x-op-camera':job.sid},keepalive:true});if(!r.ok)throw Error('Stop not confirmed.');const d=await r.json();if(!cameraJob)$('cameraStatus').textContent=d.state==='idle'?message:(d.message||'Stop not confirmed. Check the virtual camera.');}catch{if(!cameraJob)$('cameraStatus').textContent='Frame transmission stopped; driver closure not confirmed. Check the virtual camera or restart OpenPresence.';}}
}
async function cameraTick(job){
  if(cameraJob!==job)return;
  try{
    if(importedAvatar)throw Error('Choose a bundled avatar for camera output.');
    const frame=presentationFrame({character:config.character,name:$('name').value,accent:$('accent').value,state:state==='idle'&&meetingState==='speaking'?'meeting-speaking':state,mouth:openness,pose:mouthPose,reduced:$('reduceMotion').checked||motionPreference.matches});
    const pixels=await job.renderer.render(frame);if(cameraJob!==job)return;
    const r=await fetch('/api/camera/frame',{method:'POST',headers:{'Content-Type':'application/octet-stream','x-op-token':token,'x-op-camera':job.sid},body:pixels,signal:job.abort.signal});
    if(!r.ok)throw Error('Avatar camera stopped accepting frames. Check the driver and restart camera output.');
    if(cameraJob===job)job.timer=setTimeout(()=>cameraTick(job),100);
  }catch(e){if(cameraJob===job)await stopAvatarCamera(e.message);}
}
$('startCamera').addEventListener('click',async()=>{
  if(cameraJob||!token)return;
  if(importedAvatar){$('cameraStatus').textContent='Choose a bundled avatar for camera output.';return;}
  if(!confirm('Start an AI-labelled avatar video on this computer’s virtual camera? Other apps that select this camera can see the character. No desktop, microphone or chat is captured.'))return;
  const job={abort:new AbortController(),sid:null,renderer:null,timer:null};cameraJob=job;cameraControls(true);$('cameraStatus').textContent='Starting the virtual camera…';
  try{
    const r=await fetch('/api/camera/start',{method:'POST',headers:headers(),body:JSON.stringify({consent:true}),signal:job.abort.signal});
    const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Virtual camera unavailable.');
    if(cameraJob!==job){if(d.session)void fetch('/api/camera/stop',{method:'POST',headers:{...headers(),'x-op-camera':d.session}}).catch(()=>{});return;}
    if(typeof d.session==='string')job.sid=d.session;
    if(!job.sid||d.width!==640||d.height!==360)throw Error('Unexpected virtual camera response.');
    job.renderer=new CameraRenderer({original:originalCharacter,characters,loadAster,width:d.width,height:d.height});
    $('cameraStatus').textContent=`Avatar video active on ${d.device||'the virtual camera'}. Choose this camera in your own meeting application. Audio is not routed.`;void cameraTick(job);
  }catch(e){if(cameraJob===job)await stopAvatarCamera(e.message);}
});
$('stopCamera').addEventListener('click',()=>void stopAvatarCamera());$('cameraStopGlobal').addEventListener('click',()=>void stopAvatarCamera());
window.addEventListener('pagehide',()=>void stopAvatarCamera());

const friendOptions=[...$('friendOptions').querySelectorAll('select')];
function applyFriend(){
  const human=friendOptions[0].value==='5';
  const base='f1-'+friendOptions.slice(0,human?7:5).map(option=>option.value).join('');
  const existing=wardrobe(config.character);
  chooseCharacter(existing?dressCharacter(base,existing.outfit,existing.style):base);
}
$('makeFriend').addEventListener('click',applyFriend);
$('hearFriend').addEventListener('click',previewVoice);
for(const button of document.querySelectorAll('[data-species]')){
  button.addEventListener('click',()=>{
    friendOptions[0].value=button.dataset.species;
    applyFriend();
  });
}
for(const option of friendOptions)option.addEventListener('change',applyFriend);
$('waveFriend').addEventListener('click',()=>{
  if(motionPreference.matches||$('reduceMotion').checked){
    $('friendStatus').hidden=false;
    $('friendStatus').textContent='Waving is off while reduced motion is enabled.';
  }else if(vrm?.wave){
    $('friendStatus').hidden=true;
    vrm.wave();
  }
});
async function selectFriend(name){
  const revision=++avatarEpoch;
  const feedback=$('friendStatus');
  showPortraitControls(false);
  $('makeFriend').setAttribute('aria-pressed','true');
  $('makeFriend').textContent='3D companion';
  $('friendOptions').hidden=false;
  const human=name[3]==='5';
  for(const button of document.querySelectorAll('[data-species]')){
    button.setAttribute('aria-pressed',String(button.dataset.species===name[3]));
  }
  friendOptions.forEach((option,i)=>{
    option.parentElement.hidden=i===0||(i>=5&&!human);
    if(i<5||human)option.value=name[i+3];
  });
  friendOptions[1].parentElement.firstChild.textContent=human?'Skin tone':'Coat';
  const colors=human?['Porcelain','Honey','Amber','Chestnut','Espresso']:['Cinnamon','Cocoa','Vanilla','Storm','Blossom'];
  colors.forEach((color,i)=>friendOptions[1].options[i].textContent=color);
  friendOptions[2].parentElement.firstChild.textContent=human?'Sweater':'Scarf';
  friendOptions[4].options[2].textContent=human?'Bun':'Bow';
  $('asterAvatar').setAttribute('aria-pressed','false');
  for(const b of document.querySelectorAll('[data-avatar]'))b.setAttribute('aria-pressed','false');
  config.character=name;
  importedAvatar=false;
  $('stage').dataset.character=name;
  $('vrmFile').value='';
  save();
  if(vrm?.configure&&vrm!==inkRenderer){vrm.configure(name);return}
  vrm?.dispose();vrm=null;
  $('character').setAttribute('hidden','');
  $('waveFriend').disabled=true;
  feedback.hidden=false;feedback.textContent='Loading 3D preview…';
  $('vrmStatus').textContent='';
  try{
    const mod=await import('/assets/vendor/vrm.js');
    if(revision!==avatarEpoch)return;
    vrm=mod.createFriend($('avatarMount'),name);
    $('character').setAttribute('hidden','');
    feedback.hidden=true;
    $('waveFriend').disabled=false;
    $('vrmStatus').textContent='3D companion active.';
  }catch{
    if(revision!==avatarEpoch)return;
    $('character').innerHTML=characters.miso;
    $('character').removeAttribute('hidden');
    feedback.textContent='3D requires the bundled renderer and WebGL 2. Showing Miso in 2D. Your 3D look is preserved.';
  }
}
const portraitOptions=[...$('portraitOptions').querySelectorAll('select')];
function applyPortrait(){
  chooseCharacter('p1-'+portraitOptions.map(option=>option.value).join(''));
}
$('makePortrait').addEventListener('click',applyPortrait);
for(const option of portraitOptions)option.addEventListener('change',applyPortrait);
let inkRenderer=null;
async function selectInk(name='ink'){
  const revision=++avatarEpoch;
  importedAvatar=false;
  showPortraitControls(false);
  $('stage').dataset.character=config.character=name;
  $('vrmFile').value='';
  $('asterAvatar').setAttribute('aria-pressed','false');
  for(const b of document.querySelectorAll('[data-avatar]'))b.setAttribute('aria-pressed',String(b.dataset.avatar==='ink'));
  save();
  if(vrm&&vrm===inkRenderer){vrm.configure(name);return;}
  vrm?.dispose();
  inkRenderer=vrm=null;
  $('character').setAttribute('hidden','');
  const feedback=$('friendStatus');
  feedback.hidden=true;
  try{
    const mod=await import('/assets/vendor/vrm.js');
    if(revision!==avatarEpoch)return;
    inkRenderer=vrm=mod.createInk($('avatarMount'),name);
    $('vrmStatus').textContent='Cat look ready.';
  }catch{
    if(revision!==avatarEpoch)return;
    $('character').innerHTML=characters.miso;
    $('character').removeAttribute('hidden');
    feedback.hidden=false;
    feedback.textContent='The cat needs the 3D renderer and WebGL 2. Showing the illustrated fox for now.';
    $('vrmStatus').textContent=feedback.textContent;
  }
}
function chooseCharacter(name){
  if(name==='ink'||name.startsWith('ink-'))return selectInk(name);
  if(inkRenderer){if(vrm===inkRenderer){vrm.dispose();vrm=null;}inkRenderer=null;}
  if(name==='aster')return selectAster();
  if(name.startsWith('f1-'))return selectFriend(name);
  const human=name.startsWith('p1-');
  showPortraitControls(human);
  if(human)portraitOptions.forEach((option,index)=>option.value=name[index+3]);
  avatarEpoch++;importedAvatar=false;$('asterAvatar').setAttribute('aria-pressed','false');vrm?.dispose();vrm=null;$('character').removeAttribute('hidden');$('character').innerHTML=characters.resolve(name);$('stage').dataset.character=name;config.character=name;$('vrmFile').value='';$('vrmStatus').textContent='Bundled character active.';for(const b of document.querySelectorAll('[data-avatar]'))b.setAttribute('aria-pressed',String(b.dataset.avatar===name));save()}
for(const b of document.querySelectorAll('[data-avatar]'))b.addEventListener('click',()=>chooseCharacter(b.dataset.avatar));
$('resetAvatar').addEventListener('click',()=>chooseCharacter(config.character||'nova'));
// Draft previews live in the dialog. Only an acknowledged profile update
// changes the assistant used by Companion, Character view and the camera.
let avatarChooser;
async function openAvatarChooser(){
  const triggers=[$('openAvatarChooser'),$('studioAvatarChooser')];
  if(triggers.some(b=>b.disabled)||$('avatarChooser').open)return;
  try{
    const {setupAvatarChooser}=await import('./avatar-chooser.js');
    avatarChooser??=setupAvatarChooser({
      reduced:()=>motionPreference.matches||$('reduceMotion').checked,
      onSave:saveAvatarChoice
    });
    if(!$('avatarChooser').open)avatarChooser.open(activeAgent,config.character,importedAvatar,$('avatarName').textContent);
  }catch{error('Could not open the character chooser. Reload and try again.')}
}
for(const id of ['openAvatarChooser','studioAvatarChooser'])$(id).addEventListener('click',openAvatarChooser);

async function saveAvatarChoice(agent,avatar){
  if(!token||profileBusy||documentBusy||memoryBusy||privacyBusy||agent!==activeAgent)
    throw Error('The profile is busy. Close the chooser and try again.');
  if(!canChangeModel())throw Error('Finish the conversation, meeting or model setup before saving.');
  profileBusy=true;
  try{
    // The profile endpoint takes the entire identity. Use the latest saved
    // values so a look change does not commit pending edits in Studio.
    const stored=(await libraryRequest('')).find(p=>p.id===agent);
    if(!stored||agent!==activeAgent)throw Error('Profile changed. Reopen the chooser.');
    const {name,personality,accent}=stored;
    const saved=await libraryRequest('/'+agent,'PUT',{name,personality,accent,avatar});
    profiles=profiles.map(p=>p.id===agent?saved:p);
    if(agent!==activeAgent)return;
    await chooseCharacter(saved.avatar);
    profileMessage('Character saved. Other profile edits stay in Studio.');
  }finally{profileBusy=false}
}
// Prevent the first profile response from overwriting a portrait edited during startup.
$('chooseInk').disabled=$('makePortrait').disabled=$('makeFriend').disabled=true;
for(const option of [...portraitOptions,...friendOptions])option.disabled=true;
let daily;
async function showModelStartup(){
  const indicator=document.querySelector('#stage .stage-top span');
  if(!indicator)return;
  indicator.setAttribute('role','status');
  indicator.textContent='Loading local model…';
  try{
    for(let attempt=0;attempt<150;attempt++){
      const response=await fetch('/api/model-status',{headers:headers(),cache:'no-store'});
      if(!response.ok)break;
      const {state,verification}=await response.json();
      indicator.textContent=Number.isInteger(verification)?'Checking model · '+verification+'%':'Loading local model…';
      if(state==='ready'){
        indicator.textContent='Local model ready';
        setTimeout(()=>{
          indicator.removeAttribute('role');
          indicator.textContent='On this device';
        },3000);
        return;
      }
      if(state==='off'){indicator.textContent='Preload unavailable · loads on request';return;}
      await new Promise(resolve=>setTimeout(resolve,1500));
    }
  }catch{}
  indicator.textContent='Model status unavailable';
}
init().then(()=>{
  if(session?.resident_model)void showModelStartup();
  if(session?.starter){
    bundledEngine.model=session.included_model||bundledEngine.model;
    $('provider').add(new Option('Included · '+bundledEngine.model,'bundled'));
    if(!hadLegacyConfig||hadStarter)setEngine(bundledEngine);
  }else if(hadStarter)setEngine(defaultEngine);
  if(session?.studio_voice){
    $('voiceProvider').add(new Option('Studio · on this device','studio'),0);
    if(!preferredVoice||preferredVoice==='studio')$('voiceProvider').value='studio';
    $('voiceStatus').textContent='Studio voice is ready on this device. '+$('voiceStatus').textContent;
  }else if(preferredVoice==='studio'||!$('voiceProvider').value){
    $('voiceProvider').value='system';
    $('voiceStatus').textContent='Studio is unavailable in this build. System voice selected. '+$('voiceStatus').textContent;
    save();
  }
  if(!session?.transcription_installed){
    $('mic').hidden=$('voiceMode').hidden=true;

  }
  if(session?.kitten_voices?.length){
    $('voiceProvider').add(new Option('Kitten Nano · on this device','kitten'));
    if(preferredVoice==='kitten')$('voiceProvider').value='kitten';
  }
  defaultVoiceList(preferredId);
  const profileReady=loadProfiles();
  if(session?.daily)Promise.all([profileReady, import('./daily.js')]).then(([,module])=>{
    daily=module.setupDay({request:libraryRequest, speak:speakPreview, ready:()=>state==='idle'&&!handsFree&&!privacyBusy,
      voice:()=>voiceReady(voiceOptions())});
    daily.switchTo(activeAgent);
  }).catch(()=>error('Could not load the task list. Reload the app to retry.'));
  refreshMeeting();
  meetingPoll=setInterval(refreshMeeting,2500);
  profileReady.finally(()=>{
    // Render the stored identity first. A config-only fallback is for
    // unavailable profiles, never a temporary character during startup.
    if(!avatarEpoch)chooseCharacter(presentationFrame({character:config.character}).character);
    profileLoaded=true;
    if($('introduce'))$('introduce').disabled=false;
    $('voiceSetup').disabled=state!=='idle'||handsFree;
    $('studioCustomize').disabled=false;
    $('openAvatarChooser').disabled=$('studioAvatarChooser').disabled=false;
    $('chooseInk').disabled=$('makePortrait').disabled=$('makeFriend').disabled=false;
    for(const option of [...portraitOptions,...friendOptions])option.disabled=false;
  });
});

let meetingJoinPending=null;
let meetingBusy=false, meetingState='idle', meetingPoll=null, meetingEpoch=0, meetingRefresh=0, meetingMuted=false, leaveUnconfirmed=false;
let assistCursor=null, assistBusy=false, assistRevision=0;
let transcriptBusy=false,transcriptRevision=0,transcriptExcerpt='';
function clearTranscript(){clearBrief();transcriptRevision++;transcriptExcerpt='';$('liveTranscript').checked=false;$('meetingTranscript').textContent='No transcript loaded.';$('transcriptStatus').textContent='';$('downloadTranscript').disabled=true;clearParticipants();}
function clearParticipants(){$('participantsList').replaceChildren();$('participantsList').hidden=true;$('participantsStatus').textContent='No participant list loaded.';}
function showTranscript(text){transcriptExcerpt=typeof text==='string'?text:'';const view=$('meetingTranscript');if(view.textContent!==transcriptExcerpt)view.textContent=transcriptExcerpt||'No speech transcribed yet.';$('downloadTranscript').disabled=!transcriptExcerpt;$('transcriptStatus').textContent='Updated '+new Date().toLocaleTimeString();}
async function pollTranscript(){if(transcriptBusy||assistBusy||meetingBusy||meetingState!=='connected'||!$('liveTranscript').checked||$('meetings').hidden||document.hidden)return;const run=meetingEpoch,revision=transcriptRevision;transcriptBusy=true;try{const d=await requestMeeting('transcript');if(run===meetingEpoch&&revision===transcriptRevision&&$('liveTranscript').checked)showTranscript(d.text);}catch(e){if(run===meetingEpoch&&revision===transcriptRevision){$('liveTranscript').checked=false;$('transcriptStatus').textContent='Automatic refresh stopped: '+e.message;}}finally{transcriptBusy=false;if(run===meetingEpoch&&revision===transcriptRevision)void pollAssist();}}
$('liveTranscript').addEventListener('change',()=>{transcriptRevision++;if($('liveTranscript').checked)void pollTranscript();else $('transcriptStatus').textContent='Automatic refresh paused.';});
$('downloadTranscript').addEventListener('click',()=>{if(!transcriptExcerpt||!confirm('Download this recent transcript excerpt? The text file is not encrypted. Keep it private and respect participant permission.'))return;const url=URL.createObjectURL(new Blob([transcriptExcerpt+'\n'],{type:'text/plain;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download='OpenPresence-recent-transcript.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
function resetAssist(){assistRevision++;assistCursor=null;$('meetingAssist').checked=false;$('assistStatus').textContent='Off. Drafts never speak automatically or include private documents.';}
$('meetingAssist').addEventListener('change',()=>{assistRevision++;assistCursor=null;$('assistStatus').textContent=$('meetingAssist').checked?'Watching for new questions addressed directly to the agent.':'Off. Drafts never speak automatically or include private documents.';});
async function pollAssist(){if(!$('meetingAssist').checked||assistBusy||meetingBusy||meetingState!=='connected')return;if($('meetingReply').value.trim()){assistCursor=null;return;}const run=meetingEpoch, revision=assistRevision;const endpoint=$('endpoint').value;const model=$('model').value;const provider=$('provider').value;assistBusy=true;try{const d=await requestMeeting('assist','POST',{cursor:assistCursor,endpoint,model,provider});if(run!==meetingEpoch||revision!==assistRevision||!$('meetingAssist').checked)return;assistCursor=d.cursor;if(d.text&&!$('meetingReply').value.trim()&&!meetingBusy){$('meetingQuestion').value=d.question;$('meetingReply').value=d.text;$('meetingSources').textContent='Local draft from meeting transcript only.';$('assistStatus').textContent='Draft ready. Review before speaking or sending.';}}catch(e){if(run===meetingEpoch&&revision===assistRevision){resetAssist();$('assistStatus').textContent='Drafting stopped: '+e.message;}}finally{assistBusy=false;}}

let meetingController=null;
window.addEventListener('pagehide',()=>{
  if(!meetingController)return;
  const auth={...headers(),'x-op-controller':meetingController};
  meetingController=null;
  void fetch('/api/meetings/leave',{method:'POST',headers:auth,keepalive:true}).catch(()=>{});
});
async function requestMeeting(path,method='GET',body){
  const auth=headers();
  if(path==='status'&&meetingController)auth['x-op-controller']=meetingController;
  const r=await fetch('/api/meetings/'+path,{method,headers:auth,...(body?{body:JSON.stringify(body)}:{})});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Meeting request failed.');return data}
function meetingError(message){$('meetingError').textContent=message||'';$('meetingError').hidden=!message}
let visibilityId=null, meetingMic=null;
function canDictate(){
  return document.body.dataset.view==='meetings' && meetingState==='connected' &&
    $('meetingConsent').checked && state==='idle' && !handsFree && !meetingBusy && !assistBusy && !$('meetingAssist').checked;
}
function refreshAdmission(){
  const button=$('confirmVisibility');
  button.hidden=meetingState!=='confirming'||!visibilityId;
  button.disabled=button.hidden||!$('meetingConsent').checked||meetingBusy;
  if(session?.transcription_installed && !meetingMic && $('meetingDictate').hidden){
    $('meetingDictate').hidden=false;
    import('./meeting-mic.js').then(({createMeetingMic})=>{
      $('meetingVoiceAsk').hidden=$('meetingVoiceHint').hidden=false;
      meetingMic=createMeetingMic({button:$('meetingDictate'),field:$('meetingQuestion'),
        directButton:$('meetingVoiceAsk'),
        onVoiceQuestion:()=>{
          if(!canDictate())return;
          if($('meetingReply').value.trim()){
            $('meetingDictation').textContent='Question captured. Review your existing reply before drafting again.';
            return;
          }
          $('partnerDraft').click();
        },
        status:$('meetingDictation'),headers,constraints:microphoneConstraints,allowed:canDictate});
    }).catch(()=>{$('meetingDictate').hidden=true;});
  }
  meetingMic?.refresh();
}
$('confirmVisibility').onclick=()=>meetingAction(async()=>{
  if(meetingState!=='confirming'||!visibilityId||!$('meetingConsent').checked)return;
  await requestMeeting('confirm-visible','POST',{visibility_id:visibilityId,consent:true});
});
for(const link of document.querySelectorAll('[data-page]'))link.addEventListener('click',()=>meetingMic?.refresh());
function meetingControls(){refreshAdmission();const active=['connected','speaking'].includes(meetingState)&&$('meetingConsent').checked;for(const id of ['meetingUrl','meetingPasscode'])$(id).disabled=!['idle','error'].includes(meetingState)||meetingBusy;$('meetingPreflight').disabled=!token||meetingBusy||leaveUnconfirmed||!['idle','error'].includes(meetingState);$('joinMeeting').disabled=benchmarkBusy||modelPullController!==null||meetingBusy||leaveUnconfirmed||!token||!['idle','error'].includes(meetingState)||!$('meetingConsent').checked||!$('meetingUrl').value.trim();$('leaveMeeting').disabled=!token||['idle','error'].includes(meetingState);for(const id of ['partnerDraft','draftMeeting','speakMeeting','readTranscript','readParticipants','muteMeeting','sendMeetingChat'])$(id).disabled=!active||meetingBusy;$('speakMeeting').disabled=!active||meetingBusy||meetingMuted;$('generateBrief').disabled=!active||meetingState!=='connected'||meetingBusy;$('downloadBrief').disabled=!active||$('briefResult').hidden||!$('briefText').value.trim();$('meetingAssist').disabled=!active;$('liveTranscript').disabled=!active;$('downloadTranscript').disabled=!active||!transcriptExcerpt;$('delegatePair').disabled=!active||meetingState!=='connected'||delegateBusy;$('delegateRevoke').disabled=!active||delegateBusy||!delegatePaired;$('muteMeeting').setAttribute('aria-pressed',String(meetingMuted));$('muteMeeting').textContent=meetingMuted?'Unmute agent':'Mute agent';}
function clearMeetingInputs(){
  meetingMic?.cancel();
  $('meetingQuestion').value='';
  $('meetingDictation').textContent='';
  $('meetingKnowledge').checked=false;
  $('partnerFacts').value='';
  $('meetingReply').value='';
  $('meetingSources').textContent='';
}
async function refreshMeeting(){if(!token||meetingJoinPending)return;const revision=++meetingRefresh, run=meetingEpoch;try{const m=await requestMeeting('status');if(revision!==meetingRefresh||run!==meetingEpoch)return;if(['idle','error'].includes(m.state)&&meetingState!==m.state){
  $('meetingConsent').checked=false;
  if(!['idle','error'].includes(meetingState)){
    clearBrief();resetAssist();$('meetingReply').value='';$('meetingSources').textContent='';
    $('meetingActionStatus').textContent='';$('meetingPasscode').value='';
  }
}if(meetingState!==m.state&&['idle','error'].includes(m.state))clearMeetingInputs();
meetingState=m.state;
if(['idle','error'].includes(meetingState))meetingController=null;
visibilityId=m.state==='confirming'?m.visibility_id:null;
$('confirmVisibility').textContent='I can see '+(m.expected_name||'the AI')+' in the call';
meetingMuted=!!m.muted;leaveUnconfirmed=!!m.leave_unconfirmed;$('meetingStatus').textContent=m.error||`${m.client_mode==='builtin-http'?'Built-in meeting client':m.client_installed?'Meeting client ready':'Meeting client unavailable'} · ${m.provider?m.provider+' · ':''}${m.state==='connected'?'engine reports joined':m.state==='waiting'?'Waiting for the host to admit the AI…':m.state==='confirming'?'Verify the AI name in the participant list. Leave if you cannot see it.':m.state}`;meetingControls();if(m.state==='connected'){void pollTranscript();if(!transcriptBusy)void pollAssist();}if(['connected','speaking'].includes(m.state))void refreshDelegation();else{clearDelegationView();if(['idle','error'].includes(m.state))clearTranscript();}}catch(e){meetingError(e.message)}}
async function meetingAction(fn){if(meetingBusy||privacyBusy)return;const run=meetingEpoch;meetingBusy=true;meetingControls();meetingError('');try{await fn(()=>run===meetingEpoch)}catch(e){if(run===meetingEpoch)meetingError(e.message)}finally{meetingBusy=false;await refreshMeeting();meetingControls()}}
$('meetingUrl').addEventListener('input',()=>{$('meetingConsent').checked=false;meetingControls()});
$('meetingConsent').addEventListener('change',()=>{
  meetingControls();
  if(!$('meetingConsent').checked&&!['idle','error'].includes(meetingState))void leaveMeeting();
});
$('joinMeeting').addEventListener('click',()=>meetingAction(async current=>{if(benchmarkBusy||modelPullController)throw Error('Finish the local model test or download first.');if(state!=='idle'||handsFree)stop();meetingRefresh++;meetingState='connecting';meetingControls();meetingJoinPending=requestMeeting('join','POST',{url:$('meetingUrl').value.trim(),name:$('name').value||'Nova',consent:$('meetingConsent').checked,passcode:$('meetingPasscode').value||null});try{meetingController=(await meetingJoinPending).controller_id}finally{meetingJoinPending=null}if(!current())return;resetAssist();$('meetingPasscode').value='';$('meetingActionStatus').textContent='';$('meetingReply').value='';$('meetingSources').textContent='';clearTranscript();clearDelegationView()}));
async function leaveMeeting(){clearMeetingInputs();meetingEpoch++;clearBrief();resetAssist();$('meetingConsent').checked=false;meetingState='disconnecting';meetingControls();try{if(meetingJoinPending)await meetingJoinPending.catch(()=>{});await requestMeeting('leave','POST');clearTranscript();$('meetingReply').value='';$('meetingSources').textContent='';$('meetingActionStatus').textContent='';$('meetingPasscode').value='';clearDelegationView()}catch(e){meetingError(e.message)}finally{await refreshMeeting()}}
$('leaveMeeting').addEventListener('click',leaveMeeting);
$('readTranscript').addEventListener('click',()=>meetingAction(async current=>{const revision=++transcriptRevision;const d=await requestMeeting('transcript');if(current()&&revision===transcriptRevision)showTranscript(d.text)}));
$('readParticipants').addEventListener('click',()=>meetingAction(async current=>{const d=await requestMeeting('participants');if(!current())return;if(!Array.isArray(d.names)||d.names.some(name=>typeof name!=='string'))throw Error('Unexpected participant list.');const list=$('participantsList');list.replaceChildren(...d.names.map(name=>{const li=document.createElement('li');li.textContent=name;return li}));list.hidden=!d.names.length;$('participantsStatus').textContent=d.names.length?`${d.names.length} reported participants. Refresh for current information.`:'The engine reported no participants.';}));
function clearBrief(){$('briefResult').hidden=true;$('briefText').value='';$('briefEvidence').textContent='';$('briefStatus').textContent='';$('downloadBrief').disabled=true;}
$('briefText').addEventListener('input',meetingControls);
$('generateBrief').addEventListener('click',()=>meetingAction(async current=>{
  const endpoint=$('endpoint').value,provider=$('provider').value,model=$('model').value;
  if(!['127.0.0.1','localhost','[::1]'].includes(new URL(endpoint).hostname))throw Error('Select a trusted local model for meeting briefs.');
  if(!confirm('Generate a private draft from the recent meeting transcript using this local inference endpoint? Confirm participant permission.'))return;
  if(!$('briefResult').hidden&&$('briefText').value.trim()&&!confirm('Replace your current notes with a new draft? Download them first to keep a copy.'))return;
  clearBrief();$('briefStatus').textContent='Drafting from the recent transcript…';
  try{const d=await requestMeeting('brief','POST',{endpoint,provider,model,consent:true});if(!current()||!['connected','speaking'].includes(meetingState))return;if(typeof d.text!=='string'||typeof d.transcript!=='string')throw Error('Unexpected brief response.');$('briefText').value=d.text;$('briefEvidence').textContent=d.transcript.split('\n').map((line,i)=>`[${i+1}] ${line}`).join('\n');$('briefResult').hidden=false;$('briefStatus').textContent='Draft ready. Check each claim against the excerpt before downloading.';}
  catch(e){if(current())$('briefStatus').textContent=e.message;throw e;}
}));
$('downloadBrief').addEventListener('click',()=>{const text=$('briefText').value.trim();if($('briefResult').hidden||!text||!confirm('Download these reviewed notes as an unencrypted text file? Keep them private and respect participant permission.'))return;const url=URL.createObjectURL(new Blob(['Meeting notes — reviewed AI draft from a recent excerpt\n\n'+text+'\n'],{type:'text/plain;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download='OpenPresence-meeting-notes.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('draftMeeting').addEventListener('click',()=>meetingAction(async current=>{const question=$('meetingQuestion').value.trim();if(!question)throw Error('Enter a question first.');const external=!['127.0.0.1','localhost','[::1]'].includes(new URL($('endpoint').value).hostname);if(external&&!confirm('Send meeting transcript to the configured external model?'))return;const useKnowledge=$('meetingKnowledge').checked;if(external&&useKnowledge&&!confirm('Also send relevant private knowledge excerpts to this external model?'))return;const d=await requestMeeting('draft','POST',{question,allow_external_transcript:external,agent_id:activeAgent,use_knowledge:useKnowledge,knowledge_mode:$('knowledgeMode').value,allow_external_knowledge:external&&useKnowledge,provider:$('provider').value,endpoint:$('endpoint').value,model:$('model').value,key:credential(),messages:[{role:'user',content:question}]});if(!current())return;$('meetingReply').value=d.text;$('meetingSources').textContent=d.sources?.length?'Private references used: '+d.sources.map(x=>x.title).join(', ')+'. Review before speaking.':''}));
$('speakMeeting').addEventListener('click',()=>meetingAction(async current=>{const text=$('meetingReply').value.trim();if(!text)throw Error('Review or enter a reply first.');const result=await requestMeeting('speak','POST',{text});if(current()){if(result.interrupted){$('meetingActionStatus').textContent='Speech was interrupted. Review the reply before speaking again.'}else{$('meetingReply').value='';$('meetingActionStatus').textContent='Speech command completed. Check the meeting to confirm.'}}}));

// Local setup: observation first, no automatic installation or provider change.
let lastSetup=null;
function formatGiB(mib){return Number.isFinite(mib)&&mib>=0?(mib/1024).toFixed(1)+' GiB':'Not detected';}
function canChangeModel(){return state==='idle'&&!handsFree&&!meetingBusy&&!leaveUnconfirmed&&['idle','error'].includes(meetingState)&&!benchmarkBusy&&!modelPullController;}
function chooseLocalModel(model){if(!canChangeModel())throw Error('Finish the conversation, meeting or download first.');$('provider').value='ollama';$('endpoint').value='http://127.0.0.1:11434';$('model').value=model;save();}
function renderSetup(d){
  if(!Array.isArray(d.gpus)||!Array.isArray(d.models)||typeof d.ollama_running!=='boolean')throw Error('Unexpected system check result.');
  lastSetup=d;
  $('setupCPU').textContent=Number.isInteger(d.cpu_threads)&&d.cpu_threads>0?d.cpu_threads+' logical CPUs':'Not detected';
  $('setupRAM').textContent=formatGiB(d.ram_mib);
  $('setupDisk').textContent=Number.isFinite(d.data_disk_free_mib)?formatGiB(d.data_disk_free_mib)+' free':'Not detected';
  $('setupGPU').textContent=d.gpus.map(g=>g.name+' · '+formatGiB(g.vram_mib)).join(', ')||'Not detected';
  $('setupRuntime').textContent=d.ollama_running?'Ollama responded on this computer.':'Start or install Ollama, then run the check again.';
  $('setupInstall').hidden=d.ollama_running;
  const suggested=['qwen3:4b','qwen3:1.7b'].includes(d.recommended_model)?d.recommended_model:null;
  $('setupModelHint').textContent=suggested?`${suggested} is a conservative starting suggestion, not a performance guarantee. ${d.models.includes(suggested)?'Already installed.':'Not installed.'} The data-volume figure may differ from Ollama’s model drive.`:'Choose a compatible model manually.';
  $('setupRecommended').disabled=!d.ollama_running||!suggested;
  $('setupRecommended').textContent=d.models.includes(suggested)?'Use '+suggested:'Prepare model download';
  $('setupVoice').textContent=`System voice ${session?.speech?'available':'not detected'}. Microphone transcription ${session?.transcription_installed?'dependency installed; model untested':'requires optional faster-whisper setup'}.`;
  $('setupReport').hidden=false;
  $('setupActionStatus').textContent='';
  const list=$('availableModels');list.replaceChildren(new Option('Choose an installed Ollama model',''));for(const m of d.models)if(typeof m==='string')list.append(new Option(m,m));list.hidden=!d.models.length;
}
setupCharacterVoice({
  headers,
  current:()=>{
    const agent=profiles.find(p=>p.id===activeAgent);
    if(!agent||profileBusy||!token||state!=='idle'||handsFree||privacyBusy||importedAvatar){
      const message=importedAvatar?'Choose a bundled character to edit its personality.':'Finish the current task before editing a character.';
      error(message);$('studioFeedback').textContent=message;
      return null;
    }
    return {agent:activeAgent,key:characterKey(config.character),name:$('name').value||agent.name,
            voice:defaultVoice(),custom:activeCharacter(),session};
  },
  preview:speakPreview,stop,
  restoreStage:()=>moveCharacterStage(document.body.dataset.view),
  commit:async({agent,key},data)=>{
    if(agent!==activeAgent||characterKey(config.character)!==key||profileBusy||privacyBusy||!canChangeModel()){
      throw Error('Finish other tasks, then reopen this character to save.');
    }
    profileBusy=true;
    try{
      const settings=await libraryRequest('/'+agent+'/characters/'+key,data?'PUT':'DELETE',data);
      profiles=profiles.map(p=>p.id===agent?{...p,character_settings:settings}:p);
      prepareDesign(data?.voice);
      save();
      profileMessage(data?'Character voice and personality saved.':'Character uses agent defaults.');
    }finally{profileBusy=false}
  }
});
$('openSetup').addEventListener('click',()=>{document.querySelector('[data-page=engine]').click();$('diagnose').focus();$('diagnose').click();});
$('diagnose').addEventListener('click',async()=>{const el=$('diagnose');if(!token)return;el.disabled=true;lastSetup=null;$('setupReport').hidden=true;$('availableModels').hidden=true;$('diagnosticText').textContent='Checking local hardware and runtimes…';try{const r=await fetch('/api/diagnostics',{headers:headers()});if(!r.ok)throw Error('Could not check local capabilities');const d=await r.json();renderSetup(d);$('diagnosticText').textContent=`${d.os} · Optional VRM ${d.vrm_renderer?'installed':'not installed'} · Meeting client ${d.meeting_client_mode||'available'}. ${d.model_work?.busy?'AI engine is busy with another request.':'AI engine is available for app requests.'} No external services contacted.`;}catch(e){lastSetup=null;$('setupReport').hidden=true;$('diagnosticText').textContent=e.message}finally{el.disabled=false}});
$('setupRecommended').addEventListener('click',()=>{const d=lastSetup;if(!d?.ollama_running)return;try{if(!canChangeModel())throw Error('Finish the conversation, meeting or download first.');const model=d.recommended_model;if(!['qwen3:4b','qwen3:1.7b'].includes(model))throw Error('Unsupported recommendation.');if(d.models.includes(model)){chooseLocalModel(model);$('setupActionStatus').textContent='Selected '+model+'. Run the local inference test below.';}else{$('downloadModel').value=model;document.querySelector('.model-setup').open=true;$('pullModel').focus();$('setupActionStatus').textContent='Ready for your download approval. Nothing has been downloaded yet.';}}catch(e){$('setupActionStatus').textContent=e.message;}});
$('availableModels').addEventListener('change',()=>{const model=$('availableModels').value;if(!model)return;try{chooseLocalModel(model);$('setupActionStatus').textContent='Selected '+model+'. Run the local inference test below.';}catch(e){$('setupActionStatus').textContent=e.message;$('availableModels').value='';}});

// Synthetic local model check, no private prompt or credentials.
let benchmarkBusy=false;
$('benchmarkModel').addEventListener('click',async()=>{
  if(benchmarkBusy||!token)return;
  const status=$('benchmarkStatus'),result=$('benchmarkResult');
  if(state!=='idle'||handsFree||!['idle','error'].includes(meetingState)||leaveUnconfirmed||modelPullController){status.textContent='Finish the conversation, model download or meeting first.';return;}
  const endpoint=$('endpoint').value.trim(),model=$('model').value.trim(),provider=$('provider').value;
  try{if(!['localhost','127.0.0.1','[::1]'].includes(new URL(endpoint).hostname))throw Error('This test runs on local endpoints only.');}catch(e){status.textContent=e.message;return;}
  if(!confirm(`Run a synthetic test on ${model}? It may load the model and use CPU or GPU resources.`))return;
  benchmarkBusy=true;meetingControls();$('benchmarkModel').disabled=true;result.hidden=true;status.textContent='Waiting for the local model…';
  try{const r=await fetch('/api/models/benchmark',{method:'POST',headers:headers(),body:JSON.stringify({provider,endpoint,model,consent:true})});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Local inference test failed.');if(!['first_text_ms','total_ms','characters_per_second'].every(k=>Number.isFinite(d[k])&&d[k]>=0))throw Error('Invalid benchmark result.');$('benchmarkFirst').textContent=(d.first_text_ms/1000).toFixed(2)+' s';$('benchmarkTotal').textContent=(d.total_ms/1000).toFixed(2)+' s';$('benchmarkRate').textContent=String(d.characters_per_second);result.hidden=false;status.textContent=`${d.model} · ${d.characters} response characters. One run, including loading and streaming; not tokens per second.`;}
  catch(e){status.textContent=e.message;}
  finally{benchmarkBusy=false;$('benchmarkModel').disabled=false;meetingControls();}
});

// Explicit local model onboarding. Progress is for the current layer, not a fake total.
let modelPullController=null;
$('pullModel').addEventListener('click',async()=>{
  if(modelPullController||benchmarkBusy||!token)return;
  if(state!=='idle'||!['idle','error'].includes(meetingState)){ $('pullStatus').textContent='Finish the conversation or leave the meeting before downloading a model.';return; }
  const model=$('downloadModel').value;
  if(!confirm(`Download ${model} through your local Ollama installation? This uses internet bandwidth and disk space.`))return;
  const job=new AbortController();modelPullController=job;meetingControls();
  const progress=$('pullProgress'),status=$('pullStatus');
  $('pullModel').disabled=true;$('downloadModel').disabled=true;$('cancelPull').disabled=false;
  progress.hidden=false;progress.removeAttribute('value');status.textContent='Contacting local Ollama…';
  let completed=false;
  try{
    const response=await fetch('/api/models/pull',{method:'POST',headers:headers(),body:JSON.stringify({model,consent:true}),signal:job.signal});
    if(!response.ok)throw Error('Download request failed. Check the local runtime.');
    const reader=response.body.getReader(),decoder=new TextDecoder();let pending='';
    const handle=line=>{
      if(!line.trim())return;
      const event=JSON.parse(line);
      if(event.error)throw Error(event.error);
      if(event.done){completed=true;progress.value=100;return;}
      if(event.status)status.textContent=event.status;
      if(Number.isFinite(event.total)&&event.total>0&&Number.isFinite(event.completed)){
        progress.value=Math.max(0,Math.min(100,100*event.completed/event.total));
        status.textContent=`Downloading current layer: ${Math.floor(progress.value)}%`;
      }else progress.removeAttribute('value');
    };
    while(true){const {value,done}=await reader.read();if(done)break;if(job.signal.aborted)return;pending+=decoder.decode(value,{stream:true});const lines=pending.split('\n');pending=lines.pop();for(const line of lines)handle(line);}
    pending+=decoder.decode();if(pending.trim())handle(pending);
    if(job.signal.aborted)return;
    if(!completed)throw Error('Download was not confirmed. Check installed models.');
    status.textContent=`${model} downloaded. Select it from installed models or enable semantic search in AI engine settings.`;
    $('diagnose').click();
  }catch(e){if(!job.signal.aborted)status.textContent=e.message;}
  finally{if(modelPullController===job){modelPullController=null;meetingControls();$('pullModel').disabled=false;$('downloadModel').disabled=false;$('cancelPull').disabled=true;if(!completed)progress.hidden=true;}}
});
$('cancelPull').addEventListener('click',()=>{
  if(!modelPullController)return;
  modelPullController.abort();$('pullStatus').textContent='Stopped tracking. Ollama may continue downloading in the background; check installed models before retrying.';
});


// Local profiles and per-agent knowledge. No credentials or transcripts are stored here.
async function libraryRequest(path,method='GET',body){const r=await fetch('/api/agents'+path,{method,headers:headers(),...(body?{body:JSON.stringify(body)}:{})});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Library request failed.');return data}
function profileFields(){return {name:$('name').value.trim()||'Nova',personality:$('personality').value,avatar:presentationFrame({character:config.character}).character,accent:$('accent').value}}
function profileMessage(t){$('profileStatus').textContent=t}
function knowledgeMessage(t){$('knowledgeStatus').textContent=t}
let indexRequest=0;
async function refreshSemanticIndex(){
  if(!token)return;
  const agent=activeAgent,request=++indexRequest;
  try{
    const d=await libraryRequest('/'+agent+'/semantic-index');
    if(agent!==activeAgent||request!==indexRequest)return;
    if(!Number.isInteger(d.cached_passages)||!Number.isInteger(d.total_passages))throw Error('Index status unavailable.');
    $('indexStatus').textContent=d.total_passages>d.limit?`Library has ${d.total_passages} passages; semantic search supports up to ${d.limit}. Use keyword search or split the library.`:`${d.cached_passages} of ${d.total_passages} document passages cached. Model compatibility is checked on the next search.`;
    $('clearIndex').disabled=!d.cached_passages;
  }catch(e){if(agent===activeAgent&&request===indexRequest){$('indexStatus').textContent='Index status unavailable. Refresh to retry.';$('clearIndex').disabled=true;}}
}
$('refreshIndex').addEventListener('click',refreshSemanticIndex);
$('clearIndex').addEventListener('click',()=>documentAction(async()=>{
  if(!confirm('Clear this agent’s cached document vectors? The original documents will stay in the library.'))return;
  await libraryRequest('/'+activeAgent+'/semantic-index','DELETE');await refreshSemanticIndex();knowledgeMessage('Cached vectors cleared.');
}));

// Backups are encrypted on the local backend. Passwords never enter config or storage.
let privacyBusy=false,privacyLoaded=false,privacyRevision=0;
const privacyButtons=['saveRetention','exportBackup','restoreBackup','eraseAgentData'];
function privacyControls(){for(const id of privacyButtons)$(id).disabled=privacyBusy||!privacyLoaded;}
function privacyMessage(text){$('privacyStatus').textContent=text;}
async function loadPrivacy(){
  if(!token||!$('privacyPanel').open)return;
  const agent=activeAgent,revision=++privacyRevision;privacyLoaded=false;privacyControls();
  try{const p=await libraryRequest('/'+agent+'/privacy');if(agent!==activeAgent||revision!==privacyRevision)return;if(![0,7,30,90].includes(p.chat_retention_days))throw Error('Privacy policy unavailable.');$('chatRetention').value=String(p.chat_retention_days);privacyLoaded=true;privacyMessage('');}
  catch(e){if(revision===privacyRevision)privacyMessage(e.message);}
  finally{if(revision===privacyRevision)privacyControls();}
}
$('privacyPanel').addEventListener('toggle',()=>{if($('privacyPanel').open)void loadPrivacy();else{$('backupPassword').value='';$('restoreFile').value='';privacyLoaded=false;privacyRevision++;privacyControls();}});
async function privacyAction(fn){
  if(privacyBusy||!privacyLoaded||profileBusy||memoryBusy||documentBusy||!token)return;
  if(!canChangeModel()){privacyMessage('Finish the conversation, meeting, model test or download first.');return;}
  privacyBusy=true;privacyControls();const agent=activeAgent;
  try{await fn(agent);}catch(e){privacyMessage(e.message||'Local privacy operation failed.');}
  finally{privacyBusy=false;privacyControls();}
}
function takeBackupPassword(){const value=$('backupPassword').value;$('backupPassword').value='';if(value.length<12||value.length>256)throw Error('Use a backup password of 12–256 characters.');return value;}
$('saveRetention').addEventListener('click',()=>privacyAction(async agent=>{
  const days=Number($('chatRetention').value);if(days&&!confirm('Apply this policy? Older saved chats for this agent may be deleted immediately.'))return;
  await libraryRequest('/'+agent+'/privacy','PUT',{chat_retention_days:days});privacyMessage('Retention policy saved.');
}));
$('exportBackup').addEventListener('click',()=>privacyAction(async agent=>{
  const password=takeBackupPassword();privacyMessage('Encrypting the backup locally…');
  const r=await fetch('/api/agents/'+agent+'/backup',{method:'POST',headers:headers(),body:JSON.stringify({password})});
  if(!r.ok){const data=await r.json();throw Error(typeof data.detail==='string'?data.detail:'Backup failed.');}
  const blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='OpenPresence-'+agent.slice(0,12)+'.opbackup';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);privacyMessage('Encrypted backup prepared for download. Keep its password separately.');
}));
$('restoreBackup').addEventListener('click',()=>privacyAction(async()=>{
  const f=$('restoreFile').files[0];if(!f||f.size>32*1024*1024)throw Error('Choose an OpenPresence backup under 32 MB.');
  const password=takeBackupPassword(),data=new FormData();data.append('backup',f);data.append('password',password);privacyMessage('Opening backup locally…');
  const r=await fetch('/api/agents/restore',{method:'POST',headers:{'x-op-token':token},body:data});const p=await r.json();if(!r.ok)throw Error(typeof p.detail==='string'?p.detail:'Restore failed.');
  profiles.push(p);applyProfile(p);await loadDocuments();await loadPrivacy();privacyMessage('Backup restored as a new agent. Your previous agents are unchanged.');
}));
$('eraseAgentData').addEventListener('click',()=>privacyAction(async agent=>{
  if(!confirm('Permanently remove this agent’s tasks, memories, saved chat, documents and cached vectors? This does not erase exported copies.'))return;
  await libraryRequest('/'+agent+'/erase','POST',{confirm:true});daily?.switchTo(agent);$('prompt').value='';stop();history=[];resetContextNotice();restoredHistory=false;$('messages').replaceChildren();addMessage('assistant','Ready when you are.');$('documentTitle').value='';$('documentBody').value='';$('knowledgeFile').value='';await loadDocuments();$('memoryStatus').textContent='';privacyMessage('Saved data erased. The agent profile remains.');
}));

function renderProfiles(){const select=$('profileSelect');select.replaceChildren();for(const p of profiles)select.add(new Option(p.name,p.id));select.value=activeAgent;$('deleteProfile').disabled=activeAgent==='default';$('libraryAgent').textContent=profiles.find(p=>p.id===activeAgent)?.name||$('name').value}
async function loadProfiles(){if(!token)return;try{const data=await libraryRequest('');if(!Array.isArray(data))throw Error('Local profiles unavailable.');profiles=data;let remembered=null;try{remembered=localStorage.getItem('op.agent')}catch{}activeAgent=profiles.some(p=>p.id===remembered)?remembered:'default';if(!remembered&&hadLegacyConfig){const current=profileFields();if(profiles.length===1&&profiles[0].name==='Nova')profiles[0]=await libraryRequest('/default','PUT',current)}renderProfiles();const p=profiles.find(p=>p.id===activeAgent);if(p)applyProfile(p,false);profileMessage('Saved locally on this computer.');await loadDocuments()}catch(e){profileMessage(e.message)}}
function applyAgentVoice(p,reset){
  // Preserve an older installation's active default voice once, until explicitly saved.
  const v=p.voice_settings||((!reset&&p.id==='default')?{...defaultVoice(),speak:$('speak').checked}:{voice_provider:session?.studio_voice?'studio':'system',voice:'af_heart',rate:165,speak:true});
  if(v.voice_provider==='studio'&&!session?.studio_voice&&!$('voiceProvider').querySelector('[value=studio]')){
    $('voiceProvider').add(new Option('Studio · unavailable in this build','studio'));
  }
  if(v.voice_provider==='kitten'&&!$('voiceProvider').querySelector('[value=kitten]')){
    $('voiceProvider').add(new Option('Kitten Nano · unavailable in this build','kitten'));
  }
  if(v.voice_provider==='qwen'&&!$('voiceProvider').querySelector('[value=qwen]')){
    const option=new Option('Voice Design · saved','qwen');
    option.disabled=true;
    $('voiceProvider').add(option);
  }
  $('voiceProvider').value=v.voice_provider;
  defaultVoiceList(v.voice);
  if(![...$('neuralVoice').options].some(o=>o.value===v.voice)){
    $('neuralVoice').add(new Option(voiceName(v.voice)+' · unavailable',v.voice));
  }
  $('neuralVoice').value=v.voice;$('speechRate').value=String(v.rate);$('speak').checked=v.speak;
  $('agentVoiceStatus').textContent=p.voice_settings?`Saved voice for ${p.name}.`:'Voice not saved to this agent. Save to keep these choices.';
}
// Connection presets belong to one profile. External connections are never
// automatically activated after a profile switch or application restart.
const defaultEngine={provider:'ollama',endpoint:'http://127.0.0.1:11434',model:'qwen3:4b',knowledge_mode:'keyword'};
function engineFields(){return {provider:$('provider').value,endpoint:$('endpoint').value.trim(),model:$('model').value.trim(),knowledge_mode:$('knowledgeMode').value};}
function isLocalEngine(settings){try{return ['localhost','127.0.0.1','[::1]'].includes(new URL(settings.endpoint).hostname);}catch{return false;}}
function clearEngineKey(){$('key').value='';keyDestination=null;$('credentialHint').textContent='Keys are cleared when switching agents or destinations.';}
function setEngine(settings){clearEngineKey();$('provider').value=settings.provider;$('endpoint').value=settings.endpoint;$('model').value=settings.model;$('knowledgeMode').value=settings.knowledge_mode;save();}
function applyAgentEngine(p,reset){
  const stored=p.engine_settings?.provider==='bundled'&&session?.starter
    ? {...p.engine_settings,model:bundledEngine.model} : p.engine_settings;
  // Retain legacy unsaved local configuration once for the default agent.
  const legacy=engineFields();
  const fallback=!reset&&p.id==='default'&&isLocalEngine(legacy)?legacy:session?.starter?bundledEngine:defaultEngine;
  if(stored?.provider==='bundled'&&!session?.starter){
    setEngine(defaultEngine);$('useSavedEngine').hidden=true;
    $('agentEngineStatus').textContent='The saved model requires the Starter build. Choose another engine here.';
  }else if(stored&&isLocalEngine(stored)){
    setEngine(stored);$('useSavedEngine').hidden=true;$('agentEngineStatus').textContent=`Saved model for ${p.name}.`;
  }else{
    setEngine(fallback);$('useSavedEngine').hidden=!stored;
    $('agentEngineStatus').textContent=stored?'External connection saved. Activate it explicitly before use.':'Using a local connection. Save a model to keep it with this agent.';
  }
}
$('saveAgentEngine').addEventListener('click',()=>profileAction(async()=>{
  const agent=activeAgent,settings=engineFields();
  $('saveAgentEngine').disabled=true;
  try{const saved=await libraryRequest('/'+agent+'/engine','PUT',settings);profiles=profiles.map(p=>p.id===agent?{...p,engine_settings:saved}:p);$('useSavedEngine').hidden=true;$('agentEngineStatus').textContent=`Saved model for ${profiles.find(p=>p.id===agent)?.name||'this agent'}.`;}
  catch(e){$('agentEngineStatus').textContent=e.message;}
  finally{$('saveAgentEngine').disabled=false;}
}));
$('useSavedEngine').addEventListener('click',()=>profileAction(async()=>{
  const settings=profiles.find(p=>p.id===activeAgent)?.engine_settings;
  if(!settings)return;
  if(!isLocalEngine(settings)){
    if(!session?.remote_enabled){$('agentEngineStatus').textContent='External endpoints are disabled for this launch. See the remote connection instructions.';return;}
    if(!confirm(`Activate the saved external connection ${settings.endpoint}? Future prompts and conversation context will be sent there. API keys must be entered again.`))return;
  }
  // A different destination must pass the existing conversation-disclosure
  // check when submitting; do not change lastDestination here.
  setEngine(settings);$('useSavedEngine').hidden=true;$('agentEngineStatus').textContent='Saved connection activated for this session.';
}));
for(const id of ['provider','endpoint','model','knowledgeMode'])$(id).addEventListener('change',()=>{$('agentEngineStatus').textContent='Connection changed. Save to keep these choices for this agent.'; const saved=profiles.find(p=>p.id===activeAgent)?.engine_settings;
  $('useSavedEngine').hidden=!saved||(saved.provider==='bundled'&&!session?.starter);});
function applyProfile(p,reset=true){$('backupPassword').value='';$('restoreFile').value='';privacyRevision++;privacyLoaded=false;privacyControls();$('memoryStatus').textContent='';if(reset){$('prompt').value='';stop();history=[];resetContextNotice();restoredHistory=false;$('messages').replaceChildren();$('documentTitle').value='';$('documentBody').value='';$('knowledgeFile').value='';$('documentList').replaceChildren();$('useKnowledge').checked=false;clearMeetingInputs();clearTranscript()}activeAgent=p.id;daily?.switchTo(p.id);$('name').value=p.name;if(reset)addMessage('assistant','Ready when you are.');$('personality').value=p.personality;$('accent').value=p.accent;applyAgentVoice(p,reset);applyAgentEngine(p,reset);chooseCharacter(p.avatar);save();try{localStorage.setItem('op.agent',activeAgent)}catch{}renderProfiles()}
async function profileAction(fn){if(profileBusy||documentBusy||memoryBusy||privacyBusy||!token)return;if(!canChangeModel()){const message='Finish the conversation, meeting, model test or download before changing agents.';profileMessage(message);$('agentEngineStatus').textContent=message;return}profileBusy=true;try{await fn()}catch(e){profileMessage(e.message)}finally{profileBusy=false;renderProfiles()}}
$('profileSelect').addEventListener('change',()=>{const target=$('profileSelect').value;renderProfiles();profileAction(async()=>{const p=profiles.find(x=>x.id===target);if(p){applyProfile(p);await loadDocuments();profileMessage('Switched to '+p.name+'.')}})});
$('saveAgentVoice').addEventListener('click',()=>profileAction(async()=>{
  const agent=activeAgent;
  $('saveAgentVoice').disabled=true;
  try{const voice=await libraryRequest('/'+agent+'/voice','PUT',{...defaultVoice(),speak:$('speak').checked});profiles=profiles.map(p=>p.id===agent?{...p,voice_settings:voice}:p);$('agentVoiceStatus').textContent=`Saved voice for ${profiles.find(p=>p.id===agent)?.name||'this agent'}.`;}
  catch(e){$('agentVoiceStatus').textContent=e.message;}
  finally{$('saveAgentVoice').disabled=false;}
}));
for(const id of ['voiceProvider','neuralVoice','speechRate','speak'])$(id).addEventListener('change',()=>{$('agentVoiceStatus').textContent='Voice changed. Save to keep these choices for this agent.';});
$('saveProfile').addEventListener('click',()=>profileAction(async()=>{const p=await libraryRequest('/'+activeAgent,'PUT',profileFields());profiles=profiles.map(x=>x.id===p.id?p:x);profileMessage('Profile saved.');renderProfiles()}));
$('newProfile').addEventListener('click',()=>profileAction(async()=>{const p=await libraryRequest('','POST',{name:'New companion',personality:'Warm, thoughtful and concise.',avatar:'nova',accent:'#a9f5c2'});profiles.push(p);applyProfile(p);await loadDocuments();profileMessage('New agent created. Customize and save its identity.')}));
$('deleteProfile').addEventListener('click',()=>profileAction(async()=>{if(activeAgent==='default'||!confirm('Delete this agent, its tasks, memories, saved chat and all its local knowledge?'))return;await libraryRequest('/'+activeAgent,'DELETE');profiles=profiles.filter(x=>x.id!==activeAgent);applyProfile(profiles.find(x=>x.id==='default'));await loadDocuments();profileMessage('Agent deleted.')}));
async function loadDocuments(){const agent=activeAgent;try{const docs=await libraryRequest('/'+agent+'/documents');if(agent!==activeAgent)return;const list=$('documentList');list.replaceChildren();$('documentCount').textContent=docs.length+' document'+(docs.length===1?'':'s');if(!docs.length){const empty=document.createElement('p');empty.className='hint';empty.textContent='Your library is empty. Add something you want this agent to know.';list.append(empty)}for(const d of docs){const row=document.createElement('div');row.className='document-row';const title=document.createElement('div');const strong=document.createElement('strong');strong.textContent=d.title;const small=document.createElement('small');small.textContent=d.characters.toLocaleString()+' characters';title.append(strong,small);const del=document.createElement('button');del.className='quiet';del.textContent='Remove';del.addEventListener('click',()=>documentAction(async()=>{if(agent!==activeAgent||!confirm('Remove this document?'))return;await libraryRequest('/'+agent+'/documents/'+d.id,'DELETE');await loadDocuments();knowledgeMessage('Document removed.')}));row.append(title,del);list.append(row)}await refreshSemanticIndex();await loadPrivacy()}catch(e){if(agent===activeAgent)knowledgeMessage(e.message)}}
async function documentAction(fn){if(documentBusy||profileBusy||privacyBusy||!token)return;documentBusy=true;$('addDocument').disabled=true;try{await fn()}catch(e){knowledgeMessage(e.message)}finally{documentBusy=false;$('addDocument').disabled=false}}
$('knowledgeFile').addEventListener('change',async()=>{const f=$('knowledgeFile').files[0];if(!f||documentBusy||profileBusy)return;const agent=activeAgent;if(!/\.(txt|md|pdf|docx)$/i.test(f.name)||f.size>5000000){knowledgeMessage('Choose a TXT, Markdown, PDF or DOCX file under 5 MB.');return}await documentAction(async()=>{knowledgeMessage('Extracting text locally…');let text,title=f.name.slice(0,180);if(/\.(txt|md)$/i.test(f.name)){text=await f.text();if(text.length>200000)throw Error('Maximum 200,000 characters.')}else{const data=new FormData();data.append('document',f);const r=await fetch('/api/documents/preview',{method:'POST',headers:{'x-op-token':token},body:data});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'Could not extract document.');text=d.body;title=d.title}if(activeAgent!==agent)return;$('documentTitle').value=title;$('documentBody').value=text;knowledgeMessage('Review the extracted text, then add it to this agent.');})});
$('addDocument').addEventListener('click',()=>documentAction(async()=>{const title=$('documentTitle').value.trim(),body=$('documentBody').value.trim();if(!title||!body)throw Error('Add a title and document text.');await libraryRequest('/'+activeAgent+'/documents','POST',{title,body});$('documentTitle').value='';$('documentBody').value='';$('knowledgeFile').value='';await loadDocuments();knowledgeMessage('Saved to this agent’s library.')}));
function renderSources(answer,sources){const parent=answer.parentElement;parent.querySelector('.source-list')?.remove();const details=document.createElement('details');details.className='source-list';const summary=document.createElement('summary');summary.textContent='Retrieved references · '+sources.length;details.append(summary);for(const [i,s] of sources.entries()){const p=document.createElement('p');const title=document.createElement('strong');title.textContent=`[${i+1}] ${s.title}`;const excerpt=document.createElement('small');excerpt.textContent=s.excerpt;p.append(title,excerpt);details.append(p)}parent.append(details)}

// Explicit snapshots: no implicit persistence or restore. Secrets and meeting transcripts are not included.
let memoryBusy=false;
$('introduce').onclick=()=>learnFromNotes('',true);
async function learnFromNotes(initial,intro=false){
  if(!token||profileBusy||privacyBusy||documentBusy||memoryBusy||state!=='idle'||handsFree){
    error('Finish the current turn and exit voice mode before reviewing notes.');
    return;
  }
  const agent=activeAgent,path='/'+agent+'/memories';
  document.querySelector('.memory-menu').open=false;
  memoryBusy=true;
  try{
    const {reviewNotes}=await import('./memory-review.js');
    reviewNotes({
      initial,intro,name:$('name').value,protection:storageNotice(),
      chat:history.filter(m=>m.role==='user').map(m=>m.content).join('\n'),
      list:()=>libraryRequest(path),
      commit:items=>libraryRequest(path+'/review','POST',{items}),
      finished:result=>{
        memoryBusy=false;
        if(result&&agent===activeAgent)openMemories('',result.added+' added, '+result.updated+' updated.');
      }
    });
  }catch(e){memoryBusy=false;error(e.message);}
}
$('learnNotes').onclick=()=>learnFromNotes($('prompt').value);
$('prompt').addEventListener('paste',event=>{
  const field=event.currentTarget;
  const text=event.clipboardData?.getData('text/plain');
  if(text&&text.length+field.value.length-(field.selectionEnd-field.selectionStart)>field.maxLength){
    event.preventDefault();
    void learnFromNotes(text);
  }
});

function openMemories(prefill='',notice=''){
  if(state!=='idle'||profileBusy||privacyBusy||memoryBusy||!token){
    error('Finish the current turn before opening memories.');
    return;
  }
  const dialog=$('memories'),agent=activeAgent,field=$('factText'),list=$('factList');
  const path='/'+agent+'/memories';
  let editing=null;
  const current=()=>dialog.open&&agent===activeAgent&&dialog.onclose===close;
  function close(){
    field.value='';
    list.replaceChildren();
    dialog.onclose=$('memoryDone').onclick=null;
    $('factForm').onsubmit=$('factCancel').onclick=null;
  }
  function reset(){
    editing=null;
    field.value='';
    $('factCancel').hidden=true;
    $('factSave').textContent='Remember';
  }
  async function refresh(action,notice=''){
    if(memoryBusy||!current())return;
    memoryBusy=true;
    $('factStatus').textContent=action?'Savingâ€¦':'Loadingâ€¦';
    $('factSave').disabled=$('factCancel').disabled=field.disabled=true;
    list.inert=true;
    try{
      if(action)await action();
      if(!current())return;
      if(action)reset();
      const facts=await libraryRequest(path);
      if(!current())return;
      list.replaceChildren();
      for(const fact of facts){
        const row=document.createElement('li'),text=document.createElement('span');
        text.textContent=fact.text;
        row.append(text);
        for(const label of ['Edit','Forget']){
          const button=document.createElement('button');
          button.className='quiet';
          button.textContent=label;
          button.onclick=()=>{
            if(label==='Edit'){
              editing=fact.id;
              field.value=fact.text;
              $('factCancel').hidden=false;
              $('factSave').textContent='Save changes';
              field.focus();
            }else if(confirm('Forget this memory? Existing chats, call notes and backups keep their copies.')){
              void refresh(()=>libraryRequest(path+'/'+fact.id,'DELETE'),'Forgotten.');
            }
          };
          row.append(button);
        }
        list.append(row);
      }
      $('factStatus').textContent=notice||(facts.length?'Saved on this device':'No saved memories yet.');
    }catch(e){if(current())$('factStatus').textContent=e.message;}
    finally{
      memoryBusy=false;
      $('factSave').disabled=$('factCancel').disabled=field.disabled=list.inert=false;
      if(current()&&field.value)field.focus();
    }
  }
  document.querySelector('.memory-menu').open=false;
  $('memoryScope').textContent=$('name').value+' can recall these in private chats with the included model. You choose what to add to direct calls. '+storageNotice();
  reset();
  field.value=prefill;
  dialog.onclose=close;
  $('memoryDone').onclick=()=>dialog.close();
  $('factCancel').onclick=reset;
  $('factForm').onsubmit=e=>{
    e.preventDefault();
    const text=field.value.trim();
    if(!text){field.focus();return;}
    void refresh(()=>libraryRequest(path+(editing?'/'+editing:''),editing?'PUT':'POST',{text}),'Remembered.');
  };
  dialog.showModal();
  void refresh(null,notice);
}
$('openMemories').onclick=()=>openMemories();

async function memoryAction(fn){if(memoryBusy||profileBusy||privacyBusy||state!=='idle'||!token)return;memoryBusy=true;for(const id of ['saveChat','restoreChat','deleteChat'])$(id).disabled=true;try{await fn()}catch(e){$('memoryStatus').textContent=e.message}finally{memoryBusy=false;for(const id of ['saveChat','restoreChat','deleteChat'])$(id).disabled=false}}
$('saveChat').addEventListener('click',()=>memoryAction(async()=>{if(!history.length)throw Error('Send a message and finish its reply before saving.');if(!confirm(($('contextNotice').hidden?'Save this chat':'Save the retained recent turns (not the full visible conversation)')+' locally, replacing any previous saved chat for this agent? '+storageNotice()))return;await libraryRequest('/'+activeAgent+'/conversation','PUT',{messages:history});$('memoryStatus').textContent='Chat saved on this computer.'}));
$('restoreChat').addEventListener('click',()=>memoryAction(async()=>{if(history.length&&!confirm('Replace the current conversation with the saved chat?'))return;const data=await libraryRequest('/'+activeAgent+'/conversation');if(!data.messages.length)throw Error('No chat has been saved for this agent.');history=data.messages;resetContextNotice();lastDestination=null;restoredHistory=true;$('messages').replaceChildren();for(const m of history)addMessage(m.role,m.content);$('memoryStatus').textContent='Saved chat restored.'}));
$('deleteChat').addEventListener('click',()=>memoryAction(async()=>{if(!confirm('Delete this agent’s saved chat? The current open conversation will remain.'))return;await libraryRequest('/'+activeAgent+'/conversation','DELETE');$('memoryStatus').textContent='Saved chat deleted.'}));
function setTheme(theme){document.documentElement.dataset.theme=theme;$('themeToggle').title=theme==='light'?'Dark mode':'Light mode';try{localStorage.setItem('op.theme',theme)}catch{}}
let theme='light';try{if(localStorage.getItem('op.theme')==='dark')theme='dark'}catch{}setTheme(theme);$('themeToggle').addEventListener('click',()=>setTheme(document.documentElement.dataset.theme==='light'?'dark':'light'));
$('speechRate').addEventListener('input',()=>{$('speechRateValue').textContent=$('speechRate').value});

$('meetingHealth').addEventListener('click',async()=>{const b=$('meetingHealth');b.disabled=true;$('meetingHealthStatus').textContent='Checking local engine…';try{const d=await requestMeeting('health');$('meetingHealthStatus').textContent=!d.client_installed?'Install the optional meeting client first.':d.engine_healthy?'Local engine is responding. Live admission still depends on the host.':'Local engine is not responding. Start Meeting Engine and try again.'}catch(e){$('meetingHealthStatus').textContent=e.message}finally{b.disabled=false}});
$('meetingPreflight').addEventListener('click',()=>meetingAction(async current=>{
  if(!['idle','error'].includes(meetingState)||leaveUnconfirmed)throw Error('Confirm departure before checking compatibility.');
  if(!confirm('Check the local Joinly engine? This may initialize its browser and speech models, but will not join a meeting.'))return;
  $('meetingPreflightStatus').textContent='Inspecting local engine capabilities…';
  try{const report=await requestMeeting('preflight','POST',{consent:true});if(!current())return;
    const missing=[...(report.missing_tools||[]),...(report.incompatible_tools||[])];
    $('meetingPreflightStatus').textContent=report.compatible?`Advertised capabilities match (MCP ${report.protocol}). Live admission still needs verification.`:`Engine contract differs: ${missing.join(', ')||'transcript resource'}${report.transcript_resource?'':'; live transcript unavailable'}. Check the installed engine version.`;
  }catch(e){if(current())$('meetingPreflightStatus').textContent=e.message;throw e;}
}));
$('muteMeeting').addEventListener('click',()=>meetingAction(async current=>{const d=await requestMeeting('mute','POST',{muted:!meetingMuted});if(current()){$('meetingActionStatus').textContent=d.muted?'Agent muted.':'Agent unmuted.';meetingMuted=d.muted}}));
$('sendMeetingChat').addEventListener('click',()=>meetingAction(async current=>{const text=$('meetingReply').value.trim();if(!text)throw Error('Review or enter a reply first.');if(!confirm('Send this exact text to the meeting chat?'))return;await requestMeeting('chat','POST',{text});if(current()){$('meetingReply').value='';$('meetingActionStatus').textContent='Chat command completed. Check the meeting to confirm.'}}));

// Pairing tokens are memory-only. External proposals never execute meeting actions.
let delegateBusy=false,delegatePaired=false,delegateProposal=null,delegateRevision=0,delegatePolling=false;
async function delegateRequest(path,method='GET',body){const r=await fetch('/api/delegation/'+path,{method,headers:headers(),...(body?{body:JSON.stringify(body)}:{})});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:'External agent request failed.');return d}
function renderPairedAgents(agents){
  const root=$('delegateAgents'),existing=new Map([...root.children].map(row=>[row.dataset.id,row]));
  for(const agent of agents){
    let row=existing.get(agent.id);
    if(!row){
      row=document.createElement('div');row.className='paired-agent';row.dataset.id=agent.id;
      const header=document.createElement('div');header.className='paired-agent-heading';
      const info=document.createElement('span'),b=document.createElement('button');
      b.className='quiet';b.type='button';b.textContent='Revoke';b.setAttribute('aria-label',`Revoke ${agent.name}`);
      b.onclick=()=>delegateAction(async current=>{await delegateRequest('pair/'+encodeURIComponent(agent.id),'DELETE');if(current()){$('delegateToken').value='';$('delegateSecret').hidden=true}});
      header.append(info,b);
      const task=document.createElement('details'),summary=document.createElement('summary'),status=document.createElement('p'),label=document.createElement('label'),input=document.createElement('textarea'),saveTask=document.createElement('button'),feedback=document.createElement('p');
      summary.textContent='Task';status.className='hint assignment-status';label.textContent=`Task for ${agent.name}`;
      input.rows=3;input.maxLength=2000;input.placeholder='Describe what this agent should investigate or draft.';label.append(input);
      saveTask.type='button';saveTask.className='quiet';saveTask.textContent='Assign task';saveTask.setAttribute('aria-label',`Assign task to ${agent.name}`);
      feedback.className='hint';feedback.setAttribute('role','status');
      saveTask.onclick=()=>delegateAction(async current=>{
        const selected=row._agent,text=input.value.trim();
        if(!text){feedback.textContent='Enter a task first.';return;}
        if(!confirm(`Share this task with ${selected.name}? This trusted client may send it to its own model provider. Do not include private information without permission.`))return;
        try{
          await delegateRequest('pair/'+encodeURIComponent(selected.id)+'/assignment','PUT',{text,expected_id:selected.assignment?.id||null});
          if(current()){input.value='';feedback.textContent='Task assigned. The agent can retrieve it using meeting_status.';}
        }catch(e){if(current())feedback.textContent=e.message;}
      });
      task.append(summary,status,label,saveTask,feedback);row.append(header,task);root.append(row);
      row._controls={info,status,summary,saveTask};
    }
    existing.delete(agent.id);row._agent=agent;
    const {info,status,summary,saveTask}=row._controls;
    const label=`${agent.name} — ${agent.share_transcript?'Transcript + drafts':'Drafts only'}${agent.allow_local_worker?' · Local worker':''} · ${Math.ceil(agent.expires_in/60)} min`;
    if(info.textContent!==label)info.textContent=label;
    const assignment=agent.assignment;
    summary.textContent=assignment?(assignment.completed?'Task · reviewed':agent.pending?'Task · awaiting review':agent.worker_busy?'Task · drafting locally':'Task · assigned'):'Assign a task';
    status.textContent=assignment?assignment.text:'No task assigned. This client can submit an unsolicited draft.';
    saveTask.disabled=!!agent.pending||delegateBusy;
  }
  for(const row of existing.values())row.remove();
}
function clearDelegationView(){delegateRevision++;delegatePaired=false;delegateProposal=null;$('delegateToken').value='';$('delegateSecret').hidden=true;$('delegateProposal').hidden=true;$('delegateDraft').textContent='';$('delegateAgents').replaceChildren();$('delegateSummary').textContent='Connect an external agent';$('delegateStatus').textContent='Join a meeting to pair an agent.';$('delegateRevoke').disabled=true;}
async function refreshDelegation(){if(delegatePolling||delegateBusy)return;const run=meetingEpoch,revision=delegateRevision;delegatePolling=true;try{const d=await delegateRequest('inbox');if(run!==meetingEpoch||revision!==delegateRevision)return;delegatePaired=!!d.paired;delegateProposal=d.proposal||null;$('delegateStatus').textContent=d.paired?`${d.agents?.length||1} paired · ${d.pending_count||0} awaiting review`:'No external agent is paired.';renderPairedAgents(d.agents||[]);if(!d.paired){$('delegateSecret').hidden=true;$('delegateToken').value=''}$('delegateSummary').textContent=delegateProposal?'External agent — draft waiting':'Connect an external agent';$('delegateProposal').hidden=!delegateProposal;$('delegateDraft').textContent=delegateProposal?.text||'';$('delegateAuthor').textContent=delegateProposal?`From ${delegateProposal.agent_name||'External agent'} · ${d.pending_count||1} awaiting review${delegateProposal.assignment?' · Assigned task: '+delegateProposal.assignment.text:''}`:'';}catch(e){if(run===meetingEpoch)$('delegateStatus').textContent=e.message}finally{delegatePolling=false;meetingControls()}}
async function delegateAction(fn){if(delegateBusy||!['connected','speaking'].includes(meetingState))return;const run=meetingEpoch;delegateRevision++;delegateBusy=true;meetingControls();try{await fn(()=>run===meetingEpoch)}catch(e){if(run===meetingEpoch)$('delegateStatus').textContent=e.message}finally{delegateBusy=false;await refreshDelegation();meetingControls()}}
$('delegatePair').addEventListener('click',()=>delegateAction(async current=>{const share=$('delegateTranscript').checked,worker=$('delegateLocalWorker').checked;const permission=share?'Allow a trusted local client to read this meeting transcript and submit drafts? Only proceed with participant permission.':'Allow a trusted local client to submit drafts for review?';if(!confirm(permission+(worker?' This client can also run assigned tasks on your local Ollama model.':'')))return;const d=await delegateRequest('pair','POST',{share_transcript:share,allow_local_worker:worker,name:$('delegateName').value.trim()||'External agent',add:true});if(!current())return;$('delegateName').value='';$('delegateLocalWorker').checked=false;$('delegateToken').value=d.token;$('delegateSecret').hidden=false}));
$('delegateRevoke').addEventListener('click',()=>delegateAction(async current=>{await delegateRequest('revoke','POST');if(current())clearDelegationView()}));
$('delegateCopy').addEventListener('click',async()=>{const field=$('delegateToken');if(!field.value)return;try{await navigator.clipboard.writeText(field.value);$('delegateStatus').textContent='Pairing token copied.'}catch{field.focus();field.select();$('delegateStatus').textContent='Token selected. Press Ctrl+C to copy.'}});
function reviewProposal(accept){return delegateAction(async current=>{const proposal=delegateProposal;if(!proposal)return;if(accept&&$('meetingReply').value.trim()&&!confirm('Replace the current review draft?'))return;await delegateRequest('resolve','POST',{id:proposal.id});if(!current())return;if(accept){$('meetingReply').value=proposal.text;$('meetingSources').textContent='External agent draft. Verify every claim before sharing.';$('meetingReply').focus()}})}
$('delegateAccept').addEventListener('click',()=>reviewProposal(true));$('delegateReject').addEventListener('click',()=>reviewProposal(false));


// Direct calls exchange media with one consenting peer. Model inputs stay on this PC.
async function privatePartnerDraft(input,signal) {
  const response=await fetch('/api/meetings/partner-answer',{
    method:'POST',headers:headers(),signal,body:JSON.stringify({...input,consent:true})
  });
  const answer=await response.json();
  if(!response.ok)throw Error(typeof answer.detail==='string'?answer.detail:'Check the local model and question.');
  if(!answer.text?.trim() || answer.agent_id!==input.agent_id)throw Error('Profile changed. Draft discarded.');
  return answer.text;
}
function partnerSettings(){
  const {provider,endpoint,model}=engineFields();
  return {provider,endpoint,model,agent_id:activeAgent};
}
$('partnerDraft').onclick=()=>meetingAction(async current=>{
  const question=$('meetingQuestion').value.trim();
  if(!question || !$('meetingConsent').checked || meetingState!=='connected')throw Error('Confirm consent, join the meeting and enter a question.');
  const settings=partnerSettings();
  const before=$('meetingReply').value, context=$('partnerFacts').value;
  const answer=await privatePartnerDraft({...settings,question,context,include_transcript:true});
  if(!current()||activeAgent!==settings.agent_id||!$('meetingConsent').checked||meetingState!=='connected')return;
  if($('meetingReply').value!==before || $('meetingQuestion').value.trim()!==question || $('partnerFacts').value!==context){
    $('meetingSources').textContent='Kept your changes. Draft again when ready.';
    return;
  }
  $('meetingReply').value=answer;
  $('meetingSources').textContent='Private draft from this call and the context you supplied. Review before sharing.';
});
let openingDirect=false;
function callProfile(profile,settings){
  const saved=characterKey(profile.avatar);
  if(saved!==characterKey(config.character)&&(activeCharacter()?.personality||profile.character_settings?.[saved]?.personality)){
    throw Error('Save your selected character in Studio before using its personality in a call.');
  }
  return {
    name:profile.name, headers, voice:voiceOptions(),
    frame:{accent:$('accent').value,name:profile.name,character:dressCharacter(config.character,$('callOutfit').value),reduced:$('reduceMotion').checked||matchMedia('(prefers-reduced-motion: reduce)').matches},
    memories:()=>libraryRequest('/'+settings.agent_id+'/memories'),
    tasks:async()=> (await libraryRequest('/'+settings.agent_id+'/tasks')).filter(item=>!item.done).map(item=>item.title),
    draft:(question,context,signal)=>privatePartnerDraft({...settings,question,context,include_transcript:false},signal)
  };
}
async function startCall(host){
  if(openingDirect || $('directRoom') || $('presenterRoom')?.open)return;
  openingDirect=true;
  meetingError('');
  try{
    const agent=activeAgent;
    function checkRoomReady(){
      if(activeAgent!==agent||document.body.dataset.view!=='meetings')throw Error('Call setup canceled. Start again from the selected profile.');
      if(!token||privacyBusy||profileBusy||!canChangeModel())throw Error('Finish the current conversation or meeting first.');
    }
    checkRoomReady();
    const module=await import('./partner.js');
    checkRoomReady();
    const settings=partnerSettings();
    const profile=profiles.find(p=>p.id===activeAgent);
    if(host && !profile)throw Error('Wait for the active profile to load.');
    const mic=session?.transcription_installed ? {headers,constraints:microphoneConstraints} : null;
    await module.openRoom(host ? callProfile(profile,settings) : null,checkRoomReady,mic);
  }catch(e){meetingError(e.message);}
  finally{openingDirect=false;}
}
function syncCallOutfit(){
  const field=$('callOutfit');
  field.parentElement.hidden=!wardrobe(config.character);
  field.value='';
  try{field.value=localStorage.getItem('op.callOutfit.'+activeAgent)||'';}catch{}
}
$('callOutfit').onchange=()=>{
  try{localStorage.setItem('op.callOutfit.'+activeAgent,$('callOutfit').value);}catch{}
};
document.querySelector('[data-page=meetings]').addEventListener('click',syncCallOutfit);
$('presentSetup').onclick=async()=>{
  if(openingDirect||$('directRoom')||$('presenterRoom')?.open)return;
  openingDirect=true;
  meetingError('');
  try{
    const agent=activeAgent;
    const available=()=>activeAgent===agent && document.body.dataset.view==='meetings' &&
      !!token && !privacyBusy && !profileBusy && canChangeModel();
    const profile=profiles.find(p=>p.id===agent);
    if(!profile || !available())throw Error('Finish the current activity before presenting.');
    const {openPresenter}=await import('./meeting-stage.js');
    if(!available())throw Error('The active screen or profile changed. Try again.');
    const options=callProfile(profile,partnerSettings());
    await openPresenter({...options,available,error:meetingError,
      transcription:!!session?.transcription_installed,constraints:microphoneConstraints,
      validate:url=>requestMeeting('presentation-link','POST',{url}),
      closeCompanion:()=>{if(presentationChannel)closePresentation();}});
  }catch(e){meetingError(e.message);}
  finally{openingDirect=false;}
};
$('newDirect').onclick=()=>void startCall(true);
$('joinDirect').onclick=()=>void startCall(false);
$('exportGuest').onclick=async()=>{
  meetingError('');
  try{await (await import('./partner.js')).exportGuest();}
  catch(e){meetingError(e.message);}
};
