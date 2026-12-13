import * as THREE from 'three';
import {sculptLips} from './human-lips.js';

// The face and the overlays use the same surface coordinates. Keep the
// lashes, glasses and lips seated on the cheeks at oblique viewing angles.
function faceSurface(style){
  const anime=style===1,masculine=style===3;
  const height=anime?.915:masculine?.989:.956;
  const jaw=masculine?-.167:anime?.19:style===2?.068:.089;
  const width=v=>.802*(1+.122*v-jaw*Math.min(v,0)**2);
  const offset=v=>.295*Math.max(-v,0)**3;
  const bell=(x,y)=>Math.exp(-x*x-y*y);
  function relief(x,y){
    const a=Math.abs(x);
    const socket=bell((a-.321)/.214,(y-.273)/.153);
    const cheek=bell((a-.43)/.254,(y-.037)/.197);
    const brow=bell((a-.321)/.218,(y-.45)/.103);
    const chin=bell(a/(masculine?.25:.197),(y+.407)/.121);
    const philtrum=bell(a/.056,(y+.156)/.067);
    const bridge=bell(a/.095,(y-.145)/.247);
    const tip=bell(a/.115,(y+.012)/.089);
    const wing=bell((a-.092)/.049,(y+.041)/.043);
    const dimple=bell((a-.225)/.045,(y+.18)/.045);
    return -.043*socket+.053*cheek+.032*bell(a/.267,(y+.219)/.143)
      +.026*brow+.053*chin-.008*philtrum-.012*dimple
      +(anime?.53:masculine?1.175:1)*(.088*bridge+.114*tip+.038*wing);
  }
  const depth=(x,y)=>{
    const v=(y-.41)/height;
    return offset(v)+.774*Math.sqrt(Math.max(0,1-v*v-(x/width(v))**2))+relief(x,y);
  };
  const geometry=new THREE.SphereGeometry(1,160,126);
  const p=geometry.attributes.position;
  for(let i=0;i<p.count;i++){
    const v=p.getY(i),x=p.getX(i)*width(v),y=.41+v*height,z=p.getZ(i);
    p.setXYZ(i,x,y,.774*z+offset(v)+(z>0?relief(x,y):0));
  }
  geometry.computeVertexNormals();
  return {geometry,depth};
}

const vertex=`
  uniform float jaw;
  uniform float smile;
  varying vec3 point;
  varying vec3 facing;
  void main(){
    point=position;
    facing=normalMatrix*normal;
    float chin=smoothstep(.219,.49,-point.y);
    point.y-=jaw*.046*chin;
    point.z-=jaw*.019*chin;
    point.y+=smile*.017*exp(-34.*pow(abs(abs(point.x)-.429),2.)-64.*point.y*point.y);
    gl_Position=projectionMatrix*modelViewMatrix*vec4(point,1.);
  }
`;

