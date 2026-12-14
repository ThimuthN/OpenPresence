import * as THREE from 'three';
import {createMouth} from './mouth.js';
import {sculptFace} from './human-face.js';
import {sculptHair} from './human-hair.js';
import {wardrobe,sleeves} from './wardrobe.js';

// Original articulated character. Each profile stores only bounded palette and shape indices.
const coats=[0xe67434,0x996245,0xffddbd,0x7283ae,0xc985b2];
const outfits=[0x167d79,0x674bbe,0xc8324e,0x2b477c,0xe79b23];
const irises=[0x69361f,0x11766b,0x4769ab,0xa45b27];
const cream=0xffe5bd,ink=0x251729;
const clamp=x=>Math.min(1,Math.max(0,x));

// Geometry-local texture coordinates keep the weave attached to moving limbs.
// A single tiled atlas supplies thread, fleece and hair grain without network assets.
function surfaceAtlas(){
  const n=256,bytes=new Uint8Array(n*n*4);
  let seed=107;
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const fiber=seed/4294967296;
    const index=4*(x+n*y);
    const row=Math.sin(y*Math.PI/8);
    bytes[index]=Math.round(165+50*Math.cos(x*Math.PI/4+row*2.7)+38*fiber);
    bytes[index+1]=Math.round(174+81*fiber);
    bytes[index+2]=Math.round(186+32*Math.sin(x*2.11)+28*fiber);
    bytes[index+3]=255;
  }
  const map=new THREE.DataTexture(bytes,n,n);
  map.wrapS=map.wrapT=THREE.RepeatWrapping;
  map.generateMipmaps=true;
  map.minFilter=THREE.LinearMipmapLinearFilter;
  map.magFilter=THREE.LinearFilter;
  map.needsUpdate=true;
  return map;
}

function softlyLit(color,atlas,finish,vertexColors=false){
  const material=new THREE.MeshLambertMaterial({color,vertexColors});
  material.customProgramCacheKey=()=>finish;
  material.onBeforeCompile=shader=>{
    shader.uniforms.grain={value:atlas};
    shader.vertexShader='varying vec2 surfaceUV;\n'+shader.vertexShader.replace('#include <uv_vertex>',
      '#include <uv_vertex>\nsurfaceUV=uv;');
    const layers={
      wool:'base *= .67 + .59*texture2D(grain,surfaceUV*vec2(2.8,1.35)).r;',
      soft:'base *= .47 + .65*texture2D(grain,surfaceUV*vec2(1.9,1.2)).g;',
      hair:'base *= .34 + .84*texture2D(grain,surfaceUV*vec2(1.,.4)).b; base += vec3(.115,.075,.061)*pow(max(0.,1.-abs(normal.y-.48)),9.);',
      skin:'base += vec3(.09,.024,.012)*pow(1.-max(0.,normal.z),1.8);'
    };
    shader.fragmentShader='uniform sampler2D grain; varying vec2 surfaceUV;\n'+shader.fragmentShader.replace(
      '#include <opaque_fragment>',`
        vec3 base=outgoingLight;
        ${layers[finish]}
        float edge=pow(1.-max(0.,normal.z),2.8);
        float lightSide=clamp(normal.x*.55+normal.y*.38+.54,0.,1.);
        vec3 rim=mix(vec3(.16,.20,.42),vec3(1.,.68,.31),lightSide);
        outgoingLight=base+rim*edge*(.32+.44*lightSide);
        #include <opaque_fragment>
      `);
  };
  return material;
}

