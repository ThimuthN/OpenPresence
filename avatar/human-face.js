import * as THREE from 'three';
import {sculptLips} from './human-lips.js';
import {faceSurface} from './human-sculpt.js';

const vertex=`
  uniform float jaw;
  uniform float smile;
  varying vec3 point;
  varying vec3 facing;
  void main(){
    point=position;
    facing=normalMatrix*normal;
    float chin=smoothstep(.247,.563,-point.y);
    point.y-=jaw*.068*chin;
    point.z-=jaw*.033*chin;
    point.y+=smile*.027*exp(-29.*pow(abs(abs(point.x)-.398),2.)-46.*point.y*point.y);
    gl_Position=projectionMatrix*modelViewMatrix*vec4(point,1.);
  }
`;

function skinMaterial(skin,hair,style,outfit,cut){
  return new THREE.ShaderMaterial({
    uniforms:{
      jaw:{value:0},smile:{value:0},lips:{value:new THREE.Vector4(.22,0,0,0)},cut:{value:cut},style:{value:style},
      base:{value:new THREE.Color(skin).convertLinearToSRGB()},
      brow:{value:new THREE.Color(hair).lerp(new THREE.Color(0x3b1e22),.508).convertLinearToSRGB()},
      leftBrow:{value:new THREE.Vector2()},rightBrow:{value:new THREE.Vector2()},
      flushScale:{value:style===3?.225:outfit===1?.284:.366}
    },
    vertexShader:vertex,
    fragmentShader:`
      varying vec3 point;
      varying vec3 facing;
      uniform vec3 base,brow;
      uniform vec2 leftBrow,rightBrow;
      uniform float style,flushScale,cut,smile;
      uniform vec4 lips;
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
      // Draw into the skin material so even an animated brow can never
      // lift away from the bone or pass through a changing forehead.
      vec3 eyebrow(vec3 skin,vec2 p,vec2 control,float light){
        float u=clamp((p.x-.117)/.456,.0,1.);
        float arch=style==3.?.046:.075;
        float y=.528+control.x+arch*sin(u*2.695)-.076*u*u*u+control.y*(u-.48);
        y+=style==3.?-.017:0.;
        float width=(style==1.?.02:style==3.?.042:.03)*(1.-.83*u*u);
        float taper=smoothstep(.099,.189,p.x)*(1.-smoothstep(.493,.561,p.x));
        float d=p.y-y;
        float stroke=abs(d+.0016*sin(113.*p.x+d*44.));
        float fiber=.012*sin(431.*p.x-396.*p.y);
        float hairs=(1.-smoothstep(width*taper*.655,width*taper+.007,stroke))*pow(taper,.377);
        float shade=(1.-smoothstep(0.,width+.028,abs(d+.026)))*taper;
        return mix(skin*(1.-.173*shade),brow*light+fiber,hairs);
      }
      void main(){
        vec3 n=normalize(facing);
        vec2 p=vec2(abs(point.x),point.y);
        float front=smoothstep(.0,.38,point.z);
        float key=dot(n,normalize(vec3(-.7,.642,.953)));
        float wrap=clamp(.54+.46*key,0.,1.);
        float rim=pow(1.-clamp(n.z,0.,1.),2.64);
        float light=.237+.892*wrap;
        if(style==1.)light=mix(light,.796+.236*smoothstep(.383,.758,wrap),.487);
        vec3 color=base*light*vec3(1.,.788+.212*wrap,.757+.243*wrap);
        float flush=(flushScale+.102*smile)*bell(p,vec2(.439,.055),vec2(.239,.191));
        float nose=bell(p,vec2(.01,-.035),vec2(.127,.098));
        float lids=bell(p,vec2(.335,.405),vec2(.255,.137));
        float lip=bell(p,vec2(.0,lips.w),vec2(.638*lips.x,.031));
        float under=bell(p,vec2(.077,-.108+.193*p.x),vec2(.031,.012));
        float fringe=style==1.&&cut<2.? .628 : .94;
        float part=style==1.&&cut<2.?.025:.218;
        float hair=smoothstep(fringe-.241,fringe+.187,p.y+.331*abs(point.x-part));
        hair+=smoothstep(.511,.802,p.x)*(cut<2.?.96:.335);
        hair+=.313*bell(p,vec2(.598,.621),vec2(.212,.419));
        float shade=bell(p,vec2(.346,.473),vec2(.246,.137));
        float bounce=bell(p,vec2(.384,.128),vec2(.194,.065));
        color*=1.-.217*hair-.166*lids-.093*lip-.081*shade;
        color+=vec3(.076,.076,.059)*bounce;
        // Occlusion from the fringe and cheek-side curls, plus warm
        // reflected light along the jaw below the key light.
        float recessed=bell(p,vec2(.662,.368),vec2(.117,.291));
        float bounceLight=bell(p,vec2(.231,-.439),vec2(.32,.126));
        color*=1.-(cut<2.?.188:.079)*recessed;
        color+=vec3(.082,.042,.022)*bounceLight;
        color+=vec3(.043,.056,.092)*smoothstep(.195,.941,n.x);
        float grain=fract(sin(dot(point.xy,vec2(97.329,188.379)))*11594.9);
        color+=(grain-.5)*.023;
        color+=vec3(.152,-.09,-.026)*front*(flush+.432*nose+.172*lids);
        float alar=bell(p,vec2(.135,-.062),vec2(.014,.024));
        float tear=bell(p,vec2(.156,.244),vec2(.076,.086));
        float philtrum=bell(p,vec2(.012,-.166),vec2(.049,.057));
        float trough=bell(p,vec2(.301,.138),vec2(.146,.032));
        color*=1.-.446*under-.119*bell(p,vec2(.01,-.11),vec2(.122,.047))
          -.087*alar-.092*tear-.057*philtrum-.049*trough;
        color+=vec3(.071,.053,.039)*bell(p,vec2(.052,-.158),vec2(.023,.051));
        // Follow the moving corners and relax the dimples on rounded vowels.
        vec2 corner=vec2(lips.x,lips.y+sign(point.x)*lips.z);
        float crease=bell(p,corner,vec2(.029,.022));
        float cushion=bell(p,corner+vec2(.047,.039),vec2(.069,.062));
        color*=1.-front*crease*(.091+.079*smile)*smoothstep(.144,.211,lips.x);
        color+=vec3(.071,.041,.02)*front*smile*cushion;
        vec3 h=normalize(vec3(-.291,.388,1.));
        float sheen=pow(max(dot(n,h),0.),31.);
        color+=vec3(1.,.84,.72)*sheen*(.029+.11*nose+.059*flush);
        if(style<2.){
          float spread=bell(p,vec2(.391,.093),vec2(.232,.073));
          color*=1.-front*spread*freckles(point.xy)*.338;
        }
        if(style==2.){
          float cheek=clamp(.109-p.y,0.,1.);
          float seam=p.x-.392*cheek+.071*pow(abs(p.y-.23),2.)-.014*smoothstep(.139,.194,p.y);
          float panel=smoothstep(.592,.614,seam);
          vec3 ceramic=mix(vec3(.154,.181,.227),vec3(.296,.328,.367),smoothstep(.01,.38,p.y));
          float groove=1.-smoothstep(.003,.009,abs(seam-.659));
          float rimLight=1.-smoothstep(.002,.017,abs(seam-.614));
          float circuit=1.-smoothstep(.001,.008,abs(seam-.579));
          vec3 trim=vec3(.471,.294,.183)*rimLight;
          color=mix(color,ceramic*light+.193*sheen+trim-.067*groove,panel);
          color+=vec3(.12,.624,.603)*circuit;
          color+=vec3(.068,.081,.093)*sheen;
        }
        if(style==3.){
          float jaw=-p.y+.68*p.x*p.x;
          float beard=smoothstep(.273,.588,jaw);
          float whiskers=bell(p,vec2(.133,-.179),vec2(.119,.054));
          float sideburn=smoothstep(.533,.796,p.x)*(1.-smoothstep(-.174,.262,p.y));
          float stubble=.733+.243*grain;
          beard=max(beard,max(.368*whiskers,sideburn));
          color=mix(color,color*vec3(.681,.748,.818),beard*stubble);
        }
        color+=vec3(.164,.126,.095)*bell(point.xy,vec2(-.032,.012),vec2(.045,.024));
        color+=vec3(.109,.039,.007)*pow(1.-clamp(n.z,0.,1.),1.3);
        color+=rim*mix(vec3(.45,.42,.67),vec3(.99,.69,.42),clamp(n.x+.5,0.,1.))*.53;
        if(point.z>.269 && p.y>.274 && p.y<.778){
          color=eyebrow(color,p,point.x<0.?leftBrow:rightBrow,light);
        }
        gl_FragColor=vec4(color,1.);
      }
    `
  });
}

