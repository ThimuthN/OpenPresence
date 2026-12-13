import * as THREE from 'three';
import {ParametricGeometry} from 'three/addons/geometries/ParametricGeometry.js';

const V=THREE.Vector3;
const {sin,cos,pow,PI}=Math;
const mix=(a,b,t)=>a+(b-a)*t;
const sides=[-1,1];

// Match the coat's display-space lighting. Velvet picks up the cool window
// along grazing edges. The gold reflects a warm key and two narrow softboxes.
function finish(color,sheen=0,metal=false){
  return new THREE.ShaderMaterial({
    side:THREE.DoubleSide,
    uniforms:{dye:{value:new V(...color)},sheen:{value:sheen},metal:{value:metal}},
    vertexShader:`
      varying vec3 axis,p;
      void main(){
        p=position;
        axis=normalMatrix*normal;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec3 axis,p;
      uniform vec3 dye;
      uniform float sheen;
      uniform bool metal;
      void main(){
        vec3 n=normalize(axis);
        if(n.z<0.)n=-n;
        vec3 light=normalize(vec3(-.69,.92,.56));
        float key=max(0.,dot(n,light));
        float rim=pow(1.-n.z,2.);
        vec3 halfVector=normalize(light+vec3(0.,0.,1.));
        float shine=max(0.,dot(n,halfVector));
        vec3 c;
        if(metal){
          vec3 r=reflect(vec3(0.,0.,-1.),n);
          float band=r.y+.36*r.x;
          float sky=smoothstep(-.38,.04,band);
          float strip=1.-smoothstep(.07,.19,abs(band-.39));
          float glint=1.-smoothstep(.014,.055,abs(r.x-.48+.35*r.y));
          float polish=.5+.5*sin(32.*p.x+17.*p.y);
          c=mix(vec3(.42,.23,.08),dye,.23+.67*sky)+vec3(.16,.15,.12)*key;
          c+=vec3(.53,.58,.63)*(strip+.48*glint+.33*rim+.85*pow(shine,45.));
          c*=.875+.22*polish;
        }else{
          vec2 weave=p.xy*vec2(213.,187.);
          float grain=fract(52.982*fract(dot(floor(weave),vec2(.06711,.00584))))-.5;
          float thread=sin((weave.x-weave.y)*1.84)*sin((weave.x+weave.y)*.89);
          c=dye*(.63+.67*key+.075*grain+.025*thread);
          c+=vec3(.65,.74,1.)*(.11*rim+.2*sheen*pow(shine,19.));
          c+=dye*.35*sheen*pow(shine,7.);
          c*=1.-.29*smoothstep(1.51,1.91,p.y);
          // Soft occlusion beneath the neckwear, in the same space as the folds.
          float neck=(1.-smoothstep(.09,.175,abs(p.y-1.421)))*(1.-smoothstep(.34,.414,abs(p.x)));
          c*=1.-.35*neck*(1.-smoothstep(.87,.924,p.z));
        }
        gl_FragColor=vec4(c,1.);
      }`
  });
}

function mesh(parent,geometry,material,x=0,y=0,z=0){
  const part=new THREE.Mesh(geometry,material);
  part.position.set(x,y,z);
  parent.add(part);
  return part;
}
function panel(parent,material,surface,across=24,down=16){
  const geometry=new ParametricGeometry((u,v,p)=>p.copy(surface(u,v)),across,down);
  return mesh(parent,geometry,material);
}
function piping(parent,material,radius,curve){
  const points=Array.from({length:33},(_,i)=>curve(i/32));
  mesh(parent,new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points),48,radius,7,false),material);
}

// Front envelope clears the coat and both forelegs. The panels, rolled edges
// and seams all use this same chest surface and move with the breathing rig.
function chest(x,y){
  return .868-.099*(y-.75)-.362*pow(Math.abs(x)/.77,4);
}

