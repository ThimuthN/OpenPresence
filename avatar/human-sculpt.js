import * as THREE from 'three';

// Cross-sections through the skull, from the chin to the crown. Each
// landmark carries height, half-width (classic / presenter), face and nape.
// The front profile is also used to seat eyelids, lips and eyebrows.
const sections=[
  [-.606,.001,.001,.586,.583],
  [-.598,.082,.148,.642,.423],
  [-.577,.163,.244,.709,.304],
  [-.521,.289,.394,.749,.088],
  [-.441,.431,.532,.779,-.139],
  [-.318,.577,.643,.802,-.301],
  [-.192,.689,.709,.789,-.464],
  [-.043,.759,.743,.792,-.538],
  [.096,.777,.768,.779,-.613],
  [.235,.768,.766,.758,-.703],
  [.338,.765,.761,.747,-.749],
  [.497,.753,.764,.773,-.812],
  [.698,.766,.778,.744,-.825],
  [.926,.754,.758,.665,-.753],
  [1.116,.622,.644,.506,-.587],
  [1.254,.424,.441,.329,-.362],
  [1.352,.001,.001,-.011,-.013]
];

function contour(style,y){
  const i=y>=sections.at(-1)[0]?sections.length-1:Math.max(1,sections.findIndex(row=>row[0]>=y));
  const a=sections[i-1],b=sections[i];
  const before=sections[Math.max(0,i-2)],after=sections[Math.min(sections.length-1,i+1)];
  const height=b[0]-a[0],t=THREE.MathUtils.clamp((y-a[0])/height,0,1);
  function blend(j){
    const slopeA=height*(b[j]-before[j])/(b[0]-before[0]);
    const slopeB=height*(after[j]-a[j])/(after[0]-a[0]);
    return a[j]+t*t*(3-2*t)*(b[j]-a[j])+t*(1-t)*((1-t)*slopeA-t*slopeB);
  }
  const width=THREE.MathUtils.lerp(blend(1),blend(2),[0,-.113,.324,1][style]);
  return {width,face:blend(3),back:blend(4)};
}

// The nasal ridge, tip, alae and philtrum are carved into one continuous
// surface. The bridge tapers into the glabella between the eyebrows.
export function faceSurface(style){
  const anime=style===1,masculine=style===3;
  const bell=(a,b)=>Math.exp(-a*a-b*b);
  function relief(x,y){
    const a=Math.abs(x);
    const eye=bell((a-.329)/.239,(y-.316)/.161);
    const brow=bell((a-.332)/.247,(y-.501)/.113);
    const temple=bell((a-.603)/.138,(y-.353)/.193);
    const bone=bell((a-.46)/.289,(y-.036)/.192);
    const hollow=bell((a-.445)/.136,(y+.194)/.153);
    const smile=bell((a-.242)/.049,(y+.224)/.055);
    const muzzle=bell(a/.239,(y+.267)/.124);
    const chin=bell(a/(masculine?.247:.177),(y+.505)/.107);
    const cleft=bell(a/.06,(y+.551)/.061);
    const upperLip=bell(a/.048,(y+.172)/.046);
    const bridge=bell(a/(.078+.032*Math.abs(y)),(y-.146)/.245);
    const side=bell(a/.162,(y-.112)/.255);
    const nose=bell(a/.122,(y+.023)/.091);
    const wing=bell((a-.104)/.046,(y+.071)/.044);
    const nostril=bell((a-.076)/.032,(y+.091)/.021);
    return -.054*eye+.037*brow-.011*temple+.078*bone
      -(masculine?.017:.01)*hollow-.013*smile+.043*muzzle+(masculine?.047:.027)*chin
      -(masculine?.012:.002)*cleft-.009*upperLip
      +(anime?.547:masculine?1.093:1)*(.089*bridge+.03*side+.143*nose+.049*wing-.016*nostril);
  }
  function front(x,y,w,face,back){
    // A flatter midface turns more sharply into the temples than a sphere.
    const u=Math.min(1,Math.abs(x/w));
    const angle=Math.sqrt(1-u*u);
    const flat=.095*angle*u*u;
    return (face+back)*.5+(face-back)*.5*angle+flat+angle*relief(x,y);
  }
  function depth(x,y){
    const {width,face,back}=contour(style,y);
    return front(x,y,width,face,back);
  }
  const segments=176,rings=140;
  const geometry=new THREE.PlaneGeometry(1,1,segments,rings);
  const p=geometry.attributes.position;
  for(let j=0;j<=rings;j++){
    const y=THREE.MathUtils.lerp(sections[0][0],sections.at(-1)[0],j/rings);
    const {width,face,back}=contour(style,y);
    for(let i=0;i<=segments;i++){
      const angle=(i/segments-.5)*2*Math.PI;
      const x=width*Math.sin(angle),v=Math.cos(angle);
      const z=v>0?front(x,y,width,face,back):(face+back)*.5+(face-back)*.5*v;
      p.setXYZ((rings-j)*(segments+1)+i,x,y,z);
    }
  }
  geometry.computeVertexNormals();
  return {geometry,depth};
}
