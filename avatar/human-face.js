import * as THREE from 'three';
import {createMouth} from './mouth.js';

// The face and the overlays use the same surface coordinates. Keep the
// lashes, glasses and lips seated on the cheeks at oblique viewing angles.
function faceSurface(anime,masculine){
  const width=y=>.818*(1+.10*y-(masculine?-.12:anime?.18:.079)*Math.min(y,0)**2);
  const offset=y=>.27*Math.max(-y,0)**3;
  const bell=(x,y)=>Math.exp(-x*x-y*y);
  function relief(x,y){
    const a=Math.abs(x);
    const socket=bell((a-.341)/.229,(y-.283)/.174);
    const cheek=bell((a-.451)/.213,(y-.064)/.164);
    const bridge=bell(a/.087,(y-.19)/.228);
    const tip=bell(a/.107,(y-.029)/.087);
    const wing=bell((a-.085)/.044,(y-.008)/.038);
    return -.055*socket+.043*cheek+.026*bell(a/.275,(y+.19)/.136)
      +(anime?.47:1)*(.073*bridge+.09*tip+.027*wing);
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
  varying vec3 point;
  varying vec3 facing;
  void main(){
    point=position;
    facing=normalMatrix*normal;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }
`;

function skinMaterial(skin,style,outfit){
  return new THREE.ShaderMaterial({
    uniforms:{base:{value:new THREE.Color(skin).convertLinearToSRGB()},style:{value:style},flushScale:{value:style===3?.28:outfit===1?.36:.58}},
    vertexShader:vertex,
    fragmentShader:`
      varying vec3 point;
      varying vec3 facing;
      uniform vec3 base;
      uniform float style,flushScale;
      float bell(vec2 p,vec2 center,vec2 size){
        vec2 d=(p-center)/size;
        return exp(-dot(d,d));
      }
      void main(){
        vec3 n=normalize(facing);
        vec2 p=vec2(abs(point.x),point.y);
        float front=smoothstep(.0,.38,point.z);
        float key=dot(n,normalize(vec3(-.55,.75,.84)));
        float wrap=clamp(.54+.46*key,0.,1.);
        float rim=pow(1.-clamp(n.z,0.,1.),2.44);
        float light=style==1.?mix(.798,1.,smoothstep(.399,.655,wrap)):.48+.66*wrap;
        vec3 color=base*light;
        color*=vec3(1.,.83+.17*wrap,.78+.22*wrap);
        float flush=flushScale*bell(p,vec2(.465,.058),vec2(.199,.126));
        float nose=bell(p,vec2(.012,.035),vec2(.108,.095));
        float lids=bell(p,vec2(.337,.335),vec2(.249,.129));
        float lip=bell(p,vec2(.012,-.22),vec2(.159,.061));
        float under=bell(p,vec2(.073,-.012),vec2(.035,.014));
        float hair=smoothstep(.55,1.26,p.y)+smoothstep(.58,.9,p.x)*.63;
        color*=1.-.21*hair-.18*lids-.14*lip;
        color+=vec3(.092,-.109,-.069)*front*(flush+.61*nose+.42*lids);
        color*=1.-.27*under;
        vec3 h=normalize(vec3(-.26,.41,1.));
        float sheen=pow(max(dot(n,h),0.),34.);
        color+=vec3(1.,.84,.72)*sheen*(.032+.14*nose+.044*flush);
        if(style==2.){
          float panel=smoothstep(.624,.63,p.x+.38*max(-p.y,0.));
          color=mix(color,vec3(.14,.18,.22)*light+.24*sheen,panel);
          color+=vec3(.16,.83,.72)*(1.-smoothstep(.002,.008,abs(p.x+.38*max(-p.y,0.)-.599)));
          color+=vec3(.12,.17,.2)*sheen;
        }
        if(style==3.){
          float jaw=smoothstep(.228,.412,-p.y+.25*p.x);
          float grain=fract(sin(dot(point.xy,vec2(101.2,228.1)))*27320.36);
          color=mix(color,color*vec3(.779,.846,.925),jaw*(.737+.37*grain));
        }
        color+=rim*mix(vec3(.45,.42,.67),vec3(.99,.69,.42),clamp(n.x+.5,0.,1.))*.47;
        gl_FragColor=vec4(color,1.);
      }
    `
  });
}

function humanEye(head,side,depth,iris,style){
  const anime=style===1;
  const eyeCenter=anime?.365:.345;
  const geometry=new THREE.PlaneGeometry(2.61,2.87,32,26);
  const points=geometry.attributes.position;
  for(let i=0;i<points.count;i++){
    const u=points.getX(i),v=points.getY(i);
    const x=eyeCenter*side+u*(anime?.227:.209);
    const y=.278+v*(anime?.188:style===3?.134:.149)+u*.018*side;
    const z=depth(x,y)+.008+.073*Math.max(0,1-u*u-v*v);
    points.setXYZ(i,x,y,z);
  }
  const uniforms={
    gaze:{value:new THREE.Vector2()},side:{value:side},style:{value:style},
    lid:{value:0},joy:{value:0},surprise:{value:0},
    iris:{value:new THREE.Color(iris).convertLinearToSRGB()}
  };
  const material=new THREE.ShaderMaterial({
    uniforms,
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
        float curve=pow(max(0.,1.-uv.x*uv.x),anime?.528:.714);
        float upper=mix(.836+.132*surprise,-.28,lid)*curve;
        float lower=mix(-.734+.335*joy-.10*surprise,-.28,lid)*curve;
        float edge=max(uv.y-upper,lower-uv.y);
        float wing=outer>0.?smoothstep(.61,1.,outer):0.;
        vec3 ink=vec3(.094,.049,.072);
        if(abs(uv.x)>1.){
          float lift=(outer-1.)*.86;
          if(style==3.||outer<1.||outer>1.24||uv.y<lift||uv.y>lift+.176*(1.24-outer)/.24)discard;
          gl_FragColor=vec4(ink,1.);return;
        }
        if(edge>(uv.y>upper?.067+.094*wing:.015))discard;
        vec2 p=uv-gaze;
        p.y+=uv.x*.122*side-.083;
        p.x*=anime?1.35:1.49;
        float radius=length(p)/(anime?1.013:.886);
        float theta=atan(p.y,p.x);
        float ray=.068*sin(theta*68.+sin(theta*21.+radius*4.))+.076*sin(theta*135.-radius*3.);
        vec3 color=iris*(.92-.53*p.y+ray);
        color+=vec3(.176,.119,.037)*smoothstep(.43,.71,radius)*(1.-smoothstep(.72,.83,radius));
        if(style==2.){
          color+=vec3(.08,.76,.77)*(1.-smoothstep(.012,.067,abs(radius-.737)));
          color+=vec3(.08,.36,.28)*smoothstep(.83,1.,sin(theta*32.))*smoothstep(.72,.83,radius);
        }
        color=mix(color,ink,smoothstep(.776,.963,radius));
        color=mix(vec3(.021,.015,.033),color,smoothstep(.551,.61,radius));
        vec3 white=mix(vec3(.87,.76,.712),vec3(1.,.975,.942),curve);
        color=mix(color,white,smoothstep(.975,1.012,radius));
        color*=.52+.48*smoothstep(.0,.816,upper-uv.y);
        vec2 panel=p-vec2(-.315,.341);
        color+=vec3(.126,.151,.22)*exp(-dot(panel,panel)*2.86);
        panel.x-=panel.y*.265;
        color+=vec3(1.,.987,.942)*(1.-smoothstep(.13,.19,length(panel*vec2(.916,1.095))));
        color+=vec3(.872,.932,1.)*(1.-smoothstep(.049,.093,length(p-vec2(.432,-.39))));
        if(anime)color+=vec3(.87,.94,.98)*(1.-smoothstep(.052,.10,length(p-vec2(-.592,.227))));
        vec3 lash=uv.y>upper-.113?ink:vec3(.31,.145,.115);
        color=mix(color,lash,smoothstep(-.041,.001,edge));
        gl_FragColor=vec4(color,1.);
      }`
  });
  head.add(new THREE.Mesh(geometry,material));
  return uniforms;
}

