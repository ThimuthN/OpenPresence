const byId = id=>document.getElementById(id);

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function choice(item, previous, changed) {
  const row = node('li');
  const title = node('label');
  const tick = node('input');
  tick.type = 'checkbox';
  tick.setAttribute('aria-label','Remember line '+item.line+' · '+item.text.slice(0,80));
  title.append(tick,node('strong',item.kind),node('span','Line '+item.line));
  const edit = node('textarea');
  edit.rows = Math.min(5,Math.max(2,Math.ceil(item.text.length/55)));
  edit.maxLength = 500;
  edit.value = item.text;
  edit.spellcheck = false;
  edit.setAttribute('aria-label','Edit suggestion from line '+item.line);
  row.append(title,edit);
  let action;
  if (previous) {
    const prior = node('div',null,'learn-prior');
    action = node('select');
    action.setAttribute('aria-label','Related memory for line '+item.line);
    action.add(new Option('Keep both','keep'));
    action.add(new Option('Replace saved version','replace'));
    const label = node('label','Related memory');
    label.append(action);
    prior.append(label,node('p',previous.text));
    row.append(prior);
  }
  const control = {
    row,
    get selected(){return tick.checked;},
    get valid(){return edit.value.trim().length > 0 && edit.value.length <= 500;},
    value(){
      return {text:edit.value.trim(),...(action?.value==='replace'?{replace:previous}:{})};
    }
  };
  row.oninput = changed;
  row.onchange = changed;
  return control;
}

export function reviewNotes({name, initial, intro, chat, list, commit, protection, finished}) {
  const dialog=byId('learn'), field=byId('learnText'), focus=byId('learnFocus');
  const entry=byId('learnEntry'), review=byId('learnReview'), items=byId('learnItems');
  const run=byId('learnRun'), back=byId('learnBack'), save=byId('learnSave');
  const useChat=byId('learnChat'), close=byId('learnClose'), status=byId('learnStatus');
  const controller=new AbortController();
  const on=(target,type,fn)=>target.addEventListener(type,fn,{signal:controller.signal});
  let worker, result, controls=[], saving=false;
  const selected=()=>controls.filter(c=>c.selected);

  function count(){
    const size=field.value.length;
    byId('learnCount').textContent=size.toLocaleString()+' / 1,000,000';
    run.disabled=!field.value.trim()||size>1_000_000;
    status.textContent=size>1_000_000?'Split the notes into smaller sections.':'Only the details you choose will be saved.';
  }

  function change(){
    const chosen=selected();
    const valid=chosen.every(c=>c.valid);
    save.disabled=!chosen.length||!valid;
    save.textContent=chosen.length?'Remember '+chosen.length:'Remember selected';
    status.textContent=valid?chosen.length+' of '+controls.length+' selected':'Finish editing the selected details.';
  }

  function cancelScan(){
    worker?.terminate();
    worker=null;
    entry.inert=false;
  }

  function showEntry(){
    cancelScan();
    items.replaceChildren();
    controls=[];
    entry.hidden=run.hidden=false;
    review.hidden=back.hidden=save.hidden=true;
    byId('learnTitle').textContent=intro?'Tell me about yourself.':'What should stay with me?';
    byId('learnIntro').textContent=intro?'Start with your name, what you’re working on or how you like to get help. Pick a prompt or write freely.':'I’ll look for preferences, plans and decisions on this device. The full paste stays in this window.';
    count();
    field.focus();
  }

  function showResults(result, facts){
    cancelScan();
    if (!result.items.length) {
      count();
      status.textContent=result.known?'These notes include saved memories. No new matches found.':
        'No matches. Try a different focus or use short statements, one per line.';
      return;
    }
    controls=result.items.map(item=>choice(item,facts.find(f=>f.id===item.related),change));
    items.replaceChildren(...controls.map(c=>c.row));
    entry.hidden=run.hidden=true;
    review.hidden=back.hidden=save.hidden=false;
    byId('learnTitle').textContent='Keep what matters.';
    byId('learnIntro').textContent='Check names and wording before saving. '+protection+
      (result.known?' '+result.known+' already saved.':'')+
      (result.skipped?' Skipped '+result.skipped+' fragments.':'');
    change();
    review.scrollTop=0;
    items.querySelector('input').focus({preventScroll:true});
  }

  function failed(){
    cancelScan();
    count();
    status.textContent='Couldn’t review these notes. Your text is still here. Try a smaller section.';
  }

  const starts=byId('learnStarts');
  starts.hidden=!intro;
  useChat.hidden=intro||!chat;
  focus.hidden=focus.labels[0].hidden=intro;
  field.rows=intro?4:7;
  byId('learnLabel').textContent=intro?'About you':'Notes or transcript';
  field.placeholder=intro?'I prefer short answers. I work on…':'Paste notes, plans, or a conversation here…';
  for(const button of starts.querySelectorAll('button')){
    on(button,'click',()=>{
      const value=field.value.trimEnd();
      field.value=(value?value+'\n':'')+button.textContent+' ';
      field.focus();
      field.setSelectionRange(field.value.length,field.value.length);
      count();
    });
  }
  on(run,'click',async()=>{
    if(run.disabled||entry.inert)return;
    entry.inert=run.disabled=true;
    status.textContent='Reading on this device…';
    try{
      const facts=await list();
      if(controller.signal.aborted)return;
      worker=new Worker('/assets/memory-worker.js',{type:'module'});
      worker.onmessage=e=>showResults(e.data,facts);
      worker.onerror=failed;
      worker.postMessage({text:field.value,focus:focus.value.trim(),facts});
    }catch(e){
      if(!controller.signal.aborted){failed();status.textContent=e.message;}
    }
  });
  on(back,'click',showEntry);
  on(useChat,'click',()=>{
    if(field.value.trim()&&!confirm('Replace the pasted notes with your messages from this chat?'))return;
    field.value=chat;
    count();
  });
  on(save,'click',async()=>{
    if(saving||save.disabled)return;
    const changes=selected().map(c=>c.value());
    if(!changes.length)return;
    saving=close.disabled=back.disabled=save.disabled=review.inert=true;
    status.textContent='Saving…';
    try{
      result=await commit(changes);
      dialog.close();
    }catch(e){
      change();
      status.textContent=e.message;
    }finally{
      saving=close.disabled=back.disabled=review.inert=false;
    }
  });
  on(field,'input',count);
  on(close,'click',()=>dialog.close());
  on(dialog,'cancel',e=>{if(saving)e.preventDefault();});
  on(dialog,'close',()=>{
    controller.abort();
    cancelScan();
    controls=[];
    items.replaceChildren();
    field.value=focus.value=status.textContent='';
    finished(result);
  });

  byId('learnName').textContent=name+' · Personal memory';
  field.value=initial;
  useChat.disabled=!chat;
  dialog.showModal();
  showEntry();
}
