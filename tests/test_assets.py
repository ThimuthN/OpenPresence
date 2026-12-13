import json, struct
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
def test_bundled_vectors():
    for name in ['nova','miso','orbit']:
        tree=ET.parse(ROOT/f'web/characters/{name}.svg');assert tree.getroot().tag.endswith('svg')
def test_vrm_structure():
    raw=(ROOT/'web/characters/aster.vrm').read_bytes();magic,version,total,jlen,jtype=struct.unpack_from('<IIIII',raw)
    assert (magic,version,total,jtype)==(0x46546c67,2,len(raw),0x4e4f534a)
    doc=json.loads(raw[20:20+jlen]);length,btype=struct.unpack_from('<II',raw,20+jlen);assert btype==0x004e4942 and length==len(raw)-28-jlen
    v=doc['extensions']['VRMC_vrm'];assert v['specVersion']=='1.0'
    assert {'hips','spine','head','leftUpperLeg','rightUpperLeg','leftLowerLeg','rightLowerLeg','leftFoot','rightFoot','leftUpperArm','rightUpperArm','leftLowerArm','rightLowerArm','leftHand','rightHand'}<=set(v['humanoid']['humanBones'])
    for view in doc['bufferViews']:assert view['byteOffset']+view['byteLength']<=length
    for expr in v['expressions']['preset'].values():
        for b in expr['morphTargetBinds']:assert b['index']<len(doc['meshes'][doc['nodes'][b['node']]['mesh']]['weights'])

def test_original_sage_character_has_animation_rig():
    tree=ET.parse(ROOT/'web/characters/sage.svg')
    ids={e.get('id') for e in tree.iter()}
    classes={c for e in tree.iter() for c in e.get('class','').split()}
    assert 'mouth' in ids
    assert {'float','head','eyes','body'}<=classes
