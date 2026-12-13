import * as THREE from 'three';

// A single mesh joins both lips, the inner shadow, upper teeth and tongue.
// Rows collapse to the lip seam on closure so no teeth survive a stop.
export function sculptLips(head,style,skin,depth){
  const pigment=new THREE.Color(skin);
  const lip=pigment.clone().lerp(new THREE.Color(0x9d3f47),style===3?.381:.639);
  const lower=lip.clone().lerp(pigment,.28);
  const crease=new THREE.Color(0x66242b);
  const enamel=new THREE.Color(0xfff2e4);
  const rows=[lip.clone().lerp(pigment,.32),lip,crease,crease,enamel,enamel,
    new THREE.Color(0x321627),new THREE.Color(0x501426),new THREE.Color(0xad424b),
    new THREE.Color(0xbf5754),crease,lower,lower.clone().lerp(pigment,.19),lower];
  const segments=48;
  const geometry=new THREE.PlaneGeometry(1,1,segments,rows.length-1);
  const p=geometry.attributes.position;
  p.setUsage(THREE.DynamicDrawUsage);
  const colors=[];
  for(const [row,color] of rows.entries()){
    for(let i=0;i<=segments;i++){
      const u=2*i/segments-1;
      const tint=color.clone().lerp(crease,Math.pow(u,8)*.54);
      if(row===12)tint.lerp(new THREE.Color(0xffd1b6),.34*Math.exp(-36*(u+.19)**2));
      colors.push(...tint.toArray());
    }
  }
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
  const material=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide});
  const mouth=new THREE.Mesh(geometry,material);
  mouth.frustumCulled=false;
  head.add(mouth);
  return (open,width,joy,teeth)=>{
    const fullness=(style===3?.815:style===1?.626:1.087)*(1-.17*joy);
    for(let i=0;i<=segments;i++){
      const u=2*i/segments-1,round=Math.pow(1-u*u,.67);
      const x=u*(style===3?.235:style===1?.183:.224)*width*(1+.114*joy);
      const seam=(style===1?-.192:-.215)+u*u*(.052+.027*joy-.03*open)
        +u*(.004+.005*joy)+.003*Math.cos(2*Math.PI*u)*round;
      const gap=round*open*(.153-.093*teeth);
      const top=seam+.247*gap;
      const bottom=seam-.753*gap;
      const cupid=round*fullness*(.043-.011*Math.exp(-43*u*u));
      const edge=.005*round;
      const bite=top-gap*(.229+.129*joy+.406*teeth)*round;
      const tongue=bottom+gap*.24*round*(1-teeth);
      const lip=round*fullness*.049;
      const levels=[top+cupid+edge,top+cupid*.52+edge,top+edge,top,top,bite,
        bite,tongue,tongue,bottom,bottom-edge,bottom-edge-lip*.42,bottom-edge-lip*.7,bottom-edge-lip];
      for(let j=0;j<levels.length;j++){
        const y=levels[j];
        const z=depth(x,y)+.009+round*(j===1||j===11?.016:.01);
        p.setXYZ(i+j*(segments+1),x,y,z);
      }
    }
    p.needsUpdate=true;
  };
}
