import * as THREE from 'three';
import {sculptLips} from './human-lips.js';

// The face and the overlays use the same surface coordinates. Keep the
// lashes, glasses and lips seated on the cheeks at oblique viewing angles.
function faceSurface(anime,masculine){
  const width=y=>.81*(1+.12*y-(masculine?-.115:anime?.17:.032)*Math.min(y,0)**2);
  const offset=y=>.27*Math.max(-y,0)**3;
  const bell=(x,y)=>Math.exp(-x*x-y*y);
  function relief(x,y){
    const a=Math.abs(x);
    const socket=bell((a-.341)/.229,(y-.283)/.174);
    const cheek=bell((a-.441)/.213,(y-.064)/.151);
    const brow=bell((a-.332)/.206,(y-.462)/.068);
    const chin=bell(a/.186,(y+.35)/.099);
    const philtrum=bell(a/.042,(y+.105)/.06);
    const bridge=bell(a/.087,(y-.19)/.228);
    const tip=bell(a/.107,(y-.029)/.087);
    const wing=bell((a-.085)/.044,(y-.008)/.038);
    return -.058*socket+.06*cheek+.027*bell(a/.275,(y+.19)/.136)
      +.022*brow+.041*chin-.007*philtrum
      +(anime?.47:1)*(.068*bridge+.102*tip+.03*wing);
  }
  const depth=(x,y)=>{
    const v=(y-.41)/.907;
    return offset(v)+.774*Math.sqrt(Math.max(0,1-v*v-(x/width(v))**2))+relief(x,y);
  };
  const geometry=new THREE.SphereGeometry(1,160,126);
  const p=geometry.attributes.position;
  for(let i=0;i<p.count;i++){
    const v=p.getY(i),x=p.getX(i)*width(v),y=.41+v*.907,z=p.getZ(i);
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
    uniforms:{jaw:{value:0},smile:{value:0},cut:{value:cut},base:{value:new THREE.Color(skin).convertLinearToSRGB()},style:{value:style},flushScale:{value:style===3?.28:outfit===1?.36:.58}},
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
      void main(){
        vec3 n=normalize(facing);
        vec2 p=vec2(abs(point.x),point.y);
        float front=smoothstep(.0,.38,point.z);
        float key=dot(n,normalize(vec3(-.59,.79,.77)));
        float wrap=clamp(.54+.46*key,0.,1.);
        float rim=pow(1.-clamp(n.z,0.,1.),2.44);
        float light=style==1.?mix(.798,1.,smoothstep(.399,.655,wrap)):.424+.699*wrap;
        vec3 color=base*light;
        color*=vec3(1.,.83+.17*wrap,.78+.22*wrap);
        float flush=(flushScale+.11*smile)*bell(p,vec2(.438,.067),vec2(.198,.131));
        float nose=bell(p,vec2(.012,.035),vec2(.108,.095));
        float lids=bell(p,vec2(.337,.335),vec2(.249,.129));
        float lip=bell(p,vec2(.012,-.22),vec2(.159,.061));
        float under=bell(p,vec2(.073,-.012),vec2(.035,.014));
        float fringe=style==1.&&cut<2.? .59 : .93;
        float hair=smoothstep(fringe-.21,fringe+.18,p.y+.34*p.x);
        hair+=smoothstep(.565,.823,p.x)*(cut<2.?.84:.29);
        float shade=bell(p,vec2(.347,.46),vec2(.24,.107));
        float bounce=bell(p,vec2(.379,.106),vec2(.265,.068));
        color*=1.-.175*hair-.21*lids-.16*lip-.098*shade;
        color+=vec3(.046,.028,.03)*bounce;
        color+=vec3(.045,.042,.068)*smoothstep(.141,.852,n.x);
        float grain=fract(sin(dot(point.xy,vec2(97.329,188.379)))*11594.9);
        color+=(grain-.5)*.019;
        color+=vec3(.092,-.109,-.069)*front*(flush+.61*nose+.42*lids);
        color*=1.-.342*under-.143*bell(p,vec2(.013,-.037),vec2(.117,.029));
        float crease=bell(p,vec2(.209,-.133),vec2(.032,.027));
        color*=1.-crease*(.078+.153*smile);
        vec3 h=normalize(vec3(-.26,.41,1.));
        float sheen=pow(max(dot(n,h),0.),34.);
        color+=vec3(1.,.84,.72)*sheen*(.046+.12*nose+.049*flush);
        if(style==2.){
          float panel=smoothstep(.624,.63,p.x+.38*max(-p.y,0.));
          color=mix(color,vec3(.14,.18,.22)*light+.24*sheen,panel);
          color+=vec3(.16,.83,.72)*(1.-smoothstep(.002,.008,abs(p.x+.38*max(-p.y,0.)-.599)));
          color+=vec3(.12,.17,.2)*sheen;
        }
        if(style==3.){
          float beard=smoothstep(.218,.398,-p.y+.26*p.x);
          color=mix(color,color*vec3(.779,.846,.925),beard*(.737+.37*grain));
        }
        color+=rim*mix(vec3(.45,.42,.67),vec3(.99,.69,.42),clamp(n.x+.5,0.,1.))*.47;
        gl_FragColor=vec4(color,1.);
      }
    `
  });
}

function humanEye(head,side,depth,iris,style){
  const anime=style===1;
  const eyeCenter=anime?.351:.324;
  const geometry=new THREE.PlaneGeometry(2.61,2.87,32,26);
  const points=geometry.attributes.position;
  for(let i=0;i<points.count;i++){
    const u=points.getX(i),v=points.getY(i);
    const x=eyeCenter*side+u*(anime?.233:style===3?.198:.22);
    const y=.267+v*(anime?.185:style===3?.142:.151)+u*.023*side+side*.004;
    const z=depth(x,y)+.013+.063*Math.max(0,1-u*u-v*v);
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
        float curve=pow(max(0.,1.-uv.x*uv.x),anime?.56:.711);
        float up=(.88+.142*surprise-.092*joy+.044*outer)*curve;
        float down=(-.721+.308*joy-.06*surprise-.065*outer)*curve;
        float upper=mix(up,-.193*curve,lid);
        float lower=mix(down,-.193*curve,lid);
        float edge=max(uv.y-upper,lower-uv.y);
        float wing=smoothstep(.325,.954,outer);
        vec3 ink=vec3(.087,.049,.072);
        float lash=(.058+.067*wing)*smoothstep(-1.,-.74,outer);
        if(abs(uv.x)>1.){
          float lift=(outer-1.)*.983;
          if(style==3.||outer<1.||outer>1.19||uv.y<lift||uv.y>lift+.14*(1.19-outer)/.19)discard;
          gl_FragColor=vec4(ink,1.);
          return;
        }
        if(edge>.0){
          float extent=1.-smoothstep(.78,1.,abs(uv.x));
          if(uv.y>=upper){
            float seam=uv.y-upper;
            float arc=abs(seam-.211*curve-.04-.086*lid);
            float crease=(1.-smoothstep(.012,.054,arc))*.28*extent;
            float shadow=(1.-smoothstep(lash,lash+.28,seam))*.27*extent;
            float fringe=1.-smoothstep(lash-.018,lash+.019,seam);
            gl_FragColor=vec4(mix(vec3(.264,.105,.101),ink,fringe),max(fringe,crease+shadow));
          }else{
            float seam=lower-uv.y;
            float wet=(1.-smoothstep(.0,.087,seam))*.44*extent;
            float line=(1.-smoothstep(.0,.049,seam))*(.34+.45*wing);
            gl_FragColor=vec4(mix(vec3(1.,.822,.73),vec3(.216,.071,.079),line),max(wet,line));
          }
          return;
        }
        vec2 p=uv-gaze;
        p.y+=uv.x*.144*side-.078;
        p.x*=anime?1.274:style==3.?1.404:1.446;
        float radius=length(p)/((anime?1.054:.97)+.034*joy);
        float theta=atan(p.y,p.x);
        float ray=.055*sin(theta*68.+sin(theta*21.+radius*4.))+.083*sin(theta*107.-radius*2.);
        ray+=.083*sin(53.*theta+cos(3.*theta+radius*4.));
        vec3 color=iris*(.964-.59*p.y+ray);
        color+=vec3(.224,.164,.058)*smoothstep(.463,.62,radius)*(1.-smoothstep(.62,.891,radius));
        if(style==2.){
          color+=vec3(.08,.76,.77)*(1.-smoothstep(.012,.067,abs(radius-.737)));
          color+=vec3(.08,.36,.28)*smoothstep(.83,1.,sin(theta*32.))*smoothstep(.72,.83,radius);
        }
        color=mix(color,ink,smoothstep(.769,.972,radius));
        color=mix(vec3(.021,.015,.033),color,smoothstep(.513,.597,radius));
        vec3 white=mix(vec3(.82,.69,.651),vec3(.986,.961,.932),curve);
        color=mix(color,white,smoothstep(.955,1.003,radius));
        color*=.42+.58*smoothstep(.0,.705,upper-uv.y);
        vec2 panel=p+gaze*.43-vec2(-.324,.31);
        color+=vec3(.173,.191,.263)*exp(-dot(panel,panel)*3.7);
        panel.x-=panel.y*.269;
        color+=vec3(1.,.992,.951)*(1.-smoothstep(.126,.194,length(panel*vec2(.869,1.071))));
        color+=vec3(.82,.842,.93)*(1.-smoothstep(.035,.079,length(p-vec2(-.543,.099))));
        color+=vec3(.798,.835,1.)*(1.-smoothstep(.044,.081,length(p-vec2(.441,-.374))));
        if(anime)color+=vec3(.87,.94,.98)*(1.-smoothstep(.052,.106,length(p-vec2(-.532,.228))));
        float rim=(radius-.791)*13.;
        color+=vec3(.099,.142,.173)*exp(-rim*rim)*smoothstep(.071,.645,-p.y);
        color=mix(color,ink,smoothstep(-.062,.001,uv.y-upper));
        color=mix(color,vec3(.41,.189,.138),.75*smoothstep(-.057,.001,lower-uv.y));
        gl_FragColor=vec4(color,1.);
      }`
  });
  head.add(new THREE.Mesh(geometry,material));
  return uniforms;
}