function humanEye(head,side,depth,iris,style){
  const anime=style===1;
  const eyeCenter=anime?.339:style===3?.321:.333;
  const geometry=new THREE.PlaneGeometry(2.61,2.87,32,26);
  const points=geometry.attributes.position;
  for(let i=0;i<points.count;i++){
    const u=points.getX(i),v=points.getY(i);
    const x=eyeCenter*side+u*(anime?.233:style===3?.198:.217);
    const y=.284+v*(anime?.187:style===3?.138:.157)+u*.017*side+side*.003;
    const z=depth(x,y)+.011+.079*Math.max(0,1-u*u-.637*v*v);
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
        float curve=pow(max(0.,1.-uv.x*uv.x),anime?.584:.729);
        float rest=anime?.779:style==3.?.676:.716;
        float up=(rest+.252*surprise-.042*joy-.013*outer+.144*gaze.y+.021*side)*curve;
        float down=(-.646+.163*joy-.103*surprise-.069*outer+.041*gaze.y)*curve;
        float upper=mix(up,-.193*curve,lid);
        float lower=mix(down,-.193*curve,lid);
        float edge=max(uv.y-upper,lower-uv.y);
        float wing=smoothstep(.325,.954,outer);
        vec3 ink=vec3(.091,.048,.061);
        float lash=(.119+.153*wing)*smoothstep(-1.,-.681,outer);
        if(style==3.)lash*=.548;
        if(abs(uv.x)>1.){
          float lift=(outer-1.)*(.95+.32*(outer-1.));
          if(style==3.||outer<1.||outer>1.161)discard;
          float tip=.17*(1.161-outer)/.161;
          float alpha=smoothstep(-.042,.01,uv.y-lift)*(1.-smoothstep(tip-.024,tip+.031,uv.y-lift));
          gl_FragColor=vec4(ink,alpha);
          return;
        }
        if(edge>.0){
          float extent=1.-smoothstep(.78,1.,abs(uv.x));
          if(uv.y>=upper){
            float seam=uv.y-upper;
            float arc=abs(seam-.294*curve-.098-.28*lid);
            float crease=(1.-smoothstep(.027,.126,arc))*.469*extent;
            float shadow=(1.-smoothstep(lash,lash+.295,seam))*.385*extent;
            float fringe=1.-smoothstep(lash-.018,lash+.019,seam);
            float reflected=(1.-smoothstep(.04,.184,abs(seam-.197)))*.26*extent;
            vec3 shade=mix(vec3(.284,.113,.131),vec3(1.,.78,.663),reflected*2.89);
            gl_FragColor=vec4(mix(shade,ink,fringe),max(fringe,max(crease,shadow)));
          }else{
            float seam=lower-uv.y;
            float wet=(1.-smoothstep(.0,.128,seam))*.68*extent;
            float line=(1.-smoothstep(.0,.058,seam))*(.37+.398*wing);
            float fold=(1.-smoothstep(.0,.094,abs(seam-.192*curve)))*.254*extent*(1.-lid);
            vec3 shade=mix(vec3(.331,.119,.103),vec3(1.,.842,.73),wet*1.86);
            gl_FragColor=vec4(mix(shade,vec3(.19,.056,.061),line),max(fold,max(wet,line)));
          }
          return;
        }
        // Keep a soft limbal ring and a single directional window
        // reflection. Upper lid shade travels with the lid during a blink.
        vec2 p=uv-gaze;
        p.y+=outer*.115-.047;
        p.x*=anime?1.271:style==3.?1.482:1.389;
        float radius=length(p)/((anime?.929:.883)+.027*joy);
        float theta=atan(p.y,p.x);
        float ray=.059*sin(theta*29.+sin(theta*16.+radius*4.))+.068*sin(53.*theta-2.*radius);
        vec3 color=iris*(.692-.506*p.y+ray);
        float glow=1.-smoothstep(.11,.712,length(p-vec2(.103,-.526)));
        color+=glow*vec3(.123,.146,.11);
        float amber=smoothstep(.439,.561,radius)*(1.-smoothstep(.556,.859,radius));
        color+=vec3(.331,.211,.087)*amber;
        if(style==2.){
          color+=vec3(.092,.627,.635)*(1.-smoothstep(.013,.066,abs(radius-.733)));
          color+=vec3(.07,.289,.278)*smoothstep(.83,1.,sin(theta*26.))*smoothstep(.691,.798,radius);
        }
        color=mix(color,ink*.71,smoothstep(.741,.962,radius));
        color=mix(vec3(.046,.028,.052),color,smoothstep(.455,.517,radius));
        vec3 white=mix(vec3(.759,.564,.516),vec3(.959,.925,.908),pow(curve,.605));
        color=mix(color,white,smoothstep(.923,1.035,radius));
        color*=.394+.606*smoothstep(.0,.671,upper-uv.y);
        vec2 panel=p+gaze*.278-vec2(-.272,.285);
        color+=vec3(.137,.158,.187)*exp(-dot(panel,panel)*5.13);
        panel.x+=panel.y*.239;
        vec2 window=abs(panel*vec2(.76,1.19));
        float glint=length(max(window-.028,0.));
        color+=vec3(1.,.982,.923)*(1.-smoothstep(.063,anime?.135:.103,glint));
        color+=vec3(.51,.63,.75)*(1.-smoothstep(.023,.091,length(p-vec2(.375,-.381))));
        color+=vec3(.97,.878,.747)*(1.-smoothstep(.023,.068,length(p-vec2(-.504,.144))));
        float meniscus=1.-smoothstep(.019,.089,uv.y-lower);
        color+=vec3(.35,.351,.312)*meniscus*smoothstep(-.542,.121,outer);
        float rim=(radius-.719)*13.;
        color+=vec3(.124,.128,.152)*exp(-rim*rim)*smoothstep(.065,.545,-p.y);
        color=mix(color,ink,smoothstep(-.073,.001,uv.y-upper));
        color=mix(color,vec3(.43,.207,.167),.684*smoothstep(-.066,.001,lower-uv.y));
        gl_FragColor=vec4(color,1.);
      }`
  });
  head.add(new THREE.Mesh(geometry,material));
  return uniforms;
}

export function sculptFace(head,{oval,line,group},skin,hair,iris,accessory,style,outfit,cut){
  const {geometry,depth}=faceSurface(style);
  const skinShader=skinMaterial(skin,hair,style,outfit,cut);
  head.add(new THREE.Mesh(geometry,skinShader));
  const eyes=[],brows=[];
  for(const s of [-1,1]){
    eyes.push(humanEye(head,s,depth,iris,style));
    brows.push((s<0?skinShader.uniforms.leftBrow:skinShader.uniforms.rightBrow).value);
    const ear=group(head,s*.732,.108,.016);
    ear.rotation.z=-s*.287;
    oval(ear,skin,0,0,0,.123,.181,.107);
    const inner=new THREE.Color(skin).multiply(new THREE.Color(0xd68579)).getHex();
    oval(ear,inner,s*.024,.021,.087,.062,.114,.026);
    line(ear,skin,[[s*.085,.012,.075],[s*.05,.128,.069],[-s*.003,.126,.086],[-s*.009,.071,.089]],.019);
    oval(ear,skin,-s*.011,-.024,.106,.044,.059,.015);
    const jewel=style===2?0x65efea:0xf7ca8a;
    if(style!==3)oval(head,jewel,s*.751,-.024,.115,.037,.042,.028,true);
    if(style===2){
      const seam=[[.611,.082],[.521,.041],[.467,-.002],[.447,-.076]];
      line(head,0x4f363f,seam.map(([x,y])=>[s*x,y,depth(x,y)+.006]),.006);
      oval(head,jewel,s*.447,-.076,depth(.447,-.076)+.009,.015,.015,.012,true);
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
  const lips=sculptLips(head,style,skin,depth,skinShader.uniforms.lips.value);
  function shapeMouth(open,width,joy,teeth){
    skinShader.uniforms.jaw.value=open*(1-.68*teeth);
    skinShader.uniforms.smile.value=joy;
    lips(open,width,joy,teeth);
  }
  return {eyes,brows,shapeMouth};
}
