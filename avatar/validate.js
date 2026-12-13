/** Validate the self-contained GLB boundary before passing bytes to Three.js.
 * These budgets reduce accidental overload; they are not a malicious-file sandbox.
 */
export const MAX_AVATAR_BYTES=50*1024*1024;
const LIMITS={nodes:4096,meshes:2048,accessors:16384,bufferViews:16384,materials:512,textures:128,images:128,skins:128,animations:128};
export function validateAvatar(buffer){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength<28||buffer.byteLength>MAX_AVATAR_BYTES)throw Error('Avatar must be a self-contained GLB under 50 MiB.');
  const view=new DataView(buffer);
  if(view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==buffer.byteLength)throw Error('Invalid GLB header.');
  const length=view.getUint32(12,true);
  if(length>buffer.byteLength-20||length%4||view.getUint32(16,true)!==0x4e4f534a)throw Error('Invalid GLB JSON chunk.');
  const doc=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array(buffer,20,length)));
  if(!doc||typeof doc!=='object'||!doc.extensions||(!doc.extensions.VRMC_vrm&&!doc.extensions.VRM))throw Error('Not a VRM avatar.');
  for(const [key,limit] of Object.entries(LIMITS)){if(doc[key]!==undefined&&(!Array.isArray(doc[key])||doc[key].length>limit))throw Error(`Avatar ${key} exceeds its budget.`);}
  const buffers=doc.buffers||[],images=doc.images||[];
  if(!Array.isArray(buffers)||buffers.length>8)throw Error('Too many avatar buffers.');
  for(const asset of [...buffers,...images]){
    if(!asset||typeof asset!=='object')throw Error('Invalid embedded avatar asset.');
    if(asset.uri!==undefined&&(typeof asset.uri!=='string'||!/^data:(?:application\/(?:octet-stream|gltf-buffer)|image\/(?:png|jpeg|webp));base64,[a-z0-9+/=]+$/i.test(asset.uri)))throw Error('Only supported embedded binary buffers and images are allowed.');
  }
  let bytes=0;
  for(const item of buffers){if(!Number.isSafeInteger(item.byteLength)||item.byteLength<0)throw Error('Invalid avatar buffer size.');bytes+=item.byteLength;}
  if(bytes>MAX_AVATAR_BYTES)throw Error('Avatar buffer budget exceeded.');
  let vertices=0,values=0;
  const accessors=doc.accessors||[];
  for(const a of accessors){
    if(!Number.isSafeInteger(a?.count)||a.count<0||a.count>5_000_000)throw Error('Invalid avatar accessor count.');
    const width={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT2:4,MAT3:9,MAT4:16}[a.type];
    if(!width||!Number.isInteger(width))throw Error('Invalid avatar accessor type.');
    values+=a.count*width;
  }
  for(const mesh of doc.meshes||[]){
    if(!Array.isArray(mesh?.primitives)||mesh.primitives.length>128)throw Error('Invalid avatar mesh.');
    for(const primitive of mesh.primitives){
      const count=accessors[primitive?.attributes?.POSITION]?.count;
      if(!Number.isInteger(count))throw Error('Invalid avatar vertex accessor.');
      vertices+=count;
    }
  }
  if(vertices>1_000_000||values>20_000_000)throw Error('Avatar geometry exceeds its rendering budget.');
  return doc;
}
