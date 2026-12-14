import * as THREE from 'three';

// Sections from the vermilion border of the upper lip to the lower lip.
// The cavity, enamel and tongue collapse onto the seam at full closure.
export function sculptLips(head,style,skin,depth){
  const pigment=new THREE.Color(skin);
  const presenter=style===3;
  const tint=pigment.clone().lerp(new THREE.Color(presenter?0x863d36:0xab4549),presenter?.419:.652);
  const lower=tint.clone().lerp(pigment,.234);
  const crease=new THREE.Color(presenter?0x744135:0x632732);
  const enamel=new THREE.Color(0xf3e5cf);
  const rows=[
    pigment,tint,tint.clone().multiplyScalar(.853),tint.clone().multiplyScalar(.539),
    crease,crease,enamel.clone().multiplyScalar(.658),enamel,enamel,
    new THREE.Color(0x291723),new THREE.Color(0x42202c),new THREE.Color(0x773543),
    new THREE.Color(0x97414b),crease,lower.clone().multiplyScalar(.717),
    lower,lower.clone().lerp(pigment,.151),lower,lower.clone().multiplyScalar(.71),pigment
  ];
  const segments=48;
  const geometry=new THREE.PlaneGeometry(1,1,segments,rows.length-1);
  const p=geometry.attributes.position;
  p.setUsage(THREE.DynamicDrawUsage);
  const colors=[];
  for(const [row,color] of rows.entries()){
    for(let i=0;i<=segments;i++){
      const u=2*i/segments-1;
      const edge=Math.pow(u,6);
      const shade=color.clone().lerp(crease,edge*.671).multiplyScalar(.95-.164*u);
      if(row>=6&&row<=8){
        // Let the incisors catch the light and turn the enamel into
        // shadow at either corner. Fine seams never break the silhouette.
        const groove=Math.cos(u*9.5*Math.PI)**10;
        const brightness=row===7?1:row===8?.846:.671;
        shade.multiplyScalar(brightness*(1-.205*groove));
        shade.lerp(new THREE.Color(0x532732),Math.min(1,2.32*Math.abs(u)**3));
      }
      if(row===16)shade.lerp(new THREE.Color(0xffd7b7),.302*Math.exp(-23*(u+.173)**2));
      if(row===1)shade.lerp(pigment,.162*Math.exp(-28*(u+.209)**2));
      const opacity=row===0||row===19?0:row===1||row===18?.736:1;
      colors.push(shade.r,shade.g,shade.b,opacity);
    }
  }
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,4));
  const material=new THREE.MeshBasicMaterial({
    vertexColors:true,side:THREE.DoubleSide,transparent:true,depthWrite:false
  });
  const mouth=new THREE.Mesh(geometry,material);
  mouth.frustumCulled=false;
  head.add(mouth);

  const bulge=[0,.015,.03,.031,.022,.014,.013,.011,.01,
    .01,.01,.01,.011,.013,.019,.032,.041,.033,.014,0];
  const widthBase=[.241,.205,.247,.263][style];
  const rest=[.054,.043,.048,.035][style];
  const bias=[.014,-.006,.019,-.014][style];
  const smile=[.041,.047,.043,.033][style];
  const fullness=[.971,.859,1.035,.794][style];
  const center=style===1?-.253:-.257;
  const tooth=[.247,.277,.224,.196][style];
  let lastOpen,lastWidth,lastJoy,lastTeeth;
  return (open,width,joy,teeth)=>{
    if(open===lastOpen&&width===lastWidth&&joy===lastJoy&&teeth===lastTeeth)return;
    lastOpen=open;lastWidth=width;lastJoy=joy;lastTeeth=teeth;
    const roundness=Math.max(0,1-width);
    const span=widthBase*(width>1?1+(width-1)*.49:width)*(1+.075*joy);
    const volume=fullness*(1-.131*joy);
    for(let i=0;i<=segments;i++){
      const u=2*i/segments-1,round=Math.pow(1-u*u,.641);
      const x=u*span;
      // Rounding purses both corners rather than shrinking a smile.
      const lift=(rest+smile*joy-(rest+.012)*open)*(1-2.2*roundness);
      const seam=center+(1.036-.036*u*u)*u*u*lift+u*u*u*bias*(1+.43*joy)*(1-1.9*roundness)
        -.004*Math.exp(-25*u*u)*round*(1-open);
      const gap=round*open*((presenter?.155:.165)-.086*teeth)*(1+u*bias*4);
      const top=seam+.26*gap;
      const bottom=seam-.74*gap;
      const cupid=round*volume*(.051-.016*Math.exp(-28*u*u));
      const border=.006*round;
      const toothHeight=tooth*(1-1.43*roundness)+.038*joy+.394*teeth+.028*Math.cos(9.5*Math.PI*u);
      const bite=top-gap*toothHeight*round*round;
      const tongue=bottom+gap*.177*round*(1-teeth);
      const lip=round*volume*.056;
      const levels=[
        top+cupid+.012*round,top+cupid*.868,top+cupid*.56,top+cupid*.248,
        top+border,top,top,top+(bite-top)*.426,bite,
        bite,tongue,tongue,bottom,bottom,
        bottom-border,bottom-lip*.307,bottom-lip*.493,bottom-lip*.762,bottom-lip,bottom-lip*1.151
      ];
      // Roll the lips toward the camera around the opening. Seat the outer
      // rings into the jaw, including when rounding or stretching a vowel.
      for(let j=0;j<levels.length;j++){
        const y=levels[j];
        const z=depth(x,y)+.004+round*(bulge[j]+roundness*.049);
        p.setXYZ(i+j*(segments+1),x,y,z);
      }
    }
    p.needsUpdate=true;
  };
}