// Vary the cross-section along an authored path to create locks with a fine tip.
function lockGeometry(curve,width,depth){
  const steps=32,sides=24,positions=[],uv=[],indices=[];
  for(let i=0;i<=steps;i++){
    const t=i/steps,center=curve.getPoint(t),tangent=curve.getTangent(t);
    const axis=new THREE.Vector3(-tangent.y,tangent.x,0).normalize();
    const taper=.018+Math.pow(Math.sin(t*Math.PI),.56)*(1.26-.59*t);
    for(let j=0;j<=sides;j++){
      const a=j/sides*Math.PI*2;
      const v=center.clone().addScaledVector(axis,width*taper*Math.cos(a));
      const ridge=1+.026*Math.sin(8*a+t*4);
      positions.push(v.x,v.y,v.z+depth*taper*Math.sin(a)*ridge);
      uv.push(j/sides,t);
      if(i&&j){
        const b=i*(sides+1)+j;
        indices.push(b-sides-2,b,b-1,b-sides-2,b-sides-1,b);
      }
    }
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.setIndex(indices);g.computeVertexNormals();
  return g;
}


function build(scene,code,atlas){
  const [identity,options='00']=code.slice(3).split('-');
  const [kind,fur,cloth,iris,accessory]=[...identity].map(Number);
  const [style,outfit]=[...options].map(Number);
  const coat=coats[fur], fabric=outfits[cloth];
  const hair=kind===5?[0x231d2e,0x4f2822,0x943e28,0xa76f3b][Number(code[8])]:null;
  const materials=new Map(),sphere=new THREE.SphereGeometry(1,26,18);
  function group(parent,x=0,y=0,z=0){
    const g=new THREE.Group();g.position.set(x,y,z);parent.add(g);return g;
  }
  function mesh(parent,geometry,color,x,y,z,gloss=false){
    const key=color+':'+gloss;
    if(!materials.has(key))materials.set(key,gloss?
      new THREE.MeshPhongMaterial({color,shininess:70,specular:0x555555}):
      color===0x652631?new THREE.MeshLambertMaterial({color}):
      softlyLit(color,atlas,color===fabric?'wool':color===hair?'hair':kind!==5&&(color===coat||color===cream)?'soft':'skin'));
    const m=new THREE.Mesh(geometry,materials.get(key));parent.add(m);m.position.set(x,y,z);return m;
  }
  const small=new THREE.SphereGeometry(1,16,12);
  function oval(parent,color,x,y,z,a,b,c,gloss=false,geometry=sphere){
    const m=mesh(parent,geometry===sphere&&Math.max(a,b,c)<.18?small:geometry,color,x,y,z,gloss);m.scale.set(a,b,c);return m;
  }
  function line(parent,color,coords,r){
    const curve=new THREE.CatmullRomCurve3(coords.map(v=>new THREE.Vector3(...v)));
    return mesh(parent,new THREE.TubeGeometry(curve,Math.max(16,coords.length*2),r,8,false),color,0,0,0);
  }
  function tapered(strength){
    const g=sphere.clone(),p=g.attributes.position;
    for(let i=0;i<p.count;i++){
      const k=1-strength*p.getY(i);
      p.setXYZ(i,p.getX(i)*k,p.getY(i),p.getZ(i)*k);
    }
    g.computeVertexNormals();return g;
  }
  function lock(parent,color,points,width,depth){
    const path=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));
    return mesh(parent,lockGeometry(path,width,depth),color,0,0,0);
  }
  const root=group(scene,0,-.34),head=group(root,0,.49,.02);
  const ears=[],eyes=[],pupils=[],brows=[],arms=[];
  const helpers={line,mesh,group,oval,lock};
  if(kind===5){
    const skin=[0xffdbc9,0xf2b48e,0xd98e6c,0xa76750,0x784934][fur];

    const cut=Number(code[9]);
    head.position.y=.547;
    head.scale.setScalar(style===1?.891:.857);
    const face=sculptFace(head,helpers,skin,hair,irises[iris],accessory,style,outfit,cut);
    sculptHair(head,lockGeometry,hair,cut,accessory,style);
    const neck=new THREE.CylinderGeometry(.227,.292,.638,48,24);
    const tones=[];
    for(let i=0;i<neck.attributes.position.count;i++){
      const position=neck.attributes.position;
      const y=position.getY(i),x=position.getX(i);
      const flare=Math.pow(clamp((-.053-y)*5.3),2);
      position.setX(i,x*((style===3?1.02:.976)+.232*flare));
      // Contact shade rolls off from the centre of the chin toward the ears.
      const lift=clamp((.044-y+.95*x*x)*4.18);
      const collar=clamp((-y-.097)*9.5);
      const light=lift*(1-.27*collar);
      tones.push(.31+light*.61,.166+light*.655,.185+light*.622);
    }
    neck.computeVertexNormals();
    neck.setAttribute('color',new THREE.Float32BufferAttribute(tones,3));
    const neckMesh=new THREE.Mesh(neck,softlyLit(skin,atlas,'skin',true));
    neckMesh.position.set(0,.004,-.043);
    root.add(neckMesh);
    const body=group(root,0,0,0);
    body.scale.x=style===3?1.172:style===1?1.02:1.081;
    const jacket=wardrobe(body,helpers,fabric,outfit,true);
    const hem=sleeves(body,helpers,jacket,skin,arms);
    return {root,head,arms,kind,hem,...face};
  }

  // Seated silhouette, layered knit collar and folded scarf.
  oval(root,coat,0,-.39,0,.68,.77,.56);
  oval(root,cream,0,-.46,.29,.5,.58,.32);
  for(const side of [-1,1]){
    const foot=oval(root,coat,side*.48,-.93,.3,.33,.253,.38);
    foot.rotation.z=side*.17;
    oval(root,cream,side*.49,-.95,.57,.24,.19,.13);
    const arm=group(root,side*.56,-.14,.025);
    arms.push(arm);
    oval(arm,coat,0,-.264,0,.185,.38,.2);
    const paw=group(arm,0,-.57,.06);
    oval(paw,cream,0,0,0,.214,.235,.215);
    oval(paw,0xcb796b,0,.019,.203,.103,.076,.022);
    for(const j of [-1,0,1])oval(paw,0xd98b7a,j*.091,-.095+Math.abs(j)*.025,.181,.037,.04,.023);
  }
  wardrobe(root,helpers,fabric,outfit,false);
  const skull=tapered(.113);
  oval(head,coat,0,.316,0,1.025,.895,.824,false,skull);
  const earShape=tapered([.55,.02,.12,.45,.52][kind]);
  for(const side of [-1,1]){
    const ear=group(head,side*(kind===2?.42:.65),.864,-.084);
    ears.push(ear);
    const h=[.52,.36,.638,.367,.46][kind],w=[.326,.363,.249,.212,.239][kind];
    oval(ear,coat,0,h*.45,0,w,h,.22,false,earShape);
    oval(ear,0xffac93,0,h*.47,.086,w*.71,h*.75,.157,false,earShape);
    oval(head,cream,side*.42,-.009,.337,.533,.398,.377).rotation.z=side*.18;
    oval(head,0xf79580,side*.653,.026,.683,.127,.062,.026).rotation.y=side*.55;
    const eye=group(head,side*.407,.365,.762);
    eyes.push(eye);
    eye.rotation.y=side*.27;
    oval(eye,ink,0,0,0,.188,.223,.103);
    const pupil=group(eye,0,0,0);pupils.push(pupil);
    oval(pupil,irises[iris],0,-.009,.03,.168,.2,.095,true);
    oval(pupil,0x160f1c,0,.016,.079,.134,.166,.067,true);
    oval(pupil,0xffffff,-.05,.095,.144,.045,.051,.019);
    oval(pupil,0xfff8ee,.066,-.051,.142,.017,.018,.012);
    const brow=group(head,side*.432,.72,.638);
    brows.push(brow);
    line(brow,ink,[[-.12,-.012,side*.055],[0,.028,0],[.109,.004,-side*.06]],.025);
    if(accessory===1){
      mesh(head,new THREE.TorusGeometry(.29,.023,10,52),0x3a2336,side*.414,.35,.928);
    }
  }
  if(accessory===1)line(head,0x3a2336,[[-.127,.36,.928],[0,.4,.94],[.127,.36,.928]],.022);
  if(accessory===2){
    const bow=group(head,-.57,1.02,.42);bow.rotation.z=.34;
    for(const s of [-1,1])oval(bow,fabric,s*.147,0,0,.148,.161,.081).rotation.z=-s*.45;
    oval(bow,0xffbd4b,0,0,.07,.083,.096,.068,true);
  }
  for(const s of [-1,1]){
    const tuft=tapered(.47);
    if(kind===0||kind===3){
      for(let j=0;j<2;j++){
        oval(head,coat,s*(.876-j*.032),.089-j*.128,.089,.125,.235,.152,false,tuft).rotation.z=-s*(1.48+.43*j);
      }
    }
    for(const [x,y,z] of [[.301,.036,.878],[.366,.001,.837],[.318,-.032,.868]]){
      oval(head,0x9b573f,s*x,y,z,.016,.012,.015);
    }
  }
  const wings=[];
  if(kind===3){
    const spike=tapered(.62);
    for(const s of [-1,1]){
      for(let j=0;j<3;j++){
        oval(head,0xffc773,s*(.525+j*.098),1.107+j*.15,-.162,.145-.027*j,.225,.139-.025*j,true,spike).rotation.z=-s*.49;
      }
      for(let i=0;i<3;i++){
        const scale=oval(head,0xffc660,s*(.763+.052*i),.479+.094*i,.536-.104*i,.041,.077,.052,true,spike);
        scale.rotation.z=-s*.51;
      }
      const wing=group(root,s*.48,-.312,-.31);
      wings.push(wing);
      // Webbed, scalloped wing with three articulated-looking ribs.
      const outline=new THREE.Shape();
      outline.moveTo(0,0);outline.quadraticCurveTo(.69,.23,.96,.685);
      outline.quadraticCurveTo(1.08,.21,.93,-.234);
      outline.quadraticCurveTo(.654,-.087,.582,-.472);
      outline.quadraticCurveTo(.29,-.292,0,-.55);
      outline.closePath();
      mesh(wing,new THREE.ExtrudeGeometry(outline,{depth:.065,bevelThickness:.023,bevelSize:.022,bevelSegments:3}),fabric,0,0,0);
      wing.scale.x=s;
      line(wing,0xffcc85,[[0,.004,.089],[.519,.211,.09],[.956,.695,.093]],.016);
      oval(wing,0xffdf9e,.958,.675,.089,.062,.071,.066,true);
      for(const end of [[.96,.685],[.93,-.234],[.582,-.472]]){
        line(wing,coat,[[0,-.19,.087],[.636,.119,.09],[end[0],end[1],.09]],.04);
      }
    }
    for(let j=0;j<3;j++)oval(head,0xffd475,0,.796+.102*j,.731-.074*j,.045+.021*j,.075,.053,true,spike);
  }
  if(kind===4){
    const spike=tapered(.55);
    oval(head,0xffce68,0,1.345,.145,.153,.424,.153,true,spike);
    for(let j=0;j<4;j++){
      const band=mesh(head,new THREE.TorusGeometry(.149-.022*j,.018,8,28),0xffecac,0,1.297+j*.1,.145,true);
      band.rotation.x=Math.PI/2-.156;
    }
    for(let j=0;j<5;j++){
      oval(head,[0x724ac2,0xdc649f,0xffb569,0x42cdc4,0x747af9][j],-.43+j*.175,1.079+.082*Math.sin(j),.385,.168,.33,.239).rotation.z=-.71;
    }
  }

  const tuft=tapered(.47);
  if(kind!==4)for(let i=0;i<3;i++)oval(head,coat,(i-1)*.135,1.15-.045*i,.05,.106,.199,.115,false,tuft).rotation.z=.74;
  oval(head,cream,0,.014,.698,.461,.332,.224);
  oval(head,ink,0,.183,.943,.125,.085,.075,true).rotation.z=Math.PI;
  const shapeMouth=createMouth(head,false);
  return {root,head,ears,eyes,pupils,brows,arms,shapeMouth,kind,wings};
}

