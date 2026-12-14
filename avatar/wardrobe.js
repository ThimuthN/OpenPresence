import * as THREE from 'three';
import {loft} from './ink-coat.js';

// An outfit follows the same shoulder and chest landmarks as the base rig.
// Each row is a ring [height, half width, front depth, x, z].
function garment(rows,trim=0){
  const point=loft(rows);
  const shape=new THREE.PlaneGeometry(1,1,64,44);
  const {position,uv}=shape.attributes;
  for(let i=0;i<position.count;i++){
    const {x,y,z}=point(uv.getX(i),uv.getY(i));
    position.setXYZ(i,x,y+trim*Math.abs(x),z);
  }
  shape.computeVertexNormals();
  return shape;
}

function darken(color,factor){
  return new THREE.Color(color).multiplyScalar(factor).getHex();
}

function crest(parent,mesh,x,y,z,size){
  const star=new THREE.Shape();
  for(let i=0;i<8;i++){
    const a=i*Math.PI*.25,r=i%2?.34:1;
    const px=.82*size*r*Math.sin(a),py=size*r*Math.cos(a);
    if(i===0)star.moveTo(px,py);
    else star.lineTo(px,py);
  }
  star.closePath();
  mesh(parent,new THREE.ExtrudeGeometry(star,{depth:.013,bevelSize:.004,bevelThickness:.006,bevelSegments:2}),0xffdc92,x,y,z,true);
}

// Raised folds use an independent piece of cloth so the crease shading
// never changes the overlapping jacket, sleeves or pale shirt.
function lapel(parent,mesh,s,color,z,points){
  const geometry=new THREE.BufferGeometry();
  const folded=points[0].length>2;
  const vertices=points.flatMap(([x,y,,height=0])=>[s*x,y,z+height]);
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));
  const outline=points.map(([x,y])=>new THREE.Vector2(s*x,y));
  geometry.setIndex(THREE.ShapeUtils.triangulateShape(outline,[]).flat());
  geometry.computeVertexNormals();
  if(folded){
    const values=points.flatMap(([,,light])=>[light,light,light]);
    geometry.setAttribute('color',new THREE.Float32BufferAttribute(values,3));
    parent.add(new THREE.Mesh(geometry,new THREE.MeshLambertMaterial({
      color,vertexColors:true,side:THREE.DoubleSide
    })));
  }else{
    const shape=mesh(parent,geometry,color,0,0,0);
    shape.material.side=THREE.DoubleSide;
  }
}

function tailoredShirt(suit,mesh,line,fabric){
  // Rounded open collar and layered shirt fronts. The rolled edge of
  // each lapel is higher than its seam and catches the overhead light.
  const cotton=0xe7eaf4;
  lapel(suit,mesh,1,cotton,.495,[
    [-.273,-.142,.55],[-.161,-.203,.67],[-.063,-.233,.75],
    [.016,-.293,.83],[.061,-.244,.73],[.171,-.195,.67],[.267,-.148,.53],
    [.168,-.611,.87],[.021,-1.038,.74],[-.141,-.632,1.13]
  ]);
  for(const s of [-1,1]){
    lapel(suit,mesh,s,darken(fabric,.56),.523,[
      [.236,-.119,.68],[.45,-.257,.91,.015],[.47,-.303,1.04,.014],
      [.377,-.381,.71],[.48,-.453,1.1],[.293,-.732,.968,.015],
      [.006,-1.10,.74],[.126,-.631,.52],[.203,-.3,.65]
    ]);
    lapel(suit,mesh,s,0xa8a2ae,.552,[
      [.237,-.137,.54],[.294,-.261,.52],[.13,-.489,.814],[.015,-.299,.65]
    ]);
    lapel(suit,mesh,s,0xfffcf6,.559,[
      [.235,-.117,.58],[.293,-.219,.76],[.277,-.272,.84,.017],
      [.134,-.471,.94,.024],[.011,-.287,.69,.009],[.103,-.219,1.1,.028],[.185,-.17,.935,.022]
    ]);
    line(suit,0xcac5c9,[[s*.02,-.291,.573],[s*.135,-.465,.589],[s*.268,-.283,.582]],.004);
    line(suit,darken(fabric,.336),[[s*.449,-.298,.54],[s*.371,-.381,.55],[s*.456,-.451,.553]],.006);
  }
  line(suit,0xbabac3,[[.039,-.339,.511],[.036,-.516,.511],[.034,-.851,.511]],.004);
  line(suit,0xfffaf6,[[.031,-.349,.51],[.028,-.502,.51],[.026,-.838,.51]],.005);
}

