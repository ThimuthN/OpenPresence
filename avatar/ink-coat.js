import * as THREE from 'three';

const tau=2*Math.PI;
const V=THREE.Vector3;

// A small, fixed set of rings controls the silhouette of each sculpt.
// Each ring is [height, horizontal radius, depth radius, x, z].
export function loft(rings, sculpt) {
  const spline=rings[0].map((_,k)=>rings.map(row=>row[k]));
  const last=rings.length-1;
  return (u,v)=>{
    const h=v*last, i=Math.min(last-1,Math.floor(h)), t=h-i;
    const [y,rx,rz,x,z]=spline.map(row=>{
      const a=row[Math.max(0,i-1)],b=row[i],c=row[i+1],d=row[Math.min(last,i+2)];
      return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));
    });
    const p=new V(x+rx*Math.sin(tau*u),y,z+rz*Math.cos(tau*u));
    if(sculpt)sculpt(p,u,v);
    return p;
  };
}

// Color is art-directed in display space. The two grazing lights pick up
// individual guard hairs without turning the coat grey in frontal light.
export function coatMaterial() {
  return new THREE.ShaderMaterial({
    side:THREE.DoubleSide,
    vertexShader:`
      attribute vec3 groom;
      attribute vec3 strand;
      varying vec3 color;
      void main() {
        vec3 n=normalize(normalMatrix*normal);
        vec3 tangent=normalMatrix*groom;
        vec4 pos=modelViewMatrix*vec4(position,1.);
        pos.xy+=strand.x*normalize(vec2(tangent.y,-tangent.x)+vec2(.00001));
        gl_Position=projectionMatrix*pos;
        vec3 key=normalize(vec3(-.65,.9,.4));
        float diffuse=max(0., dot(n,key));
        float rim=pow(max(0.,1.-abs(n.z)),2.);
        float sky=max(0.,n.y);
        float tip=strand.y;
        vec3 light=vec3(.056,.058,.072)+vec3(.126,.125,.13)*diffuse
                  +vec3(.038,.041,.05)*sky;
        light+=rim*(.21+.32*sky)*mix(vec3(.86,.90,1.),vec3(1.,.89,.73),clamp(.5-n.x,0.,1.));
        // Negative shade selects the warm, translucent ear lining.
        if(strand.z<0.)light=light*vec3(1.38,.78,.74)+vec3(.059,.028,.024);
        color=light*abs(strand.z)*(.69+.43*tip);
      }`,
    fragmentShader:`
      varying vec3 color;
      void main() { gl_FragColor=vec4(color,1.); }`
  });
}

// Mesh and tapered fibers share a surface grid, draw call and shadow field.
// Each hair consists of a root pair, a bend pair and a tapered tip. The
// vertex shader faces each ribbon toward the camera as its parent turns.
export function makeCoat(material) {
  let seed=134671;
  const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  return (parent,surface,count,groom,shade=()=>1,cols=60,rows=35)=>{
    const stride=cols+1, grid=stride*(rows+1);
    const geometry=new THREE.BufferGeometry();
    const floats=()=>new Float32Array(3*(grid+5*count));
    const positions=floats(),normals=floats(),strands=floats(),directions=floats();
    const index=new (grid+5*count>65535?Uint32Array:Uint16Array)(6*cols*rows+count*9);
    const points=[],axes=[];
    const du=new V(),dv=new V(),p=new V(),n=new V(),d=new V(),q=new V();
    let next=0,face=0;
    function vertex(point,normal,direction,width,tip,value) {
      const offset=3*next++;
      point.toArray(positions,offset);
      normal.toArray(normals,offset);
      direction.toArray(directions,offset);
      strands[offset]=width;strands[offset+1]=tip;strands[offset+2]=value;
    }
    function triangle(a,b,c){index[face++]=a;index[face++]=b;index[face++]=c}
    for(let j=0;j<=rows;j++)for(let i=0;i<=cols;i++){
      points.push(surface(i/cols,j/rows));
    }
    for(let j=0;j<=rows;j++)for(let i=0;i<=cols;i++){
      const a=i+j*stride;
      du.subVectors(points[i===cols?a-cols+1:a+1],points[i===0?a+cols-1:a-1]);
      dv.subVectors(points[j<rows?a+stride:a],points[j?a-stride:a]);
      const axis=new V().crossVectors(du,dv).normalize();
      axes.push(axis);
      vertex(points[a],axis,dv,0,.38,shade(points[a],axis,i/cols,j/rows));
      if(i<cols&&j<rows){
        triangle(a,a+1,a+stride);
        triangle(a+stride,a+1,a+stride+1);
      }
    }
    for(let i=0;i<count;i++){
      const u=random(),v=random(),x=u*cols,y=v*rows;
      const a=Math.floor(x)+Math.floor(y)*stride;
      const fx=x%1,fy=y%1;
      p.copy(points[a]).lerp(points[a+1],fx).lerp(q.copy(points[a+stride]).lerp(points[a+stride+1],fx),fy);
      n.copy(axes[a]).lerp(axes[a+1],fx).lerp(q.copy(axes[a+stride]).lerp(axes[a+stride+1],fx),fy).normalize();
      d.set(0,-1,0);
      const size=groom(d,p,n,u,v);
      if(size<=0)continue;
      const clump=Math.sin(46*p.x+18*p.y+3*Math.cos(p.y*10+p.z*17));
      const len=size*(.5+.75*random()+.33*random()**12+.16*clump);
      d.normalize();
      d.x+=.11*clump+.28*(random()-.5);
      d.y+=.22*(random()-.5);
      d.z+=.22*(random()-.5);
      d.addScaledVector(n,.26-d.dot(n)).normalize();
      const width=.0048+.0038*random();
      const tone=shade(p,n,u,v)*(.75+.47*random()+.47*random()**19+.12*clump);
      const b=next;
      vertex(p,n,d,-width,0,tone);
      vertex(p,n,d, width,0,tone);
      q.copy(p).addScaledVector(d,len*.55).addScaledVector(n,.08*len);
      vertex(q,n,d,-width*.55,.61,tone);
      vertex(q,n,d, width*.55,.61,tone);
      q.copy(p).addScaledVector(d,len);
      vertex(q,n,d,0,1,tone);
      triangle(b,b+1,b+2);triangle(b+2,b+1,b+3);triangle(b+2,b+3,b+4);
    }
    for(const [name,array] of Object.entries({position:positions,normal:normals,groom:directions,strand:strands})){
      geometry.setAttribute(name,new THREE.BufferAttribute(array.subarray(0,3*next),3));
    }
    geometry.setIndex(new THREE.BufferAttribute(index.subarray(0,face),1));
    const mesh=new THREE.Mesh(geometry,material);
    parent.add(mesh);
    return mesh;
  };
}