function release(group){
  const assets=new Set();
  group.traverse(m=>{if(m.isMesh){assets.add(m.geometry);assets.add(m.material)}});
  for(const resource of assets)resource.dispose();
  group.removeFromParent();
}

export function createFriend(mount,initial){
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(-2,2,2,-2,.1,20);
  camera.position.set(0,.18,7);camera.lookAt(0,.18,0);
  scene.add(new THREE.HemisphereLight(0xffecdd,0xb294de,1.37));
  for(const [color,power,x,y,z] of [[0xfff1de,2.24,-3,5,4],[0xffd598,4.1,2,3,-3],[0xc1daff,.69,4,1,3]]){
    const light=new THREE.DirectionalLight(color,power);light.position.set(x,y,z);scene.add(light);
  }
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  renderer.localClippingEnabled=true;
  const atlas=surfaceAtlas();
  const canvas=renderer.domElement;
  canvas.setAttribute('role','img');canvas.style.cssText='width:100%;height:100%;display:block';
  let rig,code,disposed=false,dirty=true,previous=0,lastMouth=-1,lastPose,lastExpression,lastReduced;
  let phase=0,gesture=0,lastState='',yaw=0,pitch=0,roll=0,joy=0,surprised=0,attention=0;
  let blinkAt=2.3+Math.random()*2,glanceAt=1.4,lookX=0,lookY=0,eyeX=0,eyeY=0;
  let accentAt=-Infinity,nextAccent=0,accentSide=0,width=1,teeth=0;
  function configure(value){
    if(disposed)throw Error('The character has been closed.');
    if(typeof value!=='string'||!/^f1-([0-4][0-4][0-4][0-3][0-2](?:-0[0-2])?|5[0-4][0-4][0-3][0-2][0-3][0-2](?:-[0-3][0-2])?)$/.test(value))throw Error('Invalid 3D style.');
    if(code===value)return;
    const next=build(scene,value,atlas);
    if(rig)release(rig.root);
    const wasHuman=rig?.kind===5;
    code=value;rig=next;dirty=true;
    if(wasHuman!==(rig.kind===5))resize();
    canvas.setAttribute('aria-label','Animated 3D '+['fox','bear','rabbit','dragon','unicorn','human'][rig.kind]);
  }
  function resize(){
    const w=mount.clientWidth,h=mount.clientHeight;
    if(!w||!h)return;
    // Small faces have subpixel lashes, flyaways and lip contours. Render
    // those at a higher sampling density within the existing texture cap.
    const density=rig?.kind===5?2:Math.min(devicePixelRatio||1,1.5);
    const d=Math.min(density,1024/Math.max(w,h));
    renderer.setSize(Math.round(w*d),Math.round(h*d),false);
    const extent=Math.max(2.035,1.68*h/w);
    camera.top=extent;camera.bottom=-extent;camera.left=-extent*w/h;camera.right=-camera.left;
    camera.updateProjectionMatrix();dirty=true;
  }
  function update(state,mouth,reduced,expression='neutral',pose=null,gazeX=0,gazeY=0){
    if(disposed||!mount.clientWidth||!mount.clientHeight)return;
    const now=performance.now(),dt=Math.min(.085,(now-previous)/1000);
    const speaking=state==='speaking',listening=state==='recording'||state==='listening';
    const happy=expression==='happy',surprise=expression==='surprised';
    const open=speaking?(pose==='closed'?0:clamp(mouth)):surprise?.72:0;
    const unchanged=lastState===state&&lastExpression===expression&&lastPose===pose&&lastReduced===reduced;
    if(!dirty&&unchanged&&(
      reduced ? Math.abs(open-lastMouth)<.008 : dt<(speaking||gesture>0?.014:.023)
    ))return;
    // Emphasise the onset of a stronger syllable, leaving quieter passages still.
    if(!reduced&&speaking&&phase>=nextAccent&&open>.44&&lastMouth<=.44){
      accentAt=phase;nextAccent=phase+1.1+Math.random()*1.7;
      accentSide=Math.random()<.5?0:1;
    }
    if(reduced)accentAt=-Infinity;
    previous=now;lastState=state;lastExpression=expression;lastPose=pose;lastMouth=open;lastReduced=reduced;
    dirty=false;
    const {root,head,ears,eyes,pupils,brows,arms,shapeMouth,kind,wings}=rig;
    const human=kind===5;
    if(!reduced)phase+=dt;
    const t=reduced?0:phase;
    // A quick eyelid drop followed by a softer recovery. Sometimes blink twice.
    if(t>blinkAt+.15)blinkAt=t+(Math.random()<.12?.115:2.2+Math.random()*3.3);
    function blink(offset){
      const elapsed=t-blinkAt-offset;
      const lid=clamp(elapsed/(elapsed<0?-.074:.15));
      return reduced?0:1-lid*lid*(3-2*lid);
    }
    const approach=(a,b,rate=9)=>reduced?b:a+(b-a)*(1-Math.exp(-dt*rate));
    const lookingAway=state==='thinking'||state==='transcribing';
    if(t>=glanceAt){
      glanceAt=t+1+Math.random()*2;
      lookX=Math.random()*2-1;lookY=Math.random()*1.4-.7;
    }
    // Eyes find a target first. The head follows with smaller travel,
    // letting each spontaneous glance settle back into eye contact.
    const settle=human?clamp((glanceAt-t)*1.28):1;
    const drift=(listening?.2:speaking?.55:1)*settle;
    const focusX=lookingAway?.89:gazeX/6+drift*lookX*.4;
    const focusY=lookingAway?-.94:gazeY/4+drift*lookY*.44;
    eyeX=reduced?0:approach(eyeX,Math.max(-1,Math.min(1,focusX)),32);
    eyeY=reduced?0:approach(eyeY,Math.max(-1,Math.min(1,focusY)),32);
    const accent=t-accentAt;
    const nod=Math.sin(Math.PI*clamp(accent/.36))**2;
    const beat=Math.sin(Math.PI*clamp(accent/.65))**2;
    yaw=reduced?0:approach(yaw,focusX*.19,6);
    pitch=reduced?0:approach(pitch,(listening?-.093:focusY*.104)+nod*.092,10);
    roll=reduced?0:approach(roll,listening?.127:happy?-.09:focusX*.041,5);
    joy=approach(joy,Number(happy));
    surprised=approach(surprised,Number(surprise));
    attention=approach(attention,Number(listening));
    const breath=Math.sin(t*2.12);
    const tilt=human&&!reduced?.012*breath-.023*joy+.013*attention:0;
    head.rotation.set(pitch+tilt,yaw+(human?.154:0),roll+(human?.034:0));
    root.position.y=-.34+(human?.011:.021)*breath;
    if(human)rig.hem.constant=1.39-root.position.y;
    gesture=reduced?0:Math.max(0,gesture-dt*.79);
    const wave=Math.sin(Math.PI*gesture)**2;

    for(let i=0;i<2;i++){
      const s=i*2-1;
      const emphasis=i===accentSide?beat:0;
      if(!human)ears[i].rotation.z=-s*([.395,.51,.185,1.35,.31][kind]+.065*joy+(reduced?0:.036*Math.sin(t*1.87+i))+.22*wave);
      if(human){
        const eye=eyes[i];
        // Offset the closing lids by a few milliseconds and lift the
        // eyebrows slightly in anticipation of a glance.
        eye.lid.value=Math.max(blink(s*.005),.048+.011*s-.043*attention+.031*beat);
        eye.joy.value=joy;
        eye.surprise.value=surprised;
        eye.gaze.value.set(.249*eyeX-.36*yaw-s*.045-.087,-eyeY*.175+.191*pitch+.045);
      }else{
        eyes[i].scale.y=Math.max(.046,(1-blink(0))*(1-.18*joy+.1*surprised));
        eyes[i].rotation.y=s*.27;
        pupils[i].position.set(eyeX*.015,-eyeY*.01,0);
      }
      if(human){
        const lift=.065*surprised+.028*joy+.028*nod+.023*emphasis
          +.013*open+(i===1?.043*attention:.012*attention);
        brows[i].set(lift+s*.014-.013*eyes[i].lid.value-.021*eyeY,
          -.026-.035*joy-.049*emphasis-.032*attention);
      }else{
        brows[i].position.y=.72+.072*surprised+.041*joy+.035*nod+(i===1?.063*attention:0);
        brows[i].rotation.z=s*(.08-.25*joy-.12*emphasis);
      }
      if(kind===3){
        wings[i].rotation.y=s*(.275+.14*Math.sin(t*2.37)-.26*wave);
        wings[i].rotation.z=s*(.024+.138*wave);
      }
      if(human){
        const {shoulder,elbow,hand}=arms[i];
        const lift=i===1?wave:0;
        shoulder.rotation.z=s*(-.039+.812*lift+.034*emphasis);
        elbow.rotation.order='ZXY';
        elbow.rotation.z=s*(-3.10+1.95*lift+.142*emphasis);
        elbow.rotation.x=.219+.245*lift+.1*emphasis;
        hand.rotation.z=s*(lift*.37*Math.sin(gesture*18)-.14*(1-lift));
        continue;
      }
      arms[i].rotation.x=-.48+(i===1?.99:0)*wave;
      arms[i].rotation.z=s*(.27+emphasis*.32+(i===1?wave*(1.83+.17*Math.sin(gesture*18)):0));
    }
    // Openness already follows the audio envelope. Only ease the shape changes
    // between phonemes, preserving immediate closure on a stop or interruption.
    const targetWidth=surprise||pose==='round' ? .59 : pose==='wide' ? 1.23 : pose==='teeth' ? 1.09 : 1-.12*open;
    width=open?approach(width,targetWidth,25):1;
    teeth=approach(teeth,Number(pose==='teeth'),35);
    shapeMouth(open,width,joy,teeth);
    renderer.render(scene,camera);
  }
  const observer=new ResizeObserver(resize);
  function dispose(){
    if(disposed)return;
    disposed=true;observer.disconnect();if(rig)release(rig.root);
    atlas.dispose();renderer.dispose();renderer.forceContextLoss();canvas.remove();
  }
  try{
    configure(initial);mount.append(canvas);observer.observe(mount);resize();update('idle',0,false);
    return {update,configure,dispose,wave(){if(!lastReduced)gesture=1}};
  }catch(e){dispose();throw e}
}
