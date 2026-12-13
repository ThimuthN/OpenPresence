import * as THREE from 'three';

// Anisotropic ribbons follow each authored lock. Fine lines run lengthwise
// through the highlights rather than swimming across the surface in motion.
function silk(hair,style){
  return new THREE.ShaderMaterial({
    side:THREE.DoubleSide,
    uniforms:{base:{value:new THREE.Color(hair).convertLinearToSRGB()},style:{value:style}},
    vertexShader:`
      varying vec2 coords;
      varying vec3 surface,point;
      void main(){
        coords=uv;
        surface=normalMatrix*normal;
        point=position;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec2 coords;
      varying vec3 surface,point;
      uniform vec3 base;
      uniform float style;
      void main(){
        vec3 n=normalize(surface);
        if(n.z<0.)n=-n;
        float f=coords.x*6.283185;
        float t=coords.y;
        float sweep=f+.067*sin(5.*t+.7*cos(4.*f));
        float ridge=.042*sin(sweep*16.+2.*sin(t*6.));
        // Fade fine strands when the lock is smaller than a pixel.
        float detail=1.-smoothstep(.016,.081,fwidth(sweep));
        ridge+=detail*(.083*sin(sweep*46.+5.*t)+.091*sin(sweep*89.-4.*t));
        float band=dot(n,normalize(vec3(-.3,.46,.78)))+ridge*.15;
        float light=clamp(.744+.473*band+.11*point.y+ridge,.30,1.52);
        vec3 highlight=mix(vec3(.315,.244,.213),vec3(.178,.285,.37),step(1.5,style));
        float gloss=1.-abs(n.y-.38+ridge*.48+.19*sin(t*11.+f));
        float sheen=pow(max(0.,band),16.)*.364+pow(max(0.,gloss),9.)*.377;
        if(style==1.){
          light=.53+.46*smoothstep(.02,.12,band)+.18*smoothstep(.67,.74,band);
          sheen=smoothstep(.337,.48,sheen)*.51;
        }
        vec3 color=base*light+highlight*sheen;
        color*=.65+.35*smoothstep(-.263,.714,point.z);
        color+=mix(vec3(.24,.239,.332),vec3(.65,.478,.296),step(0.,n.x))*pow(1.-abs(n.z),3.21);
        gl_FragColor=vec4(color,1.);
      }`
  });
}

// Individual fibres share one draw call. Sampling the same centre lines
// as the solid locks keeps them aligned through every change of head pose.
function groom(hair){
  const positions=[],colors=[],indices=[];
  const base=new THREE.Color(hair),shine=new THREE.Color(0xe0b8a6);
  let seed=370;
  function random(){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    return seed/4294967296;
  }
  function sweep(curve,width,depth){
    const steps=32;
    const path=curve.getPoints(steps);
    const axis=path.map((_,i)=>{
      const v=curve.getTangent(i/steps);
      return new THREE.Vector3(-v.y,v.x,0).normalize();
    });
    for(let j=0;j<19;j++){
      const loose=j<4;
      const angle=loose?(j%2)*Math.PI:random()*Math.PI;
      const phase=random()*Math.PI*2;
      const weight=.001+random()*.0021;
      const tint=base.clone().multiplyScalar(.45+random()*.71);
      if(random()>.45)tint.lerp(shine,.032+random()*.113);
      for(let i=0;i<=steps;i++){
        const t=i/steps;
        const taper=Math.sin(Math.PI*t);
        const radius=.018+Math.pow(taper,.56)*(1.26-.59*t);
        const a=angle+Math.sin(phase+t*5.)*.14;
        const bow=loose?.024+.019*Math.sin(phase+t*6):.008;
        const offset=(width*radius+bow*taper)*Math.cos(a);
        const z=path[i].z+depth*radius*Math.sin(a)+taper*.015;
        const w=weight*Math.sqrt(taper);
        const b=positions.length/3;
        for(const side of [-1,1]){
          const d=offset+side*w;
          positions.push(path[i].x+axis[i].x*d,path[i].y+axis[i].y*d,z);
          colors.push(tint.r,tint.g,tint.b);
        }
        if(i)indices.push(b-2,b-1,b,b,b-1,b+1);
      }
    }
  }
  function finish(){
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
    geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
    geometry.setIndex(indices);
    const material=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide});
    return new THREE.Mesh(geometry,material);
  }
  return {sweep,finish};
}

