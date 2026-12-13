import {fetchMeetingSpeech} from './meeting-speech.js';
import {createMeetingMic} from './meeting-mic.js';
import {presentationFrame} from './presentation-channel.js';

// The audience view has no owner token. Its only inputs are approved media
// and public character metadata over a new same-origin channel for each call.
export async function openPresenter(options) {
  const el = id => document.getElementById('present'+id);
  const room = document.getElementById('presenterRoom');
  const api = window.pywebview?.api;
  const status = message => { el('Status').textContent=message; };
  const lifecycle = new AbortController();
  const listen = (node,event,fn) => node.addEventListener(event,fn,{signal:lifecycle.signal});
  let channel, key, timer, lastPing, owner, active=false, ready=false, ended=false;
  let operation, warm, turn=0, speaking=false, selecting=false;
  const valid = () => !ended && options.available() && room.open;
  const allowed = () => valid() && active && el('Consent').checked;
  const canAsk = () => allowed() && ready && !operation && !speaking;
  const send = data => channel?.postMessage(data);
  const setBusy = () => {
    const free = canAsk() && !mic.active;
    el('Draft').disabled=!free || !el('Question').value.trim();
    el('Speak').disabled=!free || !el('Answer').value.trim();
    el('Stop').disabled=!(operation||speaking||mic.active);
    el('Question').readOnly=!!operation||speaking||mic.active;
    el('Answer').readOnly=!!operation||speaking||mic.active;
    el('Notes').readOnly=!!operation||speaking;
    el('Add').disabled=!el('Tasks').value || !free;
    mic.refresh();
  };
  const mic=createMeetingMic({
    button:el('Mic'),field:el('Question'),status:el('MicState'),
    headers:options.headers,constraints:options.constraints,
    allowed:()=>options.transcription && canAsk(),onBusy:setBusy,
    onTranscript:()=>{if (el('Auto').checked && canAsk()) void draft();}
  });
  function discard() {
    warm?.controller.abort();
    warm=null;
  }
  function stop() {
    ++turn;
    operation?.abort();
    operation=null;
    discard();
    mic.cancel();
    speaking=false;
    send({type:'stop'});
    setBusy();
    status('Stopped. You can edit the answer or ask another question.');
  }
  function finish() {
    if (ended) return;
    ended=true;
    stop();
    clearInterval(timer);
    send({type:'end'});
    channel?.close();
    lifecycle.abort();
    mic.dispose();
    if(key && api?.open_stage) void api.close_character(key).catch(()=>{});
    if(room.open)room.close();
    for(const id of ['Url','Question','Notes','Answer'])el(id).value='';
    for(const id of ['Consent','Auto'])el(id).checked=false;
    el('Launch').disabled=true;
    el('Visit').removeAttribute('href');
    el('Visit').hidden=true;
    el('Check').disabled=true;
    el('Tasks').length=1;
    el('Context').open=false;
    el('Desk').hidden=true;
    el('Intro').hidden=false;
    el('Finish').textContent='Close';
    el('MicState').textContent='';
    status('');
  }
  async function audio(text,signal) {
    const response=await fetchMeetingSpeech({voice:options.voice,text,headers:options.headers,signal});
    if(response.status===409)throw Error('Voice is still busy. Wait a moment and approve again.');
    if(!response.ok)throw Error('Voice unavailable. Check your speech settings.');
    return {wav:await response.arrayBuffer(),timing:response.headers.get('x-op-visemes')};
  }
  function prepare(text) {
    discard();
    const controller=new AbortController();
    // Synthesis is local. Nothing crosses to the audience until Approve.
    warm={text,controller,promise:audio(text,controller.signal).catch(()=>null)};
  }
  async function draft() {
    const question=el('Question').value.trim();
    if(!question||!canAsk()||mic.active)return;
    const ticket=operation=new AbortController();
    discard();
    el('Answer').value='';
    setBusy();
    status('Preparing a private answer…');
    try {
      const text=await options.draft(question,el('Notes').value.trim(),ticket.signal);
      if(ticket!==operation||!allowed())return;
      if(text.length>700)throw Error('The draft is too long. Ask for a shorter answer.');
      el('Answer').value=text;
      status('Check the details. Only the approved answer will be shared.');
      prepare(text.trim());
    } catch(e) {
      if(operation===ticket)status(e.message);
    } finally {
      if(operation===ticket){operation=null;setBusy();}
    }
  }
  async function speak() {
    const text=el('Answer').value.trim();
    if(!canAsk()||mic.active||!text)return;
    const ticket=operation=new AbortController();
    const id=++turn;
    setBusy();
    status('Preparing the voice…');
    try {
      const cached=warm?.text===text ? await warm.promise : null;
      if(operation!==ticket||!allowed())return;
      const media=cached||await audio(text,ticket.signal);
      if(operation!==ticket||!allowed()||!ready||text!==el('Answer').value.trim())return;
      if(Date.now()-lastPing>5000)throw Error('Presenter unavailable. Reopen it before speaking.');
      send({type:'say',id,text,...media});
      speaking=true;
      status('Sending to the presenter…');
    } catch(e) {
      if(operation===ticket)status(e.message);
    } finally {
      if(operation===ticket){operation=null;setBusy();}
    }
  }
  function receive({data}) {
    if(!allowed()||!data||typeof data.viewer!=='string')return;
    if(owner && data.viewer!==owner)return;
    if(data.type==='hello'){
      owner=data.viewer;
      send({type:'show',viewer:owner,frame:presentationFrame({...options.frame,state:'idle',mouth:0})});
      return;
    }
    if(!owner)return;
    lastPing=Date.now();
    if(data.type==='closed'){finish();return;}
    if(data.type==='ready'&&!ready){
      ready=true;
      status('Sound enabled. Check that the presenter and its audio are shared.');
      setBusy();
    } else if(data.type==='error'){
      stop();
      ready=false;
      status('Presenter unavailable. End the presentation and reopen it.');
      setBusy();
    } else if(speaking && data.id===turn){
      if(data.type==='playing')status('Speaking in the presenter.');
      if(data.type==='done'){
        speaking=false;
        discard();
        el('Answer').value='';
        el('Question').value='';
        el('MicState').textContent='';
        status('Finished. Ask another question when you’re ready.');
        setBusy();
      }
    }
  }
  async function launch(){
    if(!valid()||active||!el('Consent').checked)return;
    if(typeof BroadcastChannel==='undefined')throw Error('This browser cannot open a private presenter.');
    active=true;
    options.closeCompanion();
    key=Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join('');
    channel=new BroadcastChannel('op-stage-'+key);
    channel.onmessage=receive;
    lastPing=Date.now();
    timer=setInterval(()=>{
      if(!allowed()){finish();return;}
      if(Date.now()-lastPing>(owner?10000:30000)){
        finish();
        options.error('Lost the presenter. Check that the new window opened, then try again.');
        return;
      }
      send({type:'pulse'});
    },1000);
    el('Desk').hidden=false;
    el('Intro').hidden=true;
    el('Finish').textContent='End presentation';
    el('Mic').hidden=el('AutoLabel').hidden=!options.transcription;
    status('Select Enable sound in the presenter, then share it with audio.');
    setBusy();
    try{
      if(api?.open_stage){
        if(!(await api.open_stage(key))?.opened)throw Error();
      }else window.open('/assets/stage.html#'+key,'_blank','noopener,noreferrer');
    }catch{
      finish();
      throw Error('Could not open the presenter. Try browser mode.');
    }
  }
  function checkLink() {
    el('Visit').removeAttribute('href');
    el('Visit').hidden=true;
    el('Consent').checked=false;
    el('Launch').disabled=true;
    el('Check').disabled=!el('Url').value.trim();
    status('');
  }
  listen(el('Url'),'input',checkLink);
  listen(el('Check'),'click',async()=>{
    const url=el('Url').value.trim();
    try{
      const result=await options.validate(url);
      if(!valid()||url!==el('Url').value.trim()||active)return;
      const link=new URL(url);
      if(link.protocol!=='https:'||link.username||link.password)throw Error('Invalid invitation.');
      el('Visit').href=link.href;
      el('Visit').textContent='Open '+result.provider;
      el('Visit').hidden=false;
      status('Link format recognized. Check admission in the meeting itself.');
    }catch(e){if(valid()&&!active)status(e.message);}
  });
  listen(el('Consent'),'change',()=>{
    if(active&&!el('Consent').checked)finish();
    else el('Launch').disabled=!el('Consent').checked;
  });
  listen(el('Launch'),'click',()=>launch().catch(e=>options.error(e.message)));
  listen(el('Finish'),'click',finish);
  listen(room,'cancel',finish);
  listen(room,'close',()=>{if(!room.open)finish();});
  listen(window,'pagehide',finish);
  listen(el('Context'),'toggle',async()=>{
    if(!allowed()||!el('Context').open||selecting||el('Tasks').length>1)return;
    selecting=true;
    try{
      const list=await options.tasks();
      if(allowed())for(const task of list)el('Tasks').add(new Option(task,task));
    }catch{if(allowed())status('Could not load Today. You can still type a note.');}
    finally{selecting=false;}
  });
  listen(el('Tasks'),'change',setBusy);
  listen(el('Add'),'click',()=>{
    const value=[el('Notes').value,el('Tasks').value].filter(Boolean).join('\n');
    if(value.length>4000){status('Make space in the notes first.');return;}
    el('Notes').value=value;
    el('Tasks').value='';
    invalidate();
  });
  function invalidate(){
    discard();
    el('Answer').value='';
    setBusy();
  }
  for(const id of ['Notes','Question'])listen(el(id),'input',invalidate);
  listen(el('Answer'),'input',()=>{discard();setBusy();});
  listen(el('Draft'),'click',draft);
  listen(el('Speak'),'click',speak);
  listen(el('Stop'),'click',stop);
  el('Title').textContent=options.name+' · AI presenter';
  room.showModal();
}