function skinMaterial(skin,style,outfit,cut){
  return new THREE.ShaderMaterial({
    uniforms:{
      jaw:{value:0},smile:{value:0},cut:{value:cut},style:{value:style},
      base:{value:new THREE.Color(skin).convertLinearToSRGB()},
      flushScale:{value:style===3?.26:outfit===1?.344:.531}
    },
    vertexShader:vertex,
    fragmentShader:`
      varying vec3 point;
      varying vec3 facing;
      uniform vec3 base;
      uniform float style,flushScale,cut,smile;
      float bell(vec2 p,vec2 center,vec2 size){
        vec2 d=(p-center)/size;
        return exp(-dot(d,d));
      }
      // Surface-space freckles vary with side and fade into the cheeks.
      // The paint moves with the mesh and never needs separate dot meshes.
      float freckles(vec2 p){
        vec2 grid=p*18.;
        vec2 cell=floor(grid);
        vec2 seed=fract(sin(vec2(dot(cell,vec2(71.3,37.1)),dot(cell,vec2(19.7,86.9))))*546.31);
        float r=length(fract(grid)-.19-.62*seed);
        return (1.-smoothstep(.014,.081+seed.x*.124,r))*smoothstep(.24,.73,seed.y);
      }
      void main(){
        vec3 n=normalize(facing);
        vec2 p=vec2(abs(point.x),point.y);
        float front=smoothstep(.0,.38,point.z);
        float key=dot(n,normalize(vec3(-.68,.73,.852)));
        float wrap=clamp(.54+.46*key,0.,1.);
        float rim=pow(1.-clamp(n.z,0.,1.),2.64);
        float light=.46+.685*wrap;
        if(style==1.)light=mix(light,.828+.176*smoothstep(.388,.72,wrap),.69);
        vec3 color=base*light*vec3(1.,.788+.212*wrap,.757+.243*wrap);
        float flush=(flushScale+.185*smile)*bell(p,vec2(.43,.033),vec2(.211,.155));
        float nose=bell(p,vec2(.01,-.018),vec2(.117,.092));
        float lids=bell(p,vec2(.319,.347),vec2(.254,.118));
        float lip=bell(p,vec2(.024,-.281),vec2(.147,.05));
        float under=bell(p,vec2(.076,-.071+.14*p.x),vec2(.034,.013));
        float fringe=style==1.&&cut<2.? .628 : .94;
        float hair=smoothstep(fringe-.184,fringe+.166,p.y+.328*p.x);
        hair+=smoothstep(.519,.814,p.x)*(cut<2.?.939:.306);
        float shade=bell(p,vec2(.331,.44),vec2(.256,.138));
        float bounce=bell(p,vec2(.413,.079),vec2(.228,.086));
        color*=1.-.188*hair-.144*lids-.127*lip-.073*shade;
        color+=vec3(.055,.042,.029)*bounce;
        color+=vec3(.052,.068,.108)*smoothstep(.195,.941,n.x);
        float grain=fract(sin(dot(point.xy,vec2(97.329,188.379)))*11594.9);
        color+=(grain-.5)*.023;
        color+=vec3(.098,-.128,-.058)*front*(flush+.628*nose+.334*lids);
        color*=1.-.46*under-.15*bell(p,vec2(.01,-.076),vec2(.119,.031));
        float crease=bell(p,vec2(.226,-.178),vec2(.047,.042));
        color*=1.-crease*(.096+.136*smile);
        vec3 h=normalize(vec3(-.291,.388,1.));
        float sheen=pow(max(dot(n,h),0.),31.);
        color+=vec3(1.,.84,.72)*sheen*(.034+.077*nose+.052*flush);
        if(style<2.){
          float spread=bell(p,vec2(.405,.064),vec2(.232,.073));
          color*=1.-front*spread*freckles(point.xy)*.338;
        }
        if(style==2.){
          float cheek=clamp(.138-p.y,0.,1.);
          float seam=p.x+.724*cheek*cheek+.076*pow(abs(p.y-.18),2.);
          float panel=smoothstep(.625,.683,seam);
          color=mix(color,vec3(.174,.189,.231)*light+.159*sheen,panel);
          float circuit=1.-smoothstep(.003,.011,abs(seam-.611));
          color+=vec3(.09,.463,.443)*circuit*smoothstep(-.244,-.091,p.y);
          color+=vec3(.12,.146,.198)*sheen;
        }
        if(style==3.){
          float beard=smoothstep(.241,.438,-p.y+.32*p.x);
          float stubble=.691+.413*grain;
          color=mix(color,color*vec3(.716,.783,.862),beard*stubble);
        }
        color+=rim*mix(vec3(.45,.42,.67),vec3(.99,.69,.42),clamp(n.x+.5,0.,1.))*.36;
        gl_FragColor=vec4(color,1.);
      }
    `
  });
}

