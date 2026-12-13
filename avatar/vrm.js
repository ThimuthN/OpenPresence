import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import {validateAvatar,MAX_AVATAR_BYTES} from './validate.js';

/** Local-only renderer. Import validation is a resource guard, not a sandbox. */
export async function loadAvatar(file,mount){
  if(!file||file.size>MAX_AVATAR_BYTES)throw Error('Avatar must be under 50 MiB.');
  const data=await file.arrayBuffer();validateAvatar(data);
  const manager=new THREE.LoadingManager();
  manager.setURLModifier(url=>{
    if(typeof url==='string'&&(url.startsWith('blob:')||/^data:(?:application\/(?:octet-stream|gltf-buffer)|image\/(?:png|jpeg|webp));base64,[a-z0-9+/=]+$/i.test(url)))return url;
    throw Error('External avatar asset requests are not allowed.');
  });
  const loader=new GLTFLoader(manager);loader.register(p=>new VRMLoaderPlugin(p));
  let gltf,renderer,observer;
  try{
    gltf=await loader.parseAsync(data,'');const vrm=gltf.userData.vrm;if(!vrm)throw Error('Not a compatible VRM avatar.');
    VRMUtils.rotateVRM0(vrm);
    const scene=new THREE.Scene();scene.add(vrm.scene);
    scene.add(new THREE.HemisphereLight(0xffffff,0x63796f,2.1));
    const key=new THREE.DirectionalLight(0xfff7e5,2.2);key.position.set(2,3,4);scene.add(key);
    const fill=new THREE.DirectionalLight(0xaad9ff,.65);fill.position.set(-3,1,-1);scene.add(fill);
    const bounds=new THREE.Box3().setFromObject(vrm.scene),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3());
    if(!Number.isFinite(size.y)||size.y<.05||size.y>20||!Number.isFinite(size.x)||!Number.isFinite(size.z)||Math.max(size.x,size.z)>40)throw Error('Avatar has unsupported physical bounds.');
    renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});renderer.outputColorSpace=THREE.SRGBColorSpace;
    const camera=new THREE.PerspectiveCamera(32,1,.01,100);const focus=center.y+size.y*.17;
    renderer.domElement.setAttribute('aria-label','Imported animated VRM character');renderer.domElement.setAttribute('role','img');renderer.domElement.style.cssText='width:100%;height:100%';mount.append(renderer.domElement);
    let lastRender=0,forceRender=true,disposed=false,time=0,lastKey='';
    const resize=()=>{const w=mount.clientWidth,h=mount.clientHeight;if(w&&h){renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5,1200/Math.max(w,h)));renderer.setSize(w,h,false);camera.aspect=w/h;camera.position.set(center.x,focus,center.z+Math.max(.6,size.y*1.45)/Math.min(1,camera.aspect));camera.lookAt(center.x,focus,center.z);camera.updateProjectionMatrix();forceRender=true;}};
    observer=new ResizeObserver(resize);observer.observe(mount);resize();
    const bones={};for(const name of ['head','neck','chest','leftUpperArm','rightUpperArm','leftLowerArm','rightLowerArm']){const node=vrm.humanoid?.getNormalizedBoneNode(name);if(node)bones[name]={node,base:node.rotation.clone()};}
    const poseBone=(name,x,y,z,dt,reduced)=>{const b=bones[name];if(!b)return;for(const [axis,offset] of Object.entries({x,y,z})){const target=b.base[axis]+offset;b.node.rotation[axis]=reduced?target:THREE.MathUtils.damp(b.node.rotation[axis],target,9,dt);}};
    const expressionValues={};
    const expression=(name,target,dt,reduced)=>{if(!vrm.expressionManager?.getExpression(name))return;const value=reduced?target:THREE.MathUtils.damp(expressionValues[name]||0,target,24,dt);expressionValues[name]=value;vrm.expressionManager.setValue(name,value);};
    const render=({state,mouth,reduced,preview,pose})=>{
      if(disposed||!mount.clientWidth||!mount.clientHeight||document.hidden){lastRender=0;forceRender=true;return;}
      const now=performance.now(),signature=[state,Math.round(mouth*50),preview,pose,reduced].join('|');
      if(!forceRender&&(now-lastRender<1000/30||(reduced&&signature===lastKey)))return;
      const dt=lastRender?Math.min((now-lastRender)/1000,.06):1/30;lastRender=now;lastKey=signature;forceRender=false;time+=dt;
      const speaking=state==='speaking',listening=state==='recording'||state==='listening',thinking=state==='thinking',motion=reduced?0:1;
      const t=time,open=speaking&&pose!=='closed'?THREE.MathUtils.clamp(Number.isFinite(mouth)?mouth:0,0,1):preview==='surprised'?.7:0;
      const shape=pose==='round'?'ou':pose==='wide'?'ee':pose==='teeth'?'ih':'aa';
      for(const name of ['aa','ih','ou','ee','oh'])expression(name,name===shape?open:0,dt,reduced);
      expression('happy',preview==='happy'?.8:speaking?.1:0,dt,reduced);expression('surprised',preview==='surprised'?.7:0,dt,reduced);
      expression('blink',motion*Math.max(0,1-Math.abs(t%5.4-5.1)*13),dt,reduced);
      poseBone('head',motion*(Math.sin(t*(speaking?3:1))*.025+(listening?-.04:0)),motion*(thinking?Math.sin(t*.9)*.075:Math.sin(t*.5)*.018),motion*(listening?-.07:Math.sin(t*.7)*.022),dt,reduced);
      poseBone('neck',motion*Math.sin(t*1.4)*.012,0,0,dt,reduced);
      poseBone('chest',motion*Math.sin(t*1.4)*.009,motion*(speaking?Math.sin(t*1.5)*.025:0),0,dt,reduced);
      // Normalized VRM humanoid bones start from the standard T-pose.
      // Keep arms lowered even in reduced-motion mode; use small gestures only during speech.
      poseBone('leftUpperArm',0,0,-1.05+motion*(speaking?.09+.09*Math.sin(t*2.4):0),dt,reduced);
      poseBone('rightUpperArm',0,0,1.05-motion*(speaking?.04+.055*Math.sin(t*1.9):0),dt,reduced);
      poseBone('leftLowerArm',0,0,.08+motion*(speaking?.14+.1*Math.sin(t*2.1):0),dt,reduced);
      poseBone('rightLowerArm',0,0,-.1,dt,reduced);
      vrm.update(dt);renderer.render(scene,camera);
      renderer.domElement.dataset.state=state;renderer.domElement.dataset.mouth=open.toFixed(2);
    };
    // Draw a stable initial rest pose, avoiding a T-pose flash.
    render({state:'idle',mouth:0,reduced:true,preview:'neutral',pose:null});
    return {update(state,mouth,reduced,preview='neutral',pose=null){render({state,mouth,reduced,preview,pose});},dispose(){if(disposed)return;disposed=true;observer.disconnect();VRMUtils.deepDispose(vrm.scene);renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();}};
  }catch(error){observer?.disconnect();if(gltf?.scene)VRMUtils.deepDispose(gltf.scene);if(renderer){renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();}throw error;}
}
export {createFriend} from './friend.js';
export {createInk} from './ink.js';
