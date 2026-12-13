/**
 * Small dependency-free CPU renderer for our trusted bundled Aster asset only.
 * Not a general glTF/VRM implementation. Original meshes, nodes and morphs are
 * projected into a depth-sorted Canvas2D scene. External VRMs use Three-VRM.
 */
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const rot=(v,x=0,y=0,z=0)=>{
  let [a,b,c]=v;let co=Math.cos(x),si=Math.sin(x);[b,c]=[b*co-c*si,b*si+c*co];
  co=Math.cos(y);si=Math.sin(y);[a,c]=[a*co+c*si,-a*si+c*co];
  co=Math.cos(z);si=Math.sin(z);return [a*co-b*si,a*si+b*co,c];
};
export function parseAster(buffer){
  const view=new DataView(buffer);
  if(buffer.byteLength<28||view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==buffer.byteLength)throw Error('Bundled character is damaged.');
  const n=view.getUint32(12,true);if(n>buffer.byteLength-28||view.getUint32(16,true)!==0x4e4f534a)throw Error('Invalid character data.');
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,n)));
  if(doc.asset?.generator!=='OpenPresence original procedural avatar generator'||doc.nodes?.length>80||doc.meshes?.length>32)throw Error('Use the full VRM renderer for imported characters.');
  const start=28+n;if(view.getUint32(24+n,true)!==0x004e4942||view.getUint32(20+n,true)!==buffer.byteLength-start)throw Error('Invalid character geometry.');
  function read(i){const a=doc.accessors[i],bv=doc.bufferViews[a.bufferView],length=a.count*(a.type==='VEC3'?3:1),offset=start+(bv.byteOffset||0)+(a.byteOffset||0);if(a.count>20000||![5123,5126].includes(a.componentType)||offset<start||offset+length*(a.componentType===5126?4:2)>buffer.byteLength)throw Error('Invalid geometry accessor.');return a.componentType===5126?new Float32Array(buffer,offset,length):new Uint16Array(buffer,offset,length)}
  const pieces=doc.meshes.map(mesh=>{const p=mesh.primitives[0];return {position:read(p.attributes.POSITION),normal:read(p.attributes.NORMAL),indices:read(p.indices),targets:(p.targets||[]).map(t=>read(t.POSITION)),color:doc.materials[p.material].pbrMetallicRoughness.baseColorFactor.slice(0,3),emission:doc.materials[p.material].emissiveFactor||[0,0,0]}});
  return {nodes:doc.nodes,pieces,root:doc.scenes[doc.scene].nodes[0]};
}