function dinnerJacket(root){
  const wool=finish([.087,.102,.147],.25);
  const satin=finish([.137,.157,.197],.75);
  const edge=finish([.245,.255,.291],.54);
  const shirt=finish([.806,.79,.745],.04);
  const collar=finish([.984,.96,.908],.08);
  const silk=finish([.492,.086,.157],.61);
  const burgundy=finish([.291,.029,.084],.55);
  const stud=finish([.949,.705,.298],0,true);
  function jacket(u,v){
    const a=(u*2-1)*1.55, t=sin(a);
    const x=(.594+.092*sin(PI*v*.84)+.012*v)*t;
    const y=mix(1.829-.358*pow(t,6),.70+.176*sin(PI*t*.56)**2+.152*pow(t,10),v);
    const fold=(.017*cos(19*t-1.7*v)+.009*sin(31*t-3*v))*sin(PI*v);
    return new V(x,y,chest(x,y)-.018+fold-.193*pow(t,12));
  }
  panel(root,wool,jacket,72,26);
  piping(root,satin,.007,t=>jacket(t,.977));
  panel(root,shirt,(u,v)=>{
    const x=(2*u-1)*(.315-.284*v);
    const y=1.778-.972*v;
    const pleats=.003*cos(96*x)*Math.max(0,1-Math.abs(y-1.05)*2.8);
    return new V(x,y,chest(x,y)+.015+pleats);
  },60,18);
  panel(root,collar,(u,v)=>{
    const x=.081*(u-.5), y=1.367-.539*v;
    return new V(x,y,chest(x,y)+.022+.004*sin(PI*u));
  },8,8);
  for(const y of [1.16,.99]){
    const z=chest(0,y)+.034;
    const button=mesh(root,new THREE.SphereGeometry(.035,24,12),wool,0,y,z);
    button.scale.z=.69;
    mesh(root,new THREE.TorusGeometry(.032,.005,6,22),stud,0,y,z+.012);
  }
  for(const s of sides){
    // Two joined cuts give the jacket a sharply notched satin lapel.
    function lapel(u,v){
      const y=1.492-.731*v+.032*u*(1-v);
      const inner=.247*(1-v);
      const outer=.024+.558*(1-v)+.125*sin(PI*v);
      const x=s*mix(inner,outer,u);
      return new V(x,y,chest(x,y)+.034+.064*sin(u*PI)*(1-v)+.012*u);
    }
    panel(root,satin,lapel);
    piping(root,edge,.007,t=>lapel(.98,t));
    panel(root,satin,(u,v)=>{
      const x=s*mix(.32+.056*v,.517+.034*v,u);
      const y=1.72-.257*v+.086*u*v;
      return new V(x,y,chest(x,y)+.036+.046*sin(PI*u));
    });
    panel(root,collar,(u,v)=>{
      const x=s*mix(.008+.33*v,.466-.128*v,u);
      const y=mix(1.607+.128*u,1.223,v);
      return new V(x,y,chest(x,y)+.085+.037*sin(PI*u));
    });
    // Broad outer loops fold under at the rim. Radial creases gather into
    // the knot instead of extending as flat triangles across the chest.
    function loop(u,v){
      const t=v*2-1;
      const x=s*(.038+u*(.344-.023*t*t-.014*pow(t,8)));
      const y=1.452+t*(.063+.099*u-.033*pow(u,9))+.012*u;
      const fold=.034*cos(1.79*PI*t+.25*s+.44*u)*(.85-.60*u);
      const z=.966+.067*sin(.8*PI*u)+fold-.06*t*t-.038*pow(u,10);
      return new V(x,y,z);
    }
    panel(root,burgundy,(u,v)=>{
      const p=loop(u,v);
      return p.set(p.x*1.042,p.y-.026,p.z-.05);
    });
    panel(root,silk,loop,24,30);
    piping(root,burgundy,.009,t=>loop(1,t));
  }
  panel(root,silk,(u,v)=>{
    const t=2*v-1,a=2*PI*u;
    const width=.087+.014*t*t-.021*pow(t,8);
    return new V(width*sin(a)+.004*t,1.454+.094*t,1.013+.082*cos(a)-.023*t*t);
  });
}