export function wardrobe(root,helpers,fabric,outfit,human){
  const {line,mesh,oval}=helpers;
  const jacket=outfit===1?darken(fabric,.35):outfit===2?darken(fabric,.57):fabric;
  const accent=0xf7cf8b;
  if(human){
    const torso=garment([
      [-1.466,.021,.02,0,0],[-1.441,.616,.402,0,0],[-1.307,.755,.479,0,0],
      [-.89,.746,.478,0,0],[-.558,.844,.428,0,0],[-.371,.77,.359,0,0],
      [-.263,.492,.315,0,0],[-.219,.341,.288,0,0],[-.153,.251,.218,0,0]
    ]);
    if(outfit===1){
      // Recess the neckline under the shirt fronts where the collar opens.
      const p=torso.attributes.position;
      for(let i=0;i<p.count;i++){
        const edge=THREE.MathUtils.smoothstep(Math.abs(p.getX(i)),.025,.285);
        const y=p.getY(i),drop=Math.max(0,y+.348)*.885*(1-edge);
        p.setY(i,y-drop);
      }
      torso.computeVertexNormals();
    }
    mesh(root,torso,jacket,0,0,0);
  }
  if(outfit===0){
    if(human){
      mesh(root,garment([[-.247,.404,.353,0,0],[-.204,.345,.312,0,0],
        [-.093,.304,.291,0,0],[-.065,.292,.27,0,0],[-.058,.256,.24,0,0]]),fabric,0,0,0);
      for(const s of [-1,1]){
        line(root,darken(fabric,.71),[[s*.333,-.232,.235],[s*.562,-.469,.301],[s*.668,-.781,.216]],.014);
      }
      line(root,accent,[[-.376,-.24,.304],[-.208,-.51,.426],[0,-.649,.484],[.208,-.51,.426],[.376,-.24,.304]],.008);
      oval(root,accent,0,-.681,.494,.053,.067,.012,true);
      oval(root,0xffebc5,0,-.676,.512,.033,.043,.011,true);
    }else{
      oval(root,fabric,.29,-.45,.576,.153,.39,.07).rotation.z=.34;
      oval(root,fabric,0,-.125,.08,.748,.265,.635).rotation.z=-.08;
      oval(root,fabric,0,-.03,.067,.762,.2,.65).rotation.z=.09;
      oval(root,0xffbc41,.135,-.235,.711,.104,.104,.055,true);
      oval(root,0xffe3a0,.135,-.235,.756,.061,.061,.018);
      line(root,0xffcc7c,[[-.61,-.188,.423],[-.398,-.225,.638],[0,-.246,.709],[.41,-.261,.636],[.623,-.198,.434]],.012);
      oval(root,0x48d2cb,.135,-.235,.778,.048,.048,.019,true);
    }
    return jacket;
  }

  if(!human){
    mesh(root,garment([
      [-.861,.413,.472,0,.011],[-.803,.637,.647,0,.05],
      [-.461,.713,.696,0,.068],[-.134,.721,.663,0,.079],[.014,.638,.542,0,.066]
    ]),jacket,0,0,0);
  }
  if(outfit===1){
    // Keep each folded layer in front of the torso at its deepest point.
    const suit=helpers.group(root,0,human?0:.016,human?0:.28);
    if(!human)suit.scale.set(.967,.795,1);
    const cotton=0xf2e6d5;
    if(human){
      tailoredShirt(suit,mesh,line,fabric);
    }else{
      lapel(suit,mesh,1,cotton,.514,[[-.242,-.17],[-.135,-.618],[0,-1.036],
        [.135,-.618],[.242,-.17],[0,-.267]]);
      for(const s of [-1,1]){
        lapel(suit,mesh,s,darken(fabric,.64),.527,[
          [.23,-.137],[.492,-.346],[.397,-.403],[.492,-.487],[.006,-1.10],[.122,-.672]
        ]);
        lapel(suit,mesh,s,0xfff9ea,.54,[[.235,-.125],[.295,-.247],[.136,-.478],
          [0,-.283],[.186,-.195]]);
        line(suit,0xc3b9af,[[s*.014,-.294,.549],[s*.136,-.472,.549],[s*.291,-.246,.549]],.006);
      }
    }
    for(let i=0;i<3;i++)oval(suit,0xac966f,0,-.425-i*.163,.526,.018,.02,.012,true);
    if(!human){
      for(const s of [-1,1])oval(suit,fabric,s*.124,-.399,.594,.148,.094,.063).rotation.z=s*.263;
      oval(suit,darken(fabric,.53),0,-.399,.64,.069,.063,.044);
    }else{
      for(const s of [-1,1]){
        line(suit,darken(fabric,.298),[[s*.474,-.493,.536],[s*.228,-.798,.536],[s*.014,-1.088,.536]],.006);
      }
      lapel(suit,mesh,1,0xf6e6ce,.509,[[.343,-.726],[.451,-.646],[.532,-.692],[.584,-.636],[.621,-.713]]);
      line(suit,darken(fabric,.59),[[.339,-.733,.515],[.625,-.709,.515]],.025);
      line(suit,darken(fabric,.184),[[.339,-.755,.514],[.625,-.731,.514]],.007);
      oval(root,accent,.002,-1.136,.519,.046,.047,.016,true);
    }
  }else{
    const mantle=helpers.group(root,0,human?-.046:.058,human?0:.021);
    if(!human){mantle.scale.set(.841,1,1.468);mantle.position.z=.106;}
    mesh(mantle,garment([
      [-.455,.954,.501,0,.026],[-.372,.906,.462,0,.024],
      [-.217,.521,.364,0,.016],[-.028,.338,.307,0,.012],[.053,.342,.316,0,.01]
    ],.054),fabric,0,0,0);
    for(const s of [-1,1]){
      line(mantle,accent,[[0,-.46,.543],[s*.45,-.443,.477],[s*.792,-.421,.322],[s*.94,-.404,.12]],.018);
      for(const [x,y,z,size] of [[.319,-.339,.503,.048],[.494,-.363,.435,.021],[.439,-.624,.468,.035]]){
        crest(mantle,mesh,s*x,y,z,size);
      }
    }
    oval(mantle,accent,0,-.456,.542,.133,.142,.034,true);
    oval(mantle,0x274960,0,-.456,.573,.113,.119,.033,true);
    crest(mantle,mesh,0,-.454,.612,.082);
  }
  return jacket;
}