function humanEye(head,side,depth,iris,style){
  const anime=style===1;
  const eyeCenter=anime?.339:style===3?.315:.319;
  const geometry=new THREE.PlaneGeometry(2.61,2.87,32,26);
  const points=geometry.attributes.position;
  for(let i=0;i<points.count;i++){
    const u=points.getX(i),v=points.getY(i);
    const x=eyeCenter*side+u*(anime?.231:style===3?.187:.205);
    const y=.268+v*(anime?.172:style===3?.123:.134)+u*.018*side+side*.003;
    const z=depth(x,y)+.012+.046*Math.max(0,1-u*u-v*v);
    points.setXYZ(i,x,y,z);
  }
  const uniforms={
    gaze:{value:new THREE.Vector2()},side:{value:side},style:{value:style},
    lid:{value:0},joy:{value:0},surprise:{value:0},
    iris:{value:new THREE.Color(iris).convertLinearToSRGB()}
  };
  const material=new THREE.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,
    vertexShader:`
      varying vec2 local;
      void main(){
        local=(uv-.5)*vec2(2.61,2.87);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec2 local;
      uniform vec3 iris;
      uniform float side,style,lid,joy,surprise;
      uniform vec2 gaze;
      void main(){
        bool anime=style==1.;
        vec2 uv=local;
        float outer=uv.x*side;
        // The upper lid travels farther than the lower lid. At full
        // closure both curves converge on the same swept lash line.
        float curve=pow(max(0.,1.-uv.x*uv.x),anime?.604:.847);
        float rest=anime?.88:style==3.?.668:.74;
        float up=(rest+.232*surprise-.044*joy-.131*outer+.091*gaze.y+.021*side)*curve;
        float down=(-.658+.162*joy-.095*surprise-.156*outer+.041*gaze.y)*curve;
        float upper=mix(up,-.193*curve,lid);
        float lower=mix(down,-.193*curve,lid);
        float edge=max(uv.y-upper,lower-uv.y);
        float wing=smoothstep(.325,.954,outer);
        vec3 ink=vec3(.115,.059,.079);
        float lash=(.079+.087*wing)*smoothstep(-1.,-.681,outer);
        if(style==3.)lash*=.676;
        if(abs(uv.x)>1.){
          float lift=(outer-1.)*(.692+.4*(outer-1.));
          if(style==3.||outer<1.||outer>1.161)discard;
          float tip=.175*(1.161-outer)/.161;
          float alpha=smoothstep(-.042,.01,uv.y-lift)*(1.-smoothstep(tip-.024,tip+.031,uv.y-lift));
          gl_FragColor=vec4(ink,alpha);
          return;
        }
        if(edge>.0){
          float extent=1.-smoothstep(.78,1.,abs(uv.x));
          if(uv.y>=upper){
            float seam=uv.y-upper;
            float arc=abs(seam-.236*curve-.092-.283*lid);
            float crease=(1.-smoothstep(.015,.086,arc))*.394*extent;
            float shadow=(1.-smoothstep(lash,lash+.295,seam))*.385*extent;
            float fringe=1.-smoothstep(lash-.018,lash+.019,seam);
            gl_FragColor=vec4(mix(vec3(.264,.105,.101),ink,fringe),max(fringe,crease+shadow));
          }else{
            float seam=lower-uv.y;
            float wet=(1.-smoothstep(.0,.119,seam))*.59*extent;
            float line=(1.-smoothstep(.0,.058,seam))*(.37+.398*wing);
            gl_FragColor=vec4(mix(vec3(1.,.822,.73),vec3(.216,.071,.079),line),max(wet,line));
          }
          return;
        }
        // Keep a soft limbal ring and a single directional window
        // reflection. Upper lid shade travels with the lid during a blink.
        vec2 p=uv-gaze;
        p.y+=outer*.123-.064;
        p.x*=anime?1.362:1.512;
        float radius=length(p)/((anime?1.019:.898)+.027*joy);
        float theta=atan(p.y,p.x);
        float ray=.059*sin(theta*29.+sin(theta*16.+radius*4.))+.068*sin(53.*theta-2.*radius);
        vec3 color=iris*(.758-.483*p.y+ray);
        float amber=smoothstep(.439,.561,radius)*(1.-smoothstep(.556,.859,radius));
        color+=vec3(.241,.151,.046)*amber;
        if(style==2.){
          color+=vec3(.092,.627,.635)*(1.-smoothstep(.013,.066,abs(radius-.733)));
          color+=vec3(.07,.289,.278)*smoothstep(.83,1.,sin(theta*26.))*smoothstep(.691,.798,radius);
        }
        color=mix(color,ink*.71,smoothstep(.775,.953,radius));
        color=mix(vec3(.034,.021,.035),color,smoothstep(.42,.511,radius));
        vec3 white=mix(vec3(.759,.564,.516),vec3(.959,.925,.908),pow(curve,.605));
        color=mix(color,white,smoothstep(.923,1.035,radius));
        color*=.49+.51*smoothstep(.0,.612,upper-uv.y);
        vec2 panel=p+gaze*.278-vec2(-.303,.247);
        color+=vec3(.145,.168,.185)*exp(-dot(panel,panel)*3.97);
        panel.x+=panel.y*.239;
        vec2 window=abs(panel*vec2(.76,1.19));
        float glint=length(max(window-.027,0.));
        color+=vec3(1.,.982,.923)*(1.-smoothstep(.049,anime?.137:.112,glint));
        color+=vec3(.51,.63,.75)*(1.-smoothstep(.016,.076,length(p-vec2(.358,-.409))));
        if(anime)color+=vec3(.87,.94,.98)*(1.-smoothstep(.044,.098,length(p-vec2(-.51,.128))));
        float rim=(radius-.716)*11.;
        color+=vec3(.117,.142,.181)*exp(-rim*rim)*smoothstep(.065,.545,-p.y);
        color=mix(color,ink,smoothstep(-.073,.001,uv.y-upper));
        color=mix(color,vec3(.43,.207,.167),.684*smoothstep(-.066,.001,lower-uv.y));
        gl_FragColor=vec4(color,1.);
      }`
  });
  head.add(new THREE.Mesh(geometry,material));
  return uniforms;
}