export function sculptHair(head,lockGeometry,hair,cut,accessory,style){
  const material=silk(hair,style);
  const fibres=groom(hair);
  function strand(coords,width,depth){
    const path=new THREE.CatmullRomCurve3(coords.map(p=>new THREE.Vector3(...p)));
    head.add(new THREE.Mesh(lockGeometry(path,width,depth),material));
    if(width>.04)fibres.sweep(path,width,depth);
  }
  function mass(x,y,z,w,h,d){
    const mesh=new THREE.Mesh(new THREE.SphereGeometry(1,56,38),material);
    mesh.position.set(x,y,z);mesh.scale.set(w,h,d);head.add(mesh);
  }
  mass(0,.571,-.176,.888,.925,.808);
  if(accessory===2){
    mass(-.088,1.443,-.19,.375,.316,.36);
    for(let i=-1;i<=1;i++){
      const y=1.452+i*.124;
      strand([[-.411,y-.104,-.1],[-.22,y+.118,.162],[.148,y+.02,.19],[.265,y-.12,.053]],.092,.078);
    }
  }
  if(cut!==2){
    const long=cut===0;
    const end=long?-1.095:-.457;
    mass(0,.362+end*.38,-.588,.949,long?1.42:.923,.537);
    for(const s of [-1,1]){
      for(let i=0;i<4;i++){
        const x=.873+i*.025;
        const z=.245-i*.156;
        const tip=end+.039*i;
        strand([[s*.24,1.285,.02],[s*.766,1.075,z-.03],[s*x,.576,z],[s*(x+.05),.066,z+.088],
          [s*(x-.05),tip*.526,z+.14],[s*(x-.008),tip*.868,z+.175],[s*(x-.115),tip,z+.225]],.15,.173);
      }
      if(long){
        for(let j=0;j<3;j++){
          const x=.772-j*.154,z=-.169-j*.039;
          strand([[s*.613,.853,z],[s*x,.421,z+.035],[s*(x-.035),-.105,z],
            [s*x,-.454,z+.023],[s*(x-.102),-.898,z+.095]],.133,.13);
        }
      }
      const edge=[[s*.47,1.192,.384],[s*.727,.913,.36],[s*.853,.537,.218],[s*.777,.21,.27],
        [s*.805,-.095,.354],[s*.846,end*.675,.444],[s*.668,end,.498]];
      strand(edge,.118,.133);
      // A loose S curl breaks the outline on each side of the jaw.
      const drop=end*(s===1?.721:.914);
      strand([[s*.438,1.22,.428],[s*.729,.988,.404],[s*.771,.647,.413],
        [s*.683,.307,.497],[s*.693,.008,.541],[s*.817,drop*.675,.515],
        [s*.769,drop,.531],[s*.594,drop-.107,.544]],.067,.074);
      strand([[s*.821,.94,.293],[s*.948,.493,.242],[s*.975,.203,.315],
        [s*.921,-.166,.365],[s*.991,end*.768,.414],[s*1.027,end*.838,.393]],.025,.031);
      strand(edge.map(([x,y,z],i)=>[x-s*(.094+.056*Math.sin(i)),y+.11,z+.095]),.021,.018);
      strand([[s*.519,1.286,.173],[s*.88,.994,.167],[s*1.003,.529,.114],[s*.981,.286,.118],[s*1.069,-.043,.12]],.021,.025);
    }
    if(style===1){
      for(let i=-3;i<=3;i++){
        const x=i*.195;
        const end=.732-.048*Math.cos(i*3)-.018*Math.abs(i);
        strand([[x*.12,1.421,.032],[x*.728,1.268,.469],[x,.965,.71-.57*x*x],
          [x-.027,end+.131,.763-.64*x*x],[x-.073,end,.782-.63*x*x]],.133,.091);
      }
      strand([[-.08,1.352,.17],[-.17,1.535,.117],[.082,1.592,.11],[.173,1.506,.104]],.026,.024);
    }else{
      strand([[.257,1.245,.25],[-.059,1.386,.382],[-.593,1.224,.428],[-.849,.986,.263],[-.916,.381,.231]],.168,.165);
      strand([[.227,1.245,.378],[-.134,1.215,.636],[-.57,.905,.619],[-.741,.676,.46],[-.798,.167,.224]],.202,.155);
      strand([[.223,1.24,.451],[.081,1.039,.708],[-.402,.813,.745],[-.661,.677,.552],[-.765,.412,.334]],.103,.09);
      strand([[.238,1.286,.485],[.157,1.145,.681],[-.207,.873,.798],
        [-.484,.809,.723],[-.611,.643,.568]],.063,.052);
      strand([[.303,1.297,.469],[.042,1.421,.481],[-.367,1.336,.523],
        [-.724,1.147,.451],[-.849,.934,.297]],.037,.032);
      strand([[.188,1.181,.456],[.39,1.124,.589],[.683,.871,.534],[.768,.526,.329],[.79,.238,.331]],.176,.147);
      strand([[.214,1.242,.364],[.431,1.312,.382],[.806,1.031,.26],[.952,.514,.191]],.161,.171);
      strand([[.131,1.147,.716],[.028,.906,.778],[-.387,.735,.759],[-.623,.55,.626]],.015,.016);
      strand([[.297,1.233,.612],[.51,.859,.718],[.749,.578,.487],[.639,.081,.428]],.023,.019);
    }
  }else{
    if(style===3){
      strand([[.441,1.144,.363],[.218,1.304,.487],[-.243,1.392,.381],
        [-.607,1.202,.414],[-.814,.83,.159]],.14,.16);
      strand([[.471,1.092,.339],[.128,1.176,.629],[-.38,1.204,.598],
        [-.71,.965,.372],[-.812,.527,.178]],.169,.128);
      strand([[.421,1.041,.402],[.073,1.072,.728],[-.41,1.029,.652],[-.733,.826,.366]],.084,.058);
      strand([[.286,1.061,.514],[.056,1.023,.693],[-.243,.961,.728],[-.606,.968,.538]],.036,.024);
      strand([[.468,1.148,.379],[.638,1.061,.452],[.767,.873,.304],[.776,.438,.116]],.118,.147);
      strand([[.302,1.177,.527],[.02,1.048,.746],[-.356,.923,.703],
        [-.582,.894,.549],[-.681,.817,.416]],.059,.037);
      strand([[.381,1.126,.52],[.23,1.203,.605],[.057,1.232,.656],
        [-.201,1.231,.665],[-.298,1.225,.654]],.035,.024);
      strand([[.275,1.228,.562],[.029,1.366,.554],[-.336,1.402,.515],
        [-.611,1.274,.39],[-.737,1.139,.319]],.056,.059);
      strand([[.415,1.118,.454],[.573,1.035,.533],[.782,.716,.284]],.049,.061);
    }else{
      // Layered curls follow the crown and sweep away from the cheekbones.
      for(let i=-5;i<=5;i++){
        const x=i*.146,y=1.317-.69*x*x,z=.441-.424*x*x;
        strand([[x-.016,y-.128,z-.18],[x-.133,y+.062,z+.036],
          [x+.052,y+.066,z+.129],[x+.114,y-.091,z+.17],
          [x+.067,y-.188,z+.262],[x-.041,y-.156,z+.278],[x-.037,y-.272,z+.241]],.144,.126);
      }
    }
    for(const s of [-1,1]){
      strand([[s*.654,1.076,.251],[s*.829,.902,.265],[s*.783,.537,.249],[s*.719,.228,.247]],.108,.147);
      if(style!==3)strand([[s*.739,1.17,.149],[s*.907,.842,.12],[s*.881,.654,.111],[s*.962,.674,.122]],.091,.112);
    }
  }
  head.add(fibres.finish());
}
