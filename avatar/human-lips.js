import * as THREE from 'three';

// Sections from the vermilion border of the upper lip to the lower lip.
// The cavity, enamel and tongue collapse onto the seam at full closure.
export function sculptLips(head,style,skin,depth,landmarks){
  const pigment=new THREE.Color(skin);
  const presenter=style===3;
  const tint=pigment.clone().lerp(new THREE.Color(presenter?0x943e36:0xb54a51),presenter?.642:.755);
  const lower=tint.clone().lerp(pigment,.187);
  const crease=new THREE.Color(presenter?0x6e3830:0x601f2d);
  const enamel=new THREE.Color(0xede1cf);
  const rows=[
    pigment,tint,tint.clone().multiplyScalar(.872),tint.clone().multiplyScalar(.609),
    crease,crease,enamel.clone().multiplyScalar(.658),enamel,enamel,
    new THREE.Color(0x2b1421),new THREE.Color(0x42202c),new THREE.Color(0x773543),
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
      const edge=Math.pow(u,8);
      const shade=color.clone().lerp(crease,edge*.535).multiplyScalar(.97-.182*u);
      if(row>=6&&row<=8){
        // Let the incisors catch the light and turn the enamel into
        // shadow at either corner. Fine seams never break the silhouette.
        const groove=Math.cos(u*4*Math.PI)**12;
        const brightness=row===7?1:row===8?.871:.663;
        shade.multiplyScalar(brightness*(1-.138*groove));
        shade.lerp(new THREE.Color(0x532732),Math.min(1,1.97*Math.abs(u)**3));
      }
      if(row===16)shade.lerp(new THREE.Color(0xffd7b7),.294*Math.exp(-25*(u+.149)**2));
      if(row===1)shade.lerp(pigment,.162*Math.exp(-28*(u+.209)**2));
      const rim=row<=2||row>=17;
      const blend=row===0||row===19?0:row===1||row===18?.306:row===2||row===17?.818:1;
      const opacity=blend*(1-(rim?.824:.271)*edge);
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

  // The inner rows share a single depth, so closed lips and hidden
  // teeth leave no visible sliver when viewed at an angle.
  const bulge=[0,.015,.03,.031,.022,.01,.01,.01,.01,
    .01,.01,.01,.01,.01,.019,.032,.041,.033,.014,0];
  const widthBase=[.241,.205,.247,.263][style];
  const rest=[.046,.035,.043,.042][style];
  const bias=[.013,-.006,.014,-.01][style];
  const smile=[.036,.039,.032,.028][style];
  const fullness=[1.12,.894,1.121,.921][style];
  const center=style===1?-.262:-.271;
  const tooth=[.247,.277,.224,.196][style];
  let lastOpen,lastWidth,lastJoy,lastTeeth;
  return (open,width,joy,teeth)=>{
    if(open===lastOpen&&width===lastWidth&&joy===lastJoy&&teeth===lastTeeth)return;
    lastOpen=open;lastWidth=width;lastJoy=joy;lastTeeth=teeth;
    const pucker=1-THREE.MathUtils.smoothstep(width,.59,.961);
    const span=widthBase*(width>1?1+(width-1)*.49:width)*(1+.12*joy-.137*pucker);
    const volume=fullness*(1-.119*joy+.038*pucker);
    const lift=((rest+smile*joy)*(1-.828*open)-open*.012)*(1-pucker);
    const skew=bias*(1+.269*joy)*(1-pucker);
    const aperture=open*((presenter?.156:.169)+.034*pucker-.102*teeth);
    // Width, average corner height, asymmetry and lower-lip shadow.
    // Share the rendered landmarks with the moving cheeks.
    const mid=center-.225*aperture*pucker;
    landmarks.set(span,mid+lift,skew,center-.071*volume-.725*aperture);
    for(let i=0;i<=segments;i++){
      const u=2*i/segments-1,round=Math.pow(1-u*u,.712-.261*pucker);
      const x=u*span;
      const peak=Math.exp(-17*(Math.abs(u)-.341)**2);
      const bow=round*(.005*peak-.004*Math.exp(-19*u*u))*(1-pucker)*(1-.51*joy);
      const sweep=u*u*(.789+.211*u*u);
      const seam=mid+sweep*lift+u*u*u*skew+bow*(.68-.48*open);
      const gap=round*aperture*(1+u*skew*3.2);
      const top=seam+(.275+.225*pucker)*gap;
      const bottom=top-gap;
      const cupid=round*volume*(.051+.007*peak-.01*Math.exp(-24*u*u));
      const border=.007*round;
      const toothHeight=tooth+.036*joy+.394*teeth-.009*Math.cos(8*Math.PI*u);
      const bite=top-gap*toothHeight*round*(1-pucker);
      const tongue=bottom+gap*.177*round*(1-teeth);
      const lip=round*volume*(.067-.033*u*u);
      const levels=[
        top+cupid+.009*round,top+cupid*.972,top+cupid*.717,top+cupid*.317,
        top+border,top,top,top+(bite-top)*.426,bite,
        bite,tongue,tongue,bottom,bottom,
        bottom-border,bottom-lip*.307,bottom-lip*.493,bottom-lip*.762,bottom-lip,bottom-lip*1.151
      ];
      // Roll the lips toward the camera around the opening. Seat the outer
      // rings into the jaw, including when rounding or stretching a vowel.
      for(let j=0;j<levels.length;j++){
        const y=levels[j];
        const z=depth(x,y)+.004+round*(bulge[j]+pucker*.024);
        p.setXYZ(i+j*(segments+1),x,y,z);
      }
    }
    p.needsUpdate=true;
  };
}