export async function loadAster(file,mount){
  const asset=parseAster(await file.arrayBuffer()),canvas=document.createElement('canvas');
  const ctx=canvas.getContext('2d',{alpha:true});if(!ctx)throw Error('Canvas rendering is unavailable.');
  canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Aster, animated three-dimensional robot');canvas.style.width='100%';canvas.style.height='100%';mount.append(canvas);
  let w=0,h=0,disposed=false,last=0,lastState=null,lastMouth=-1,lastExpression=null,lastPose=null;
  const resize=()=>{const rw=mount.clientWidth,rh=mount.clientHeight;if(!rw||!rh)return;const d=Math.min(devicePixelRatio||1,1.5,700/Math.max(rw,rh));last=0;w=canvas.width=Math.max(1,Math.round(rw*d));h=canvas.height=Math.max(1,Math.round(rh*d));};
  const observer=new ResizeObserver(resize);observer.observe(mount);resize();
  // Flat triangle lighting uses averaged authored normals. Draw back-to-front.
  // Low-cost 20fps animation leaves the GPU free for inference.
  function update(state,mouth,reduced,expression="neutral",pose=null){
    if(disposed||!w||!h||!mount.clientWidth)return;
    const now=performance.now();if(now-last<48)return;if(reduced&&state===lastState&&expression===lastExpression&&pose===lastPose&&Math.abs(mouth-lastMouth)<.025&&last!==0)return;last=now;lastState=state;lastMouth=mouth;lastExpression=expression;lastPose=pose;
    const t=reduced?0:now/1000,speaking=state==='speaking',listening=state==='recording'||state==='listening';
    const yaw=.08+Math.sin(t*.65)*.06,pitch=.025,blink=reduced?0:Math.max(0,1-Math.abs(t%5.2-5.04)*15),open=speaking?clamp(mouth):expression==='surprised'?.7:0;
    const transform=[];
    function walk(i,parents){const node=asset.nodes[i];let r=[0,0,0];const name=node.name||'';
      if(name==='Head')r=[Math.sin(t*1.2)*.025+(listening?-.04:0),state==='thinking'?Math.sin(t)*.12:Math.sin(t*.8)*.04,listening?-.09:Math.sin(t*.9)*.025];
      if(name==='leftUpperArm')r[2]=-1.1+(speaking?Math.sin(t*2.8)*.17:0);
      if(name==='rightUpperArm')r[2]=1.1;
      if(name==='leftLowerArm')r[2]=speaking?.22+Math.sin(t*2.4)*.20:0;
      if(name==='rightLowerArm')r[2]=-.14;
      const chain=[{r,p:node.translation||[0,0,0]},...parents];transform[i]=chain;for(const c of node.children||[])walk(c,chain);
    }walk(asset.root,[]);
    const bob=reduced?0:Math.sin(t*1.4)*.012, scale=Math.min(w/1.3,h/1.53)*.88,centerY=1.32;
    const light=[-.36,.75,.56];
    function world(v,chain,normal=false){for(const o of chain){v=rot(v,...o.r);if(!normal)v=add(v,o.p)}return rot(v,pitch,yaw,0)}
    const triangles=[];
    for(let i=0;i<asset.nodes.length;i++){
      const node=asset.nodes[i];if(node.mesh===undefined)continue;const mesh=asset.pieces[node.mesh],chain=transform[i];if(!chain)continue;
      // Mesh positions and expression morph targets are real 3D geometry.
      let morph=[];if(node.name==='Mouth')morph=pose==='round'?[0,open,.0]:pose==='wide'||pose==='teeth'?[0,0,open]:[open,0,expression==='happy'?.8:speaking?.05:.16];else if(node.name==='Left eye'||node.name==='Right eye')morph=[blink,expression==='happy'?.8:speaking?.05:0];
      const vertices=[],normals=[];
      for(let k=0;k<mesh.position.length;k+=3){let v=[mesh.position[k],mesh.position[k+1],mesh.position[k+2]];for(let a=0;a<morph.length;a++){const d=mesh.targets[a];if(d&&morph[a])v=add(v,[d[k]*morph[a],d[k+1]*morph[a],d[k+2]*morph[a]])}v=world(v,chain);const z=v[2],perspective=2.8/(2.8-z);vertices.push([w*.5+v[0]*scale*perspective,h*.5-(v[1]-centerY+bob)*scale*perspective,z]);normals.push(world([mesh.normal[k],mesh.normal[k+1],mesh.normal[k+2]],chain,true));}
      for(let k=0;k<mesh.indices.length;k+=3){const a=mesh.indices[k],b=mesh.indices[k+1],c=mesh.indices[k+2],n=[0,1,2].map(j=>(normals[a][j]+normals[b][j]+normals[c][j])/3);if(n[2]<-.015)continue;const A=vertices[a],B=vertices[b],C=vertices[c];const z=(A[2]+B[2]+C[2])/3;
        const diffuse=Math.max(0,n[0]*light[0]+n[1]*light[1]+n[2]*light[2]),rim=Math.pow(Math.max(0,1-Math.abs(n[2])),2)*.12;
        const rgb=mesh.color.map((v,j)=>Math.round(clamp(v*(.48+.50*diffuse+rim)+mesh.emission[j]*.23)*255));triangles.push({A,B,C,z,color:`rgb(${rgb.join(',')})`});
      }
    }
    triangles.sort((a,b)=>a.z-b.z);ctx.clearRect(0,0,w,h);ctx.lineWidth=.7;for(const {A,B,C,color} of triangles){ctx.beginPath();ctx.moveTo(A[0],A[1]);ctx.lineTo(B[0],B[1]);ctx.lineTo(C[0],C[1]);ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.strokeStyle=color;ctx.stroke()}
    canvas.dataset.expression=expression;canvas.dataset.state=state;canvas.dataset.mouth=open.toFixed(2);
  }
  update('idle',0,false);
  return {update,dispose(){disposed=true;observer.disconnect();canvas.remove()}};
}
