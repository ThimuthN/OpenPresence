import * as THREE from 'three';
import {loft,makeCoat,coatMaterial} from './ink-coat.js';
import {makeEye} from './ink-eyes.js';
import {makeWardrobe} from './ink-wardrobe.js';

const clamp=x=>Math.max(0,Math.min(1,x));
const V=THREE.Vector3;
const group=(parent,x,y,z)=>{
  const node=new THREE.Group();
  node.position.set(x,y,z);parent.add(node);
  return node;
};
function stroke(parent,color,points,radius,taper=false){
  const curve=new THREE.CatmullRomCurve3(points.map(p=>new V(...p)));
  const line=new THREE.Mesh(new THREE.TubeGeometry(curve,24,radius,5),new THREE.MeshBasicMaterial({color}));
  if(taper){
    const pos=line.geometry.attributes.position;
    for(let i=0;i<=24;i++){
      const center=curve.getPointAt(i/24),factor=1.23-i/23;
      for(let j=0;j<6;j++){
        const k=6*i+j;
        const p=new V().fromBufferAttribute(pos,k).sub(center).multiplyScalar(factor).add(center);
        pos.setXYZ(k,p.x,p.y,p.z);
      }
    }
  }
  parent.add(line);
  return line;
}
function contact(parent,x,y,w,h,strength){
  const material=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms:{strength:{value:strength}},
    vertexShader:`varying vec2 xy; void main(){ xy=(uv-.5)*2.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`varying vec2 xy; uniform float strength; void main(){ gl_FragColor=vec4(.075,.048,.068,strength*pow(max(0.,1.-dot(xy,xy)),3.)); }`
  });
  const shadow=new THREE.Mesh(new THREE.PlaneGeometry(w,h),material);
  shadow.position.set(x,y,-2);parent.add(shadow);
}
function sculpt(scene){
  const coat=makeCoat(coatMaterial());
  const root=group(scene,-.23,.1,0);
  contact(root,.21,.05,4.14,.61,.32);
  contact(root,.19,.036,2.8,.245,.46);
  const body=group(root,0,0,0);
  coat(body,loft([
    [.082,.04,.03,.27,0],[.14,.74,.49,.27,0],[.36,.88,.66,.27,0],
    [.73,.84,.75,.27,0],[1.15,.684,.62,.15,0],[1.57,.59,.55,-.06,.095],
    [1.95,.55,.52,-.09,.12],[2.24,.335,.33,-.09,.12],[2.39,.02,.03,-.09,.12]
  ]),9200,(d,p,n)=>{
    d.set(n.x*.38,-1,.13);
    return Math.min(p.y*.53,.14+.19*clamp((p.y-.8)*2));
  },p=>{
    const flank=clamp(p.x*3)*Math.exp(-(((p.x-.48-.16*p.y)/.068)**2+((p.y-.56)/.53)**2));
    return .67+.38*clamp(p.y*2.6)-.31*clamp((p.y-1.5)*2)-.57*flank;
  });
  for(const s of [-1,1]){
    const leg=group(root,s*.269-.105,.02,.41);
    contact(root,leg.position.x,.037,.81,.17,.58);
    coat(leg,loft([
      [.012,.045,.04,-.035,.208],[.042,.226,.281,-.03,.23],
      [.152,.245,.294,-.025,.24],[.25,.184,.202,0,.178],
      [.411,.17,.16,0,.14],[.891,.223,.223,s*.04,.113],[1.31,.24,.24,s*.045,.03],
      [1.56,.03,.036,s*.03,0]
    ],p=>{
      const gap=Math.exp(-(((Math.abs(p.x+.028)-.076)/.019)**2));
      if(p.y<.22)p.z-=.029*gap;
    }),2800,(d,p)=>{d.set(.07*s,-1,.11);return p.y<.27?.028:.103},
      p=>{
        const toe=Math.exp(-(((Math.abs(p.x+.028)-.076)/.021)**2));
        return (.716+.45*clamp(1.3-p.y))*(1-.77*toe*clamp((.193-p.y)*20));
      },66,42);
  }
  // A tapered plume follows a curved spine from the haunch to the tip.
  const tail=group(root,.714,.353,-.28);
  const spine=new THREE.CatmullRomCurve3([
    new V(0,.22,0),new V(.385,.013,0),new V(.731,.008,.08),
    new V(1.002,.223,.11),new V(1.047,.609,.135),new V(.879,.838,.19),new V(.702,.816,.21)
  ]);
  coat(tail,(u,v)=>{
    const p=spine.getPoint(v),t=spine.getTangent(v),a=u*Math.PI*2;
    const r=.163*Math.min(1,Math.sqrt((1-v)*8+.001))*(1+.2*Math.sin(v*3));
    return p.add(new V(t.y*Math.sin(a),-t.x*Math.sin(a),Math.cos(a)).multiplyScalar(r));
  },7500,(d,p,n,u,v)=>{d.copy(spine.getTangent(v));return .219},
    p=>.78+.24*clamp(p.y),38,74);

  const head=group(root,-.11,2.554,.32);
  // A wide cheek ruff tapers toward the chin and narrows at the temples.
  coat(head,loft([
    [-.738,.016,.015,0,.1],[-.683,.37,.438,0,.16],[-.515,.694,.638,0,.078],
    [-.279,.855,.756,0,.031],[.041,.912,.811,0,0],[.36,.793,.72,0,-.04],
    [.604,.633,.535,0,-.058],[.728,.391,.346,0,-.06],[.8,.012,.02,0,-.06]
  ]),20300,(d,p,n)=>{
    const x=Math.abs(p.x);
    const face=clamp((n.z-.36)*2.54);
    const sweep=clamp((p.y-.108+.031*Math.sin(11*p.x))*1.91);
    const ruff=clamp((-p.y+.04)*2.06);
    d.set(p.x*(1.21-1.74*ruff)-.34*sweep*face,-.84+1.37*sweep,-.31*sweep);
    return .065+.12*(1-face)+.071*clamp((x-.55)*4)*clamp((.41-p.y)*2)*(1-ruff);
  },(p,n)=>{
    const socket=Math.exp(-(((Math.abs(p.x)-.4)/.27)**2+((p.y-.03)/.23)**2));
    return 1-.59*socket*clamp(n.z)+.08*Math.cos(39*p.x+8*p.y);
  },90,58);
  const ears=[],eyes=[];
  for(const s of [-1,1]){
    const ear=group(head,s*.596,.364,.042);
    ear.scale.set(1.1,.854,1);
    ears.push(ear);
    coat(ear,loft([
      [-.163,.312,.137,0,0],[.102,.389,.195,s*.025,.035],[.36,.317,.143,s*.098,.051],
      [.626,.217,.103,s*.205,.07],[.84,.118,.052,s*.267,.045],[.965,.006,.008,s*.311,.047]
    ],(p,u,v)=>{
      const f=Math.max(0,Math.cos(2*Math.PI*u));
      p.z-=.179*f**4*Math.sin(v*Math.PI);
    }),3450,(d,p,n,u,v)=>{
      d.set(.34*s,1,.13);
      return .049+.077*clamp((v-.78)*5);
    },(p,n,u,v)=>{
      const lining=Math.max(0,Math.cos(2*Math.PI*u))*Math.sin(v*Math.PI)**.42;
      return lining>.673?-(.48+.97*(1-lining)):1.12;
    },54,36);
    eyes.push(makeEye(head,s));
    const cheek=group(head,s*.14,-.298,.729);
    coat(cheek,loft([
      [-.15,.02,.017,0,.035],[-.113,.139,.112,0,.044],[-.02,.206,.17,0,.05],
      [.081,.17,.133,0,.046],[.149,.03,.02,0,.032]
    ]),1140,d=>{d.set(s,-.48,.1);return .059},(p,n)=>1.45-.88*(1-n.z*n.z),32,19);
    for(let j=0;j<4;j++){
      const y=-.278-j*.04,end=1.015+.174*Math.sin(j*1.39);
      stroke(head,0x796f71,[[s*(.219+.02*(j%2)),y,.94],[s*.545,y+.083-j*.034,.985],
        [s*(end*.795),y+.084-j*.078,.93],[s*end,y+.042-j*.124,.781]],.0038,true);
    }
  }
  const chin=group(head,0,-.449,.767);
  coat(chin,loft([
    [-.122,.025,.01,0,0],[-.091,.129,.076,0,.03],[-.031,.199,.087,0,.044],
    [.051,.197,.085,0,.03],[.079,.034,.017,0,.02]
  ]),880,d=>{d.set(0,-1,.24);return .054},(p,n)=>1.22-.65*(1-n.z*n.z),31,17);
  const nose=group(head,0,-.199,.99);
  coat(nose,loft([
    [-.08,.007,.016,0,0],[-.042,.07,.032,0,.024],[.015,.127,.061,0,.016],
    [.059,.113,.052,0,.017],[.073,.04,.024,0,0]
  ]),0,()=>0,()=>1.35,28,13);
  for(const s of [-1,1]){
    stroke(nose,0x110b11,[[s*.041,-.023,.065],[s*.069,.003,.07],[s*.102,.005,.058]],.012);
  }
  stroke(head,0x110b11,[[0,-.246,.996],[0,-.336,.965],[0,-.364,.95]],.01);
  const mouth=new THREE.Mesh(new THREE.PlaneGeometry(.422,.26,22,12),new THREE.ShaderMaterial({
    uniforms:{open:{value:0}},
    vertexShader:`
      varying vec2 lip;
      void main(){
        lip=vec2(uv.x*2.-1.,position.y-.066);
        vec3 p=vec3(position.x,lip.y,.97-.62*position.x*position.x+.154*lip.y);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`,
    fragmentShader:`
      uniform float open;
      varying vec2 lip;
      void main(){
        float x=abs(lip.x);
        float top=-.031*sin(pow(x,.66)*3.0);
        float span=(.017+open*.155)*pow(max(0.,1.-x*x),1.19);
        float depth=top-lip.y;
        if(depth<0.||depth>span)discard;
        float tongue=smoothstep(.59,.77,depth/span-.98*x*x)*smoothstep(.11,.55,open);
        vec3 color=mix(vec3(.025,.013,.023),vec3(.72,.338,.37),tongue);
        gl_FragColor=vec4(color,1.);
      }`
  }));
  head.add(mouth);mouth.position.y=-.368;
  return {head,ears,eyes,tail,body,mouth,chin};
}

function releaseMeshes(root){
  const resources=new Set();
  root.traverse(node=>{if(node.isMesh){resources.add(node.geometry);resources.add(node.material)}});
  resources.forEach(resource=>resource.dispose());
}

export function createInk(mount,code='ink'){
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(-2,2,2,-2,.1,20);
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  camera.position.set(0,2.028,7);
  let head,ears,eyes,tail,body,mouth,chin;
  const canvas=renderer.domElement;
  canvas.style.cssText='width:100%;height:100%;display:block';
  canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Ink, a long-haired black cat');
  let disposed=false,previous=0,phase=0,blinkAt=2.63,flickAt=4.29,flick=0,glanceAt=1.6;
  let glanceX=0,glanceY=0,eyeX=0,eyeY=0,pitch=.012,yaw=.074,roll=.022;
  let smile=0,alertness=0,focus=0,articulation=1,waveAt=-Infinity,accentAt=-Infinity;
  let lastState,lastExpression,lastPose,lastOpen=0,lastReduced;
  function resize(){
    const w=mount.clientWidth,h=mount.clientHeight;
    if(disposed||!w||!h)return;
    const d=Math.min(devicePixelRatio||1,2,1080/Math.max(w,h));
    const width=Math.round(w*d),height=Math.round(h*d);
    if(canvas.width===width&&canvas.height===height&&lastState)return;
    renderer.setSize(width,height,false);
    const span=Math.max(2.228,2.012*h/w);
    camera.top=span;camera.bottom=-span;camera.left=-span*w/h;camera.right=-camera.left;
    camera.updateProjectionMatrix();
    if(lastState)renderer.render(scene,camera);
  }
  function update(state,level,reduced,expression='neutral',pose=null,gazeX=0,gazeY=0){
    if(disposed||!mount.clientWidth||!mount.clientHeight)return;
    const now=performance.now(),dt=Math.min(.085,(now-previous)/1000);
    const speaking=state==='speaking',listening=state==='recording'||state==='listening';
    const thinking=state==='thinking'||state==='transcribing';
    const happy=expression==='happy',surprised=expression==='surprised';
    const open=speaking&&pose!=='closed'?clamp(level):surprised?.63:0;
    if(lastState===state&&expression===lastExpression&&lastPose===pose&&lastReduced===reduced){
      if(reduced?Math.abs(lastOpen-open)<.005:dt<(speaking?.014:.029))return;
    }
    if(reduced){waveAt=-Infinity;accentAt=-Infinity}
    else {
      phase+=dt;
      if(open>.5&&lastOpen<=.5&&speaking&&phase-accentAt>1.45)accentAt=phase;
      if(phase>blinkAt+.184)blinkAt=phase+2.85+Math.random()*4.3;
      if(phase>flickAt+.44){flickAt=phase+2.7+Math.random()*5.2;flick=1-flick}
      if(phase>glanceAt){
        glanceAt=phase+1.3+Math.random()*2.6;
        glanceX=Math.random()-.5;glanceY=Math.random()-.5;
      }
    }
    previous=now;lastState=state;lastExpression=expression;lastPose=pose;lastReduced=reduced;lastOpen=open;
    const ease=(a,b,rate=9)=>reduced?b:a+(b-a)*(1-Math.exp(-rate*dt));
    const pulse=(start,duration)=>Math.sin(Math.PI*clamp((phase-start)/duration))**2;
    const t=reduced?0:phase;
    const attention=listening||speaking ? .26 : 1;
    const x=reduced?0:thinking?.84:gazeX/6+.47*glanceX*attention;
    const y=reduced?0:thinking?-.72:gazeY/4+.33*glanceY*attention;
    const greeting=pulse(waveAt,1.41);
    const blink=reduced?0:pulse(blinkAt-.118,.302);
    const beat=pulse(accentAt,.408);
    eyeX=ease(eyeX,x,27);eyeY=ease(eyeY,y,27);
    alertness=ease(alertness,Number(surprised));
    focus=ease(focus,Number(listening));
    smile=ease(smile,Number(happy));
    pitch=ease(pitch,.012+.142*y-.047*focus+.041*beat-.044*greeting,7);
    yaw=ease(yaw,.074+.238*x,6);
    roll=ease(roll,.022+.13*focus-.115*smile-.128*greeting+.036*x,5);
    head.rotation.set(pitch,yaw,roll);
    const breath=.009*Math.sin(t*2.62);
    body.scale.set(1+breath,1+breath*.8,1);
    head.position.y=2.554+breath;
    tail.rotation.z=.054*Math.sin(t*1.36)+greeting*.16;
    tail.rotation.y=.093*Math.sin(t*.912);
    for(let i=0;i<2;i++){
      const sign=2*i-1,ear=ears[i],eye=eyes[i];
      const twitch=i===flick&&!reduced?pulse(flickAt,.369):0;
      ear.rotation.z=-sign*(.048+.16*twitch-.041*focus+.064*smile+.042*greeting);
      ear.rotation.y=.17*eyeX+sign*.28*twitch;
      eye.lid.value=Math.max(blink,.092*smile+.12*greeting+.036*beat);
      eye.smile.value=smile;
      eye.gaze.value.set(.154*eyeX-sign*.032,-.113*eyeY);
      eye.dilation.value=.565+.135*alertness+.051*focus;
    }
    const width=pose==='round'||surprised ? .593 : pose==='wide' ? 1.15 : pose==='teeth' ? .886 : 1;
    articulation=open?ease(articulation,width,25):1;
    const aperture=open*(pose==='teeth'?.25:1);
    mouth.scale.x=articulation;
    mouth.material.uniforms.open.value=aperture;
    chin.position.y=-.449-.116*aperture;
    renderer.render(scene,camera);
    canvas.dataset.state=state;canvas.dataset.mouth=aperture.toFixed(2);
  }
  const observer=new ResizeObserver(resize);
  let wardrobe;
  function configure(value){
    if(disposed)throw Error('The character has been closed.');
    if(!['ink','ink-00','ink-01','ink-02'].includes(value))throw Error('Invalid Ink style.');
    const style=value==='ink'?'ink-00':value;
    if(canvas.dataset.style===style)return;
    const next=makeWardrobe(style);
    if(wardrobe){body.remove(wardrobe);releaseMeshes(wardrobe);}
    wardrobe=next;
    if(wardrobe)body.add(wardrobe);
    canvas.dataset.style=style;
    canvas.setAttribute('aria-label','Ink, a long-haired black cat'+
      (style==='ink-01'?' in a tuxedo':style==='ink-02'?' in a moonlit cloak':''));
    if(lastState)renderer.render(scene,camera);
  }
  function dispose(){
    if(disposed)return;
    disposed=true;observer.disconnect();
    releaseMeshes(scene);
    renderer.dispose();renderer.forceContextLoss();canvas.remove();
  }
  try{
    ({head,ears,eyes,tail,body,mouth,chin}=sculpt(scene));
    configure(code);
    mount.append(canvas);
    observer.observe(mount);resize();update('idle',0,true);
    return {
      update,dispose,configure,
      wave(){if(!lastReduced)waveAt=phase}
    };
  }catch(error){dispose();throw error}
}
