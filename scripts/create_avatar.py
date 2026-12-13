"""Generate Aster, an original rigid humanoid VRM 1.0 asset with facial morph targets.
No third-party artwork or Python dependencies. Renderer validation is separate.
"""
import json, math, struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
buf=bytearray(); views=[]; access=[]; meshes=[]; nodes=[]

def accessor(values,kind='VEC3',target=34962,integer=False):
    while len(buf)%4:buf.append(0)
    offset=len(buf); flat=[x for v in values for x in v] if kind!='SCALAR' else values
    buf.extend(struct.pack('<'+('H' if integer else 'f')*len(flat),*flat));view=len(views);views.append({'buffer':0,'byteOffset':offset,'byteLength':len(buf)-offset,'target':target})
    a={'bufferView':view,'componentType':5123 if integer else 5126,'count':len(values),'type':kind}
    if kind=='VEC3':a.update(min=[min(v[i] for v in values) for i in range(3)],max=[max(v[i] for v in values) for i in range(3)])
    access.append(a);return len(access)-1

def node(name,position=(0,0,0),parent=None,mesh=None):
    n={'name':name,'translation':list(position)}
    if mesh is not None:n['mesh']=mesh
    idx=len(nodes);nodes.append(n)
    if parent is not None:nodes[parent].setdefault('children',[]).append(idx)
    return idx

def ellipsoid(name,parent,pos,scale,material,morph=None):
    vertices=[];normals=[];indices=[];lat=14;lon=24
    for j in range(lat+1):
        theta=math.pi*j/lat
        for i in range(lon+1):
            phi=2*math.pi*i/lon;n=(math.sin(theta)*math.cos(phi),math.cos(theta),math.sin(theta)*math.sin(phi));vertices.append(tuple(n[k]*scale[k] for k in range(3)));raw=[n[k]/scale[k] for k in range(3)];l=math.sqrt(sum(v*v for v in raw));normals.append(tuple(v/l for v in raw))
    for j in range(lat):
        for i in range(lon):
            a=j*(lon+1)+i;b=a+lon+1;indices.extend([a,a+1,b,a+1,b+1,b])
    primitive={'attributes':{'POSITION':accessor(vertices),'NORMAL':accessor(normals)},'indices':accessor(indices,'SCALAR',34963,True),'material':material}
    m={'name':name,'primitives':[primitive]}
    if morph:
        primitive['targets']=[{'POSITION':accessor([tuple(v[k]*(f[k]-1) for k in range(3)) for v in vertices])} for f in morph];m['weights']=[0]*len(morph)
    meshes.append(m);return node(name,pos,parent,len(meshes)-1)

hips=node('Hips',(0,.84,0));spine=node('Spine',(0,.20,0),hips);chest=node('Chest',(0,.24,0),spine);neck=node('Neck',(0,.23,0),chest);head=node('Head',(0,.13,0),neck)
bones={'hips':hips,'spine':spine,'chest':chest,'neck':neck,'head':head}
ellipsoid('Pelvis',hips,(0,.025,0),(.20,.13,.13),0);ellipsoid('Torso',chest,(0,-.08,0),(.23,.25,.145),0);ellipsoid('Core',chest,(0,-.08,.139),(.085,.085,.016),2)
ellipsoid('Helmet',head,(0,.085,0),(.24,.23,.205),0);ellipsoid('Visor',head,(0,.08,.155),(.205,.165,.077),1)
left=ellipsoid('Left eye',head,(.079,.115,.222),(.024,.047,.013),2,[(1,.05,1),(1.25,.65,1)])
right=ellipsoid('Right eye',head,(-.079,.115,.222),(.024,.047,.013),2,[(1,.05,1),(1.25,.65,1)])
mouth=ellipsoid('Mouth',head,(0,.012,.227),(.039,.007,.01),2,[(.72,5,1),(.6,3.5,1),(1.3,1.5,1)])
for side,sign in [('left',1),('right',-1)]:
    shoulder=node(side+'Shoulder',(sign*.14,.13,0),chest);upper=node(side+'UpperArm',(sign*.12,0,0),shoulder);lower=node(side+'LowerArm',(sign*.25,0,0),upper);hand=node(side+'Hand',(sign*.23,0,0),lower)
    for key,idx in [('Shoulder',shoulder),('UpperArm',upper),('LowerArm',lower),('Hand',hand)]:bones[side+key]=idx
    ellipsoid(side+'Upper arm',upper,(sign*.12,0,0),(.14,.063,.063),0);ellipsoid(side+'Forearm',lower,(sign*.11,0,0),(.13,.052,.052),3);ellipsoid(side+'Palm',hand,(sign*.055,0,0),(.07,.047,.035),0)
    leg=node(side+'UpperLeg',(sign*.105,-.075,0),hips);shin=node(side+'LowerLeg',(0,-.36,0),leg);foot=node(side+'Foot',(0,-.34,0),shin)
    for key,idx in [('UpperLeg',leg),('LowerLeg',shin),('Foot',foot)]:bones[side+key]=idx
    ellipsoid(side+'Thigh',leg,(0,-.16,0),(.079,.19,.076),3);ellipsoid(side+'Shin',shin,(0,-.15,0),(.066,.17,.07),0);ellipsoid(side+'Boot',foot,(0,-.025,.047),(.086,.067,.14),0)

def mat(name,color,emission=None):
    m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*color,1],'metallicFactor':.15,'roughnessFactor':.55},'doubleSided':True}
    if emission:m['emissiveFactor']=emission
    return m

def bind(node,index,weight=1):return {'node':node,'index':index,'weight':weight}
expressions={'aa':{'morphTargetBinds':[bind(mouth,0)]},'ih':{'morphTargetBinds':[bind(mouth,2)]},'ou':{'morphTargetBinds':[bind(mouth,1)]},'ee':{'morphTargetBinds':[bind(mouth,2)]},'oh':{'morphTargetBinds':[bind(mouth,1)]},'blink':{'morphTargetBinds':[bind(left,0),bind(right,0)]},'happy':{'morphTargetBinds':[bind(left,1),bind(right,1),bind(mouth,2,.4)]}}
vrm={'specVersion':'1.0','meta':{'name':'Aster','version':'1.0','authors':['OpenPresence project'],'licenseUrl':'https://vrm.dev/licenses/1.0/','avatarPermission':'everyone','commercialUsage':'corporation','allowRedistribution':True,'modification':'allowModificationRedistribution','creditNotation':'unnecessary','otherLicenseUrl':'https://creativecommons.org/publicdomain/zero/1.0/'},'humanoid':{'humanBones':{k:{'node':v} for k,v in bones.items()}},'expressions':{'preset':expressions}}
doc={'asset':{'version':'2.0','generator':'OpenPresence original procedural avatar generator'},'scene':0,'scenes':[{'nodes':[hips]}],'nodes':nodes,'meshes':meshes,'materials':[mat('Porcelain',(.76,.82,.77)),mat('Obsidian',(.025,.046,.05)),mat('Mint light',(.38,.85,.59),(.2,.65,.35)),mat('Slate',(.22,.31,.28))],'accessors':access,'bufferViews':views,'buffers':[{'byteLength':len(buf)}],'extensionsUsed':['VRMC_vrm'],'extensions':{'VRMC_vrm':vrm}}
j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*((-len(j))%4);buf.extend(b'\0'*((-len(buf))%4));glb=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
out=root/'web/characters/aster.vrm';out.write_bytes(glb);print(f'{out.name}: {len(glb):,} bytes, {len(nodes)} nodes, {len(meshes)} meshes, {len(expressions)} expressions')