export function sculptFace(head,{oval,line,lock,group},skin,hair,iris,accessory,style,outfit,cut){
  const {geometry,depth}=faceSurface(style);
  const skinShader=skinMaterial(skin,style,outfit,cut);
  head.add(new THREE.Mesh(geometry,skinShader));
  const eyes=[],brows=[];
  for(const s of [-1,1]){
    eyes.push(humanEye(head,s,depth,iris,style));
    const brow=group(head,s*.345,.501,0);
    const browColor=new THREE.Color(hair).lerp(new THREE.Color(0x342021),style===2?.2:.462).getHex();
    const curve=style===3?
      [[.12,-.034],[.229,-.016],[.372,.009],[.45,.007],[.557,-.037]]:
      [[.127,-.028],[.213,-.005],[.374,.035],[.458,.026],[.551,-.027]];
    lock(brow,browColor,curve.map(([x,y])=>[s*(x-.345),y,depth(x,y+.501)+.026]),style===1?.016:style===3?.034:.023,.014);
    brows.push(brow);
    const ear=group(head,s*.743,.132,-.017);
    ear.rotation.z=-s*.287;
    oval(ear,skin,0,0,0,.123,.181,.107);
    const inner=new THREE.Color(skin).multiply(new THREE.Color(0xd68579)).getHex();
    oval(ear,inner,s*.024,.021,.087,.062,.114,.026);
    line(ear,skin,[[s*.085,.012,.075],[s*.05,.128,.069],[-s*.003,.126,.086],[-s*.009,.071,.089]],.019);
    oval(ear,skin,-s*.011,-.024,.106,.044,.059,.015);
    const jewel=style===2?0x65efea:0xf7ca8a;
    if(style!==3)oval(head,jewel,s*.748,-.002,.118,.037,.042,.028,true);
    if(style===2){
      const seam=[[.626,.051],[.534,.016],[.469,-.019],[.447,-.093]];
      line(head,0x4f363f,seam.map(([x,y])=>[s*x,y,depth(x,y)+.006]),.006);
      oval(head,jewel,s*.447,-.093,depth(.447,-.093)+.012,.019,.019,.012,true);
    }
    if(accessory===1){
      const rim=[];
      for(let i=0;i<=32;i++){
        const a=i*Math.PI/16,x=.349+.281*Math.sin(a),y=.246+.228*Math.cos(a);
        rim.push([s*x,y,.922-.302*x*x]);
      }
      line(head,0x372633,rim,.016);
      line(head,0xa17346,[[s*.621,.315,.799],[s*.731,.286,.46],[s*.819,.22,.115]],.014);
    }
  }
  if(accessory===1)line(head,0xb98659,[[-.08,.277,.923],[0,.308,.926],[.08,.277,.923]],.017);
  const lips=sculptLips(head,style,skin,depth);
  function shapeMouth(open,width,joy,teeth){
    skinShader.uniforms.jaw.value=open*(1-.68*teeth);
    skinShader.uniforms.smile.value=joy;
    lips(open,width,joy,teeth);
  }
  return {eyes,brows,shapeMouth};
}
