import {mouthPath} from './presentation-channel.js';
/** Local avatar-only compositor. No screenshots, webcam capture or audio routing. */
export class CameraRenderer {
  constructor({original,characters,loadAster,width=640,height=360}){
    this.original=original;this.characters=characters;this.loadAster=loadAster;
    this.canvas=document.createElement('canvas');this.canvas.width=width;this.canvas.height=height;
    this.ctx=this.canvas.getContext('2d',{alpha:false,willReadFrequently:true});
    if(!this.ctx)throw Error('Avatar camera rendering is unavailable.');
    this.mount=null;this.aster=null;this.closed=false;
  }
  async ensure3D(name,highResolution){
    if(this.aster&&this.model===name)return;
    if(this.aster){this.aster.dispose();this.mount.remove();this.aster=null}
    this.model=name;
    const mount=document.createElement('div');mount.style.cssText='position:fixed;left:-10000px;top:0;width:420px;height:320px;pointer-events:none';if(highResolution){mount.style.width='714px';mount.style.height='544px';}
    mount.setAttribute('aria-hidden','true');document.body.append(mount);this.mount=mount;
    try{
      if(name==='ink'||name.startsWith('ink-')||name.startsWith('f1-')){
        const mod=await import('/assets/vendor/vrm.js');
        if(this.closed)throw Error('Camera closed.');
        this.aster=name.startsWith('ink')?mod.createInk(mount,name):mod.createFriend(mount,name);
        return;
      }
      const r=await fetch('/assets/characters/aster.vrm');if(!r.ok)throw Error('Bundled Aster asset unavailable.');
      const renderer=await this.loadAster(await r.blob(),mount);
      if(this.closed){renderer.dispose();throw Error('Camera closed.');}
      this.aster=renderer;
    }catch(e){mount.remove();this.mount=null;throw e;}
  }
  async vector(frame){
    const markup=this.characters.resolve(frame.character);
    const parser=new DOMParser();
    const svg=parser.parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" width="360" height="350" viewBox="0 0 360 350">${markup.replaceAll('var(--accent)',frame.accent)}</svg>`,'image/svg+xml').documentElement;
    if(svg.localName!=='svg')throw Error('Character frame could not be rendered.');
    const t=frame.reduced?0:performance.now()/1000,mouth=svg.querySelector('#mouth');
    const open=frame.state==='speaking'?frame.mouth:0;
    if(mouth){mouth.setAttribute('d',mouthPath(open,frame.pose));mouth.setAttribute('fill',open>.07?(frame.character==='miso'?'#4d3833':frame.character==='sage'?'#6a343b':frame.accent):'none');}
    svg.querySelector('.float')?.setAttribute('transform',`translate(0 ${frame.reduced?0:-4-4*Math.sin(t*1.3)})`);
    const listening=frame.state==='recording',speaking=frame.state==='speaking';
    svg.querySelector('.head')?.setAttribute('transform',`rotate(${frame.reduced?0:listening?-6:speaking?Math.sin(t*3)*2:0} 180 200)`);
    const blink=frame.reduced?1:Math.max(.08,1-Math.max(0,1-Math.abs(t%5.4-5.23)*13));
    if(blink<.98)svg.querySelector('.eyes')?.setAttribute('transform',`translate(0 ${151*(1-blink)}) scale(1 ${blink})`);
    const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)],{type:'image/svg+xml'}));
    try{
      const img=new Image();await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=()=>reject(Error('Could not draw the bundled character.'));img.src=url;});return img;
    }finally{URL.revokeObjectURL(url);}
  }
  async render(frame,readPixels=true){
    if(this.closed)throw Error('Camera closed.');
    const {ctx,canvas}=this,w=canvas.width,h=canvas.height;
    let image,draw;
    if(frame.character==='aster'||frame.character==='ink'||frame.character.startsWith('ink-')||frame.character.startsWith('f1-')){
      await this.ensure3D(frame.character,!readPixels);this.aster.update(frame.state,frame.mouth,frame.reduced,"neutral",frame.pose);
      const source=this.mount.querySelector('canvas');if(!source?.width||!source?.height)throw Error('3D camera renderer is not ready.');
      image=source;draw=[(w-420)/2,0,420,320];
    }else{
      if(this.aster){this.aster.dispose();this.mount?.remove();this.aster=null;this.mount=null;}
      image=await this.vector(frame);draw=[(w-310)/2,1,310,301];
    }
    if(this.closed)throw Error('Camera closed.');
    // Paint synchronously only after the new asset is ready; never expose a blank in-progress frame.
    if(!readPixels){
      // Direct calls label the AI in the call layout and never need RGB readback.
      ctx.fillStyle='#eae9e0';ctx.fillRect(0,0,w,h);
      const ratio=this.aster?420/320:310/301;
      const size=this.aster?h:h*.89;
      ctx.drawImage(image,(w-size*ratio)/2,0,size*ratio,size);
      return;
    }
    ctx.fillStyle='#182629';ctx.fillRect(0,0,w,h);
    const glow=ctx.createRadialGradient(w*.5,h*.43,15,w*.5,h*.43,w*.43);glow.addColorStop(0,'#35494a');glow.addColorStop(1,'#182629');ctx.fillStyle=glow;ctx.fillRect(0,0,w,h);
    ctx.drawImage(image,...draw);
    ctx.fillStyle='#eaf2ef';ctx.font='600 20px Segoe UI, sans-serif';ctx.textBaseline='alphabetic';ctx.textAlign='left';ctx.fillText(frame.name||'AI companion',22,h-24,w-175);
    ctx.fillStyle='#c3d4ce';ctx.font='500 15px Segoe UI, sans-serif';ctx.textAlign='right';ctx.fillText('AI companion',w-22,h-24,135);
    const rgba=ctx.getImageData(0,0,w,h).data,rgb=new Uint8Array(w*h*3);
    for(let i=0,j=0;i<rgba.length;i+=4,j+=3){rgb[j]=rgba[i];rgb[j+1]=rgba[i+1];rgb[j+2]=rgba[i+2];}
    return rgb;
  }
  dispose(){this.closed=true;this.aster?.dispose();this.mount?.remove();this.aster=null;this.mount=null;}
}