function medallion(root,gold){
  const enamel=finish([.051,.081,.184],.54);
  const center=1.268;
  const disk=mesh(root,new THREE.CylinderGeometry(.196,.189,.055,56),enamel,0,center,1.003);
  disk.rotation.x=PI/2;
  mesh(root,new THREE.TorusGeometry(.184,.015,12,60),gold,0,center,1.033);
  mesh(root,new THREE.TorusGeometry(.159,.0035,6,48),gold,0,center,1.031);
  mesh(root,new THREE.TorusGeometry(.043,.012,10,24),gold,0,1.479,1.015);
  const outer=.126,inner=.108,shift=.062;
  const cross=(outer*outer-inner*inner+shift*shift)/(2*shift);
  const a=Math.acos(cross/outer),b=Math.acos((cross-shift)/inner);
  const crescent=new THREE.Shape();
  crescent.absarc(0,0,outer,a,2*PI-a,false);
  crescent.absarc(shift,0,inner,-b,b,true);
  const bevel={depth:.016,bevelSize:.007,bevelThickness:.008,bevelSegments:3,curveSegments:28};
  mesh(root,new THREE.ExtrudeGeometry(crescent,bevel),gold,-.007,center,1.033).rotation.z=.38;
  const star=new THREE.Shape();
  for(let i=0;i<8;i++){
    const angle=PI*i/4,r=i%2?.016:.049;
    const x=sin(angle)*r,y=cos(angle)*r*1.23;
    if(!i)star.moveTo(x,y);else star.lineTo(x,y);
  }
  star.closePath();
  mesh(root,new THREE.ExtrudeGeometry(star,{...bevel,bevelSize:.003}),gold,.065,center+.026,1.036);
}

function moonCloak(root){
  const velvet=finish([.079,.117,.257],.48);
  const lining=finish([.142,.217,.435],.68);
  const gold=finish([.996,.737,.335],0,true);
  const thread=finish([.718,.522,.238],.69);
  for(const s of sides){
    const right=s>0;
    function drape(u,v){
      const inner=.032+(right?.534:.467)*pow(v,1.32);
      const width=.686+(right?.671:.109)*v;
      const x=s*mix(inner,width,sin(u*PI/2));
      const hem=(right?.435:.713)-(right?.187:.133)*sin(u*PI)**2+.009*sin(5*PI*u)**2;
      const y=mix(1.50+.241*u,hem,v);
      const ripple=(.019+.057*v)*sin(16*u-.47*v);
      const z=.823+.13*v+ripple-.548*pow(u,2.93)-.055*v*u;
      return new V(x,y,z);
    }
    panel(root,velvet,drape,54,32);
    piping(root,thread,.011,t=>drape(.011,t*.976));
    piping(root,thread,.009,t=>drape(t,.976));
    // Four-point embroidery sits just above the velvet on each fold.
    const stars=right?[[.219,.61,.043],[.345,.73,.021],[.46,.538,.016],[.565,.767,.036]]:
      [[.195,.612,.032],[.39,.79,.016]];
    for(const [u,v,size] of stars){
      const center=drape(u,v), tangent=drape(u+.002,v).sub(center).normalize();
      const normal=tangent.clone().cross(drape(u,v+.002).sub(center)).normalize();
      if(normal.z<0)normal.negate();
      const up=new V().crossVectors(normal,tangent);
      panel(root,thread,(t,r)=>{
        const a=t*2*PI;
        return center.clone().addScaledVector(normal,.01+.005*(1-r))
          .addScaledVector(tangent,size*r*sin(a)**3).addScaledVector(up,size*1.39*r*cos(a)**3);
      },20,3);
    }
    function lapel(u,v){
      const x=s*(.009+(.571+.137*u)*v);
      const y=1.439+.058*u+(.394*u-.117)*v-.034*sin(PI*v);
      const fullness=.047*sin(u*PI)+.016*cos(u*4*PI);
      return new V(x,y,1.003-.188*pow(v,4)+fullness-.093*sin(v*PI));
    }
    panel(root,lining,lapel,20,36);
    piping(root,gold,.009,t=>lapel(.018,t));
    piping(root,thread,.012,t=>lapel(.948,t));
  }
  medallion(root,gold);
}

export function makeWardrobe(style){
  if(style==='ink-00')return null;
  const garment=new THREE.Group();
  garment.position.x=-.089;
  if(style==='ink-01')dinnerJacket(garment);
  else moonCloak(garment);
  return garment;
}