export function sculptFace(head,{oval,line,lock,group},skin,hair,iris,accessory,style,outfit){
  const {geometry,depth}=faceSurface(style===1,style===3);
  head.add(new THREE.Mesh(geometry,skinMaterial(skin,style,outfit)));
  const eyes=[],brows=[];
  for(const s of [-1,1]){
    eyes.push(humanEye(head,s,depth,iris,style));
    const brow=group(head,s*.345,.57,0);
    const browColor=style===2?0x1f2334:hair;
    const curve=style===3?[[.125,-.067],[.225,-.04],[.383,-.033],[.489,-.031],[.558,-.062]]:[[.144,-.034],[.222,-.011],[.391,.009],[.485,-.004],[.551,-.052]];
    lock(brow,browColor,curve.map(([x,y])=>[s*(x-.345),y,depth(x,y+.57)+.026]),style===1?.021:style===3?.048:.032,.014);
    brows.push(brow);
    oval(head,skin,s*.743,.132,-.017,.137,.185,.119);
    const jewel=style===2?0x65efea:0xf7ca8a;
    if(style!==3)oval(head,jewel,s*.788,.016,.117,.037,.042,.028,true);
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
  return {eyes,brows,shapeMouth:createMouth(head,true,style===3?0x9a5441:0xb24b51,depth)};
}
