import {lookName} from './character-voice.js';
import {loadAster} from './aster.js';
import {characters} from './characters.js';
import {wardrobe,dressCharacter} from './presentation-channel.js';

const choices=[
  ['ink','Longhair cat','ink'],
  ['fox','Cinnamon coat','f1-00010'],
  ['human','Chestnut waves','f1-5201010'],
  ['anime','Midnight bob','f1-5122001-10'],
  ['cyber','Synthetic features','f1-5331002-21'],
  ['bear','Cocoa coat','f1-11211'],
  ['presenter','Short hair','f1-5130002-31'],
  ['rabbit','Vanilla coat','f1-22422'],
  ['dragon','Storm scales','f1-33110'],
  ['unicorn','Rainbow mane','f1-42200'],
  ['aster','Low-poly robot','aster'],
  ['nova','Original illustration','nova'],
  ['orbit','Illustrated sphere','orbit'],
  ['miso','Illustrated fox','miso'],
  ['sage','Illustrated portrait','sage']
];

// Vector markup comes from the same bundled source as the stage. An isolated
// image keeps the gradient and mouth IDs out of the main document.
function vectorImage(markup){
  const accent=document.getElementById('accent').value;
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 350" style="--accent:'+accent+'">'+markup+'</svg>';
  return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
}
function looksFor(current){
  const list=choices.map(([id,description,code])=>{
    const name=lookName(id);
    const target=wardrobe(code),active=wardrobe(current);
    const styled=target&&active&&target.style===active.style&&target.base.slice(0,4)===active.base.slice(0,4)&&code!==current;
    const vector=['nova','orbit','miso','sage'].includes(id);
    const image=vector?vectorImage(characters.resolve(id)):'/assets/characters/chooser/'+id+'.webp';
    return {id,name,image,vector,description:styled?'Your custom look':description,code:styled?current:code};
  });
  const portrait=characters.portrait(current);
  if(portrait){
    list.unshift({id:'portrait',name:'Portrait',description:'Your custom look',code:current,vector:true,
      image:vectorImage(portrait)});
  }
  return list;
}

export function setupAvatarChooser({reduced,onSave}){
  const $=id=>document.getElementById(id);
  const dialog=$('avatarChooser'),grid=$('avatarChoices'),preview=$('avatarChooserPreview');
  const save=$('saveAvatarChoice'),cancel=$('cancelAvatarChoice'),close=$('closeAvatarChooser');
  const status=$('avatarChooserStatus');
  let agent,looks,index,revision=0,actor,frame,saving=false;
  function release(){
    revision++;
    cancelAnimationFrame(frame);
    actor?.dispose();
    actor=null;
    preview.replaceChildren();
    preview.dataset.ready='false';
  }
  function draw(){
    const still=reduced();
    actor.update('idle',0,still);
    if(!still)frame=requestAnimationFrame(draw);
  }
  async function select(next){
    if(saving||!dialog.open)return;
    release();
    const ticket=revision;
    index=next;
    const look=looks[index];
    for(const [i,button] of [...grid.children].entries()){
      button.tabIndex=i===index?0:-1;
      button.setAttribute('aria-checked',String(i===index));
    }
    const wear=wardrobe(look.code);
    $('lookWardrobe').hidden=!wear;
    for(const button of $('lookWardrobe').querySelectorAll('button')){
      button.setAttribute('aria-pressed',String(button.dataset.outfit===wear?.outfit));
    }
    preview.dataset.look=look.id;
    preview.dataset.code=look.code;
    $('avatarChooserName').textContent=look.name;
    $('avatarChooserDescription').textContent=look.description;
    status.textContent='';
    save.disabled=true;
    const image=new Image();
    image.src=look.image;
    image.alt='';
    preview.append(image);
    try{
      if(look.vector){
        await image.decode();
      }else{
        if(look.code==='aster'){
          const response=await fetch('/assets/characters/aster.vrm');
          if(!response.ok)throw Error();
          const blob=await response.blob();
          if(ticket!==revision)return;
          const candidate=await loadAster(blob,preview);
          if(ticket!==revision){candidate.dispose();return}
          actor=candidate;
        }else{
          const renderer=await import('./vendor/vrm.js');
          if(ticket!==revision)return;
          actor=look.id==='ink'?renderer.createInk(preview,look.code):renderer.createFriend(preview,look.code);
        }
        image.remove();
        draw();
      }
      if(ticket!==revision)return;
      preview.dataset.ready='true';
      save.disabled=false;
    }catch{
      if(ticket!==revision)return;
      status.textContent=look.vector||look.code==='aster'?'Preview unavailable. Try another character.':
        'This look needs the 3D renderer and WebGL 2. Try Aster or an illustration.';
    }
  }
  for(const button of $('lookWardrobe').querySelectorAll('button')){
    button.onclick=()=>{
      if(saving || !dialog.open)return;
      const look=looks[index];
      const code=dressCharacter(look.code,button.dataset.outfit);
      if(code===look.code)return;
      look.code=code;
      void select(index);
    };
  }
  function open(id,current,imported,name){
    agent=id;
    looks=looksFor(current);
    grid.replaceChildren();
    for(const [i,look] of looks.entries()){
      const button=document.createElement('button');
      button.type='button';
      button.dataset.look=look.id;
      button.setAttribute('role','radio');
      const image=new Image();
      image.alt='';image.src=look.image;
      const label=document.createElement('span');
      label.textContent=look.name;
      button.append(image,label);
      button.addEventListener('click',()=>{if(index!==i)select(i)});
      grid.append(button);
    }
    $('avatarChooserTitle').textContent='Choose a look for '+name;
    $('avatarChooserInfo').textContent=imported?'Saving replaces the imported avatar on this device.':
      'Your chats stay with this assistant. Each look can have its own voice and personality.';
    index=Math.max(0,looks.findIndex(item=>item.code===current));
    grid.children[index].autofocus=true;
    dialog.showModal();
    select(index);
    grid.children[index].focus();
  }
  grid.addEventListener('keydown',event=>{
    if(saving||event.altKey||event.ctrlKey||event.metaKey)return;
    const columns=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
    const keys={ArrowLeft:index-1,ArrowRight:index+1,ArrowUp:index-columns,ArrowDown:index+columns,Home:0,End:looks.length-1};
    if(!Object.hasOwn(keys,event.key))return;
    event.preventDefault();
    const next=(keys[event.key]+looks.length)%looks.length;
    select(next);
    grid.children[next].focus();
  });
  // Give Escape to the native modal, not the app's stop/shortcut handlers.
  dialog.addEventListener('keydown',event=>event.stopPropagation());
  function dismiss(){
    release();
    dialog.close();
  }
  dialog.addEventListener('cancel',event=>{event.preventDefault();if(!saving)dismiss()});
  cancel.onclick=close.onclick=dismiss;
  save.onclick=async()=>{
    if(saving||save.disabled)return;
    saving=save.disabled=cancel.disabled=close.disabled=true;
    status.textContent='Saving look…';
    try{
      await onSave(agent,looks[index].code);
      dismiss();
    }catch(error){
      status.textContent=error.message||'Could not save this look. Try again.';
    }finally{
      saving=save.disabled=cancel.disabled=close.disabled=false;
    }
  };
  return {open};
}
