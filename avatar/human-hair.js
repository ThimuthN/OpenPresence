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
        float ridge=.026*sin(sweep*16.+2.*sin(t*6.));
        // Fade fine strands when the lock is smaller than a pixel.
        float detail=1.-smoothstep(.016,.081,fwidth(sweep));
        ridge+=detail*(.059*sin(sweep*46.+5.*t)+.049*sin(sweep*89.-4.*t));
        float band=dot(n,normalize(vec3(-.3,.46,.78)))+ridge*.15;
        float light=clamp(.611+.584*band+.087*point.y+ridge,.213,1.47);
        vec3 highlight=mix(vec3(.516,.349,.232),vec3(.292,.269,.341),step(1.5,style));
        float gloss=1.-abs(n.y-.38+ridge*.48+.19*sin(t*11.+f));
        float sheen=pow(max(0.,band),16.)*.364+pow(max(0.,gloss),9.)*.377;
        if(style==1.){
          light=.53+.46*smoothstep(.02,.12,band)+.18*smoothstep(.67,.74,band);
          sheen=smoothstep(.337,.48,sheen)*.51;
        }
        // A broad anisotropic band crosses neighbouring locks. Break
        // its edges up in the fibre direction to avoid a plastic rim.
        float sweepHeight=1.184-.41*point.x*point.x+.114*point.x+ridge*.506;
        float strip=(point.y-sweepHeight)*7.4;
        float bounce=(point.y-.317-.246*point.x+ridge*.4)*5.1;
        float broad=.473*exp(-strip*strip)+.191*exp(-bounce*bounce);
        vec3 color=base*light+highlight*(sheen*.85+broad*(.64+.281*band));
        color*=.56+.44*smoothstep(-.263,.714,point.z);
        // Keep the broad masses darker under the small locks.
        float core=sin(f);
        color*=.916+.179*abs(core);
        float silkLight=pow(max(0.,dot(n,normalize(vec3(.53,.69,-.06)))),3.);
        color+=vec3(.605,.419,.252)*silkLight*smoothstep(.24,1.18,point.y);
        color+=mix(vec3(.24,.239,.332),vec3(.596,.419,.286),smoothstep(-.67,.64,n.x))*pow(1.-abs(n.z),3.21);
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
      const weight=.00085+random()*.00143;
      const tint=base.clone().multiplyScalar(.45+random()*.71);
      if(random()>.45)tint.lerp(shine,.02+random()*.052);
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