export function sculptFace(head,{oval,line,lock,group},skin,hair,iris,accessory,style,outfit,cut){
  const {geometry,depth}=faceSurface(style===1,style===3);
  const skinShader=skinMaterial(skin,style,outfit,cut);
  head.add(new THREE.Mesh(geometry,skinShader));
  const eyes=[],brows=[];
  for(const s of [-1,1]){
    eyes.push(humanEye(head,s,depth,iris,style));
    const brow=group(head,s*.345,.57,0);
    const browColor=style===2?0x1f2334:hair;
    const curve=style===3?
      [[.118,-.049],[.205,-.033],[.354,-.006],[.446,-.014],[.563,-.071]]:
      [[.12,-.034],[.209,-.011],[.375,.021],[.464,.002],[.554,-.066]];
    lock(brow,browColor,curve.map(([x,y])=>[s*(x-.345),y,depth(x,y+.57)+.026]),style===1?.019:style===3?.039:.026,.014);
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
      const seam=[[.552,.018],[.471,-.035],[.447,-.105],[.419,-.13]];
      line(head,0x392f3d,seam.map(([x,y])=>[s*x,y,depth(x,y)+.006]),.007);
      oval(head,jewel,s*.419,-.13,depth(.419,-.13)+.012,.018,.018,.012,true);
    }else if(style!==3){
      for(const [x,y,r] of [[.343,.093,.008],[.408,.076,.012],[.467,.114,.009],[.524,.093,.008],[.439,.128,.007]]){
        oval(head,0xa15b46,x*s,y,depth(x,y)+.003,r,r*.864,.006);
      }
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
