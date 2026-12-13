import * as THREE from 'three';

// An almond aperture over a domed iris. The catchlights stay on the cornea
// while the pupil and iris move beneath them.
export function makeEye(head,side){
  const uniforms={
    side:{value:side},lid:{value:0},smile:{value:0},gaze:{value:new THREE.Vector2()},dilation:{value:.54}
  };
  const material=new THREE.ShaderMaterial({
    uniforms,
    vertexShader:`
      uniform float side;
      varying vec2 eye;
      void main(){
        eye=(uv-.5)*2.3;
        vec3 p=position;
        p.y+=side*p.x*.128;
        p.z=.838-.39*p.x*side-.82*p.x*p.x-.85*p.y*p.y;
        p.z+=.036*max(0.,1.-dot(eye,eye));
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      }`,
    fragmentShader:`
      uniform float side,lid,smile,dilation;
      uniform vec2 gaze;
      varying vec2 eye;
      float hash(float i){return fract(sin(i*531.7681)*43758.5453);}
      float noise(float x){float k=floor(x);return mix(hash(k),hash(k+1.),smoothstep(0.,1.,fract(x)));}
      void main(){
        vec2 uv=eye;
        float arch=pow(max(0.,1.-uv.x*uv.x),.69);
        float upper=mix(.93,-.29,lid)*arch;
        float lower=mix(-.86+.52*smile,-.29,lid)*arch;
        float edge=max(max(uv.y-upper,lower-uv.y),abs(uv.x)-1.);
        if(edge>.091||abs(uv.x)>1.015)discard;
        vec2 iris=uv-gaze;
        iris.y+=uv.x*side*.128;
        iris.x*=1.1;
        float r=length(iris);
        float theta=atan(iris.y,iris.x);
        float spoke=theta*50.+1.7*noise(theta*13.+r*3.)+.7*sin(theta*56.+r*8.);
        float grain=.26*noise(spoke)+.25*noise(spoke*2.3)+.19*noise(spoke*.45)+.27*noise(spoke*4.-r*4.);
        vec3 gold=vec3(.936,.55,.184);
        vec3 green=vec3(.56,.721,.397);
        vec3 color=mix(gold,green,smoothstep(.54,.94,r));
        color*=.47+.81*grain;
        color+=vec3(.112,.146,.110)*(1.-smoothstep(.56,.95,r));
        color=mix(color,vec3(.122,.104,.061),smoothstep(.882,1.065,r+.055*grain));
        float pupil=length(vec2(iris.x/dilation,iris.y/.764));
        color=mix(vec3(.017,.015,.023),color,smoothstep(.995,1.053,pupil+.019*grain));
        color*=.48+.66*smoothstep(.0,.57,upper-uv.y);
        color=mix(color,vec3(.014,.011,.018),smoothstep(-.07,.014,edge));
        vec2 glow=uv-vec2(-.29,.43);
        float cover=1.-smoothstep(-.03,.035,edge);
        vec3 light=vec3(.16,.187,.23)*exp(-dot(glow,glow)*2.8);
        vec2 panel=glow;
        panel.x-=panel.y*.33;
        light+=vec3(1.,.985,.932)*(1.-smoothstep(.105,.153,length(panel*vec2(.86,1.23))));
        light+=vec3(.78,.85,.96)*(1.-smoothstep(.048,.074,length(uv-vec2(-.53,.22))));
        light+=vec3(.64,.63,.51)*(1.-smoothstep(.034,.067,length(uv-vec2(.53,-.49))));
        float rim=(length(uv)-.84)*14.;
        light+=vec3(.19,.21,.22)*exp(-rim*rim)*smoothstep(.0,.7,-uv.y);
        gl_FragColor=vec4(color+cover*light,1.);
      }`
  });
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(.635,.575,24,18),material);
  mesh.position.set(side*.401,.022,0);
  head.add(mesh);
  return uniforms;
}