export function sculptHair(parent,lockGeometry,hair,cut,accessory,style){
  const head=new THREE.Group();
  head.scale.x=cut===2?.985:cut===0?.951:.965;
  parent.add(head);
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
    const length=long?-1.095:-.457;
    mass(0,.362+length*.38,-.588,.949,long?1.42:.923,.537);
    for(const s of [-1,1]){
      const end=length+s*(long?.077:.037);
      for(let i=0;i<4;i++){
        const x=.873+i*.025;
        const z=.245-i*.156;
        const tip=end+.04*i+.093*Math.sin(i*2+s);
        strand([[s*.24,1.285,.02],[s*.766,1.075,z-.03],[s*x,.576,z],[s*(x+.038+.051*Math.sin(s+i)),.066,z+.088],
          [s*(x-.041+.046*Math.cos(i)),tip*.526,z+.14],[s*(x+.026*s),tip*.868,z+.175],[s*(x-.134),tip,z+.225]],.144+.039*Math.sin(i*1.133),.168);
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
      const drop=end*(s===1?.683:.882);
      strand([[s*.438,1.22,.428],[s*.729,.988,.404],[s*.771,.647,.413],
        [s*.683,.307,.497],[s*.693,.008,.541],[s*.817,drop*.675,.515],
        [s*.769,drop,.531],[s*.594,drop-.107,.544]],.067,.074);
      if(long){
        const bend=s===1?.111:.025;
        strand([[s*.528,1.12,.44],[s*.831,.739,.336],[s*.91,.431,.295],
          [s*(.862-bend),.034,.483],[s*(.756-bend),-.297,.529],
          [s*.739,-.571,.557],[s*.83,-.861,.562],[s*.673,end-.054,.567],
          [s*.499,end+.015,.562]],.114,.114);
        strand([[s*.707,.938,.427],[s*.863,.525,.442],[s*(.804-bend),.05,.536],
          [s*(.682-bend),-.286,.587],[s*.721,-.554,.632],[s*.798,-.693,.619],
          [s*.794,-.84,.618]],.035,.041);
      }
      strand([[s*.821,.94,.293],[s*.948,.493,.242],[s*.975,.203,.315],
        [s*.921,-.166,.365],[s*.991,end*.768,.414],[s*1.027,end*.838,.393]],.025,.031);
      strand(edge.map(([x,y,z],i)=>[x-s*(.094+.056*Math.sin(i)),y+.11,z+.095]),.021,.018);
      strand([[s*.519,1.286,.173],[s*.88,.994,.167],[s*1.003,.529,.114],[s*.981,.286,.118],[s*1.069,-.043,.12]],.021,.025);
    }
    if(style===1){
      for(let i=-3;i<=3;i++){
        const x=i*.183;
        const end=[.547,.73,.681,.667,.804,.756,.542][i+3];
        const wave=i<1?-.118:.134;
        strand([[x*.12+.106,1.421,.032],[x*.728+.054,1.268,.469],[x,.965,.728-.57*x*x],
          [x+wave*.217,end+.131,.788-.64*x*x],[x+wave,end,.789-.63*x*x]],.137,.114);
      }
      strand([[-.215,1.375,.257],[-.124,1.48,.246],[.123,1.462,.268],[.323,1.334,.364]],.028,.034);
      strand([[.051,1.399,.194],[-.181,1.355,.311],[-.45,1.196,.383],[-.665,.829,.43]],.165,.14);
      strand([[.119,1.372,.317],[.041,1.147,.681],[-.227,.817,.787],[-.409,.691,.699]],.051,.047);
      strand([[-.076,1.391,.212],[-.038,1.406,.421],[.267,1.134,.666],[.429,.742,.636]],.038,.035);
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
      strand([[.307,1.181,.38],[.233,1.381,.496],[-.119,1.466,.528],
        [-.594,1.31,.392],[-.888,1.027,.221],[-.932,.787,.234]],.112,.108);
      strand([[.204,1.241,.683],[.116,1.172,.812],[-.228,.907,.847],
        [-.549,.804,.765],[-.771,.711,.527]],.067,.069);
      strand([[.199,1.208,.754],[.021,1.014,.871],[-.319,.843,.864],
        [-.589,.68,.664],[-.644,.519,.571]],.029,.023);
      strand([[.141,1.184,.623],[.085,1.129,.762],[-.08,.895,.86],
        [-.381,.775,.769],[-.553,.569,.641]],.036,.035);
      strand([[.214,1.245,.512],[.462,1.124,.64],[.694,.799,.551],
        [.662,.441,.461],[.541,.293,.489]],.043,.054);
      strand([[.131,1.147,.716],[.028,.906,.778],[-.387,.735,.759],[-.623,.55,.626]],.015,.016);
      strand([[.297,1.233,.612],[.51,.859,.718],[.749,.578,.487],[.639,.081,.428]],.023,.019);
    }
  }else{
    if(style===3){
      // A fitted undercut covers the scalp where the two sweeps part.
      mass(.287,1.146,.309,.269,.171,.241);
      strand([[.431,1.235,.473],[.312,1.415,.544],[.02,1.523,.466],
        [-.273,1.509,.397],[-.549,1.385,.394],[-.778,1.064,.23]],.133,.145);
      strand([[.428,1.226,.507],[.311,1.353,.617],[.005,1.427,.639],
        [-.347,1.372,.549],[-.556,1.257,.497]],.064,.077);
      strand([[.396,1.21,.487],[.291,1.427,.472],[-.096,1.483,.38],
        [-.409,1.378,.467],[-.624,1.238,.39]],.063,.08);
      strand([[.347,1.163,.63],[.122,1.2,.764],[-.193,1.051,.767],
        [-.449,1.02,.68],[-.677,.803,.437]],.075,.071);
      strand([[.411,1.082,.507],[.284,1.041,.663],[-.04,.876,.778],
        [-.386,.859,.691],[-.579,.711,.555]],.061,.068);
      strand([[.302,1.031,.653],[.115,.928,.757],[-.216,.81,.771],
        [-.509,.759,.625]],.013,.016);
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
      // Stagger curls across the crown so the hairline reads as a
      // swept fringe and individual tips fall at different heights.
      for(let i=-5;i<=5;i++){
        const x=i*.143,y=1.317-.713*x*x+.089*Math.cos(i*3.7),z=.45-.395*x*x;
        const curl=.112+.042*Math.sin(i*2.103);
        strand([[x-.106,y-.204,z-.156],[x-.18,y+.046,z+.036],
          [x+.041,y+.094,z+.124],[x+curl,y-.081,z+.16],
          [x+.035,y-.191,z+.226],[x-.085,y-.154,z+.258],[x-.122,y-.284,z+.195]],.146+.039*Math.sin(i*2.61),.158);
      }
      strand([[.356,1.294,.367],[.267,1.239,.694],[.077,1.036,.805],
        [-.186,.961,.758],[-.265,.822,.693],[-.204,.731,.681],[-.158,.762,.684]],.116,.107);
      strand([[-.041,1.337,.531],[-.331,1.29,.746],[-.491,1.131,.636],
        [-.449,.954,.596],[-.571,.852,.554],[-.621,.69,.568]],.105,.09);
      strand([[-.049,1.199,.791],[-.21,1.033,.779],[-.31,.876,.685],[-.278,.746,.739]],.032,.028);
    }
    for(const s of [-1,1]){
      strand([[s*.654,1.076,.251],[s*.809,.902,.265],[s*.751,.533,.249],[s*.713,.226,.247]],.108,.147);
      if(style!==3)strand([[s*.739,1.17,.149],[s*.907,.842,.12],[s*.881,.654,.111],[s*.962,.674,.122]],.091,.112);
    }
  }
  head.add(fibres.finish());
}
