import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

export async function loadAvatar(file,mount){
  // Only self-contained GLB/VRM imports; reject external dependencies before parsing.
  const data=await file.arrayBuffer();const view=new DataView(data);
  if(data.byteLength<20||view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==data.byteLength)throw Error('Invalid GLB');
  const len=view.getUint32(12,true);if(len>data.byteLength-20||view.getUint32(16,true)!==0x4e4f534a)throw Error('Invalid GLB JSON');
  const json=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,len)));
  if([...(json.buffers||[]),...(json.images||[])].some(x=>x.uri&&!x.uri.startsWith('data:')))throw Error('External asset references are not supported');
  const loader=new GLTFLoader();loader.register(p=>new VRMLoaderPlugin(p));
  const gltf=await loader.parseAsync(data,'');const vrm=gltf.userData.vrm;if(!vrm)throw Error('Not a VRM avatar');
  VRMUtils.rotateVRM0(vrm);
  const scene=new THREE.Scene();scene.add(vrm.scene);scene.add(new THREE.HemisphereLight(0xffffff,0x61756b,2));const key=new THREE.DirectionalLight(0xfff7e5,2);key.position.set(2,3,4);scene.add(key);
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;
  const camera=new THREE.PerspectiveCamera(32,1,.01,100);const bounds=new THREE.Box3().setFromObject(vrm.scene),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3());const focus=center.y+size.y*.17;camera.position.set(center.x,focus,center.z+Math.max(.6,size.y*1.45));camera.lookAt(center.x,focus,center.z);
  renderer.domElement.setAttribute('aria-label','Imported animated VRM character');renderer.domElement.setAttribute('role','img');mount.append(renderer.domElement);
  const resize=()=>{const w=mount.clientWidth,h=mount.clientHeight;if(w&&h){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}};const observer=new ResizeObserver(resize);observer.observe(mount);resize();
  const head=vrm.humanoid?.getNormalizedBoneNode('head');const neck=vrm.humanoid?.getNormalizedBoneNode('neck');const base=head?.rotation.clone();const neckBase=neck?.rotation.clone();const clock=new THREE.Clock();let time=0,disposed=false;
  const expression=(name,value)=>{if(vrm.expressionManager?.getExpression(name))vrm.expressionManager.setValue(name,value)};
  return {update(state,mouth,reduced,preview="neutral",pose=null){if(disposed)return;const dt=Math.min(clock.getDelta(),.05);time+=dt;const speaking=state==='speaking',listening=state==='recording';for(const v of ['aa','ih','ou','ee','oh'])expression(v,0);const shape=pose==='round'?'ou':pose==='wide'?'ee':pose==='teeth'?'ih':'aa';expression(shape,speaking?mouth:preview==='surprised'?.7:0);expression('happy',preview==='happy'?.8:speaking?.12:0);expression('surprised',preview==='surprised'?.7:0);expression('blink',reduced?0:Math.max(0,1-Math.abs(time%5.4-5.1)*13));if(head&&base){head.rotation.x=base.x+(reduced?0:Math.sin(time*(speaking?3:1))*.025);head.rotation.z=base.z+(reduced?0:listening?-.08:Math.sin(time*.7)*.025);head.rotation.y=base.y+(reduced?0:state==='thinking'?Math.sin(time)*.08:0)}if(neck&&neckBase)neck.rotation.x=neckBase.x+(reduced?0:Math.sin(time*1.4)*.014);vrm.update(dt);if(mount.clientWidth&&mount.clientHeight)renderer.render(scene,camera)},dispose(){disposed=true;observer.disconnect();VRMUtils.deepDispose(vrm.scene);renderer.dispose();renderer.domElement.remove()}};
}