export function sleeves(root,helpers,jacket,skin,arms){
  const {mesh,group,oval}=helpers;
  const hem=new THREE.Plane(new THREE.Vector3(0,1,0),1.72);
  for(const s of [-1,1]){
    const shoulder=group(root,s*.778,-.584,-.013);
    mesh(shoulder,garment([
      [-.627,.018,.047,0,0],[-.542,.203,.239,0,0],[-.27,.239,.276,0,0],
      [.031,.214,.271,0,0],[.158,.19,.194,-s*.063,0],[.24,.094,.109,-s*.141,0],[.277,.034,.047,-s*.207,0]
    ]),jacket,0,0,0);
    const elbow=group(shoulder,0,-.445,.024);
    mesh(elbow,garment([[-.133,.048,.044,0,0],[-.057,.193,.21,0,0],
      [.154,.181,.202,0,0],[.432,.144,.143,0,0],[.502,.136,.139,0,0]]),jacket,0,0,0);
    const cuff=mesh(elbow,new THREE.TorusGeometry(.124,.021,10,36),0xf0d9b2,0,.487,0);
    cuff.rotation.x=Math.PI/2;
    const hand=group(elbow,0,.635,0);
    oval(hand,skin,0,0,0,.136,.186,.073);
    for(let j=0;j<4;j++){
      const finger=oval(hand,skin,s*(j-1.5)*.068,.195,0,.036,[.134,.158,.141,.106][j],.043);
      finger.rotation.z=s*(1.5-j)*.149;
    }
    oval(hand,skin,-s*.139,.019,0,.055,.135,.051).rotation.z=s*.57;
    shoulder.traverse(child=>{if(child.isMesh)child.material.clippingPlanes=[hem]});
    arms.push({shoulder,elbow,hand});
  }
  return hem;
}
