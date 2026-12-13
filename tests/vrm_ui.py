"""Actual optional Three-VRM renderer smoke in Chromium/SwiftShader.
Requires `npm install --ignore-scripts && npm run vendor` and Playwright Chromium.
No downloaded character assets; use our bundled original Aster.
"""
import base64
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
bundle=Path(os.environ.get('OP_RENDERER_BUNDLE',ROOT/'web/vendor/vrm.js'))
gpu=os.getenv('OP_AVATAR_GPU')=='1'
if not bundle.is_file():
    raise RuntimeError('Build the optional VRM renderer first: npm run vendor')
model=base64.b64encode((ROOT/'web/characters/aster.vrm').read_bytes()).decode()
with sync_playwright() as p:
    backend=['--use-angle=d3d11','--enable-gpu'] if gpu else ['--use-angle=swiftshader','--enable-unsafe-swiftshader']
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
        args=['--no-sandbox','--use-gl=angle',*backend])
    page=browser.new_page(viewport={'width':900,'height':700})
    errors=[];requests=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('https:','http:')) else None)
    page.set_content('<body style="background:#223438;margin:0"><div id="mount" style="width:540px;height:620px;margin:auto"></div></body>')
    report=page.evaluate('''async ({bundle,model})=>{
      const url=URL.createObjectURL(new Blob([bundle],{type:'text/javascript'}));
      try{window.avatarModule=await import(url);}finally{URL.revokeObjectURL(url);}
      const mount=document.querySelector('#mount');
      const file=new Blob([Uint8Array.from(atob(model),c=>c.charCodeAt(0))]);
      window.avatar=await avatarModule.loadAvatar(file,mount);
      const canvas=mount.querySelector('canvas');const gl=canvas.getContext('webgl2');
      if(!gl)throw Error('WebGL2 unavailable');
      window.capture=()=>{const c=mount.querySelector('canvas'),g=c.getContext('webgl2'),pixels=new Uint8Array(c.width*c.height*4);g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,pixels);let nonzero=0,hash=2166136261;for(let i=0;i<pixels.length;i++){if(i%4===3&&pixels[i])nonzero++;hash=Math.imul(hash^pixels[i],16777619)>>>0;}return {nonzero,hash,width:c.width,height:c.height};};
      return capture();
    }''',{'bundle':bundle.read_text(encoding='utf-8'),'model':model})
    renderer=page.evaluate('''()=>{
      const gl=document.querySelector('canvas').getContext('webgl2');
      return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL||gl.RENDERER)
    }''')
    if gpu:
        assert 'Direct3D11' in renderer and not any(name in renderer.lower() for name in
            ['swiftshader','microsoft basic','warp','software']),renderer
    assert report['nonzero']>1000,report
    page.wait_for_timeout(80)
    speaking=page.evaluate("()=>{avatar.update('speaking',.9,true,'neutral','round');return capture();}")
    assert speaking['nonzero']>1000 and speaking['hash']!=report['hash'],(report,speaking)
    assert page.locator('canvas').get_attribute('data-mouth')=='0.90'
    if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.evaluate('avatar.dispose()');assert page.locator('canvas').count()==0
    # Exercise each rig and verify visemes change rendered pixels even with idle motion off.
    page.evaluate("""() => {window.friend=avatarModule.createFriend(document.querySelector('#mount'),'f1-00000')}""")
    fingerprints=set()
    for code in ['00000','11111','22222','33310','44202','5201010','5443232']:
        poses=page.evaluate("""code=>{
            friend.configure('f1-'+code);
            return ['closed','round','wide','teeth','open','closed'].map(pose=>{
                friend.update('speaking',.84,true,'neutral',pose);
                return capture().hash;
            });
        }""",code)
        assert len(set(poses))==5 and poses[0]==poses[-1],(code,poses)
        fingerprints.add(poses[0])
    # Tiny changes in loudness should move the same lips, including around
    # the old .046 threshold where a separate, already-open jaw used to pop in.
    for code in ['00000','5201010']:
        small,large=page.evaluate("""code=>{
            friend.configure('f1-'+code);
            const c=document.querySelector('canvas'),gl=c.getContext('webgl2');
            const frame=level=>{
                friend.update('speaking',level,true);
                const pixels=new Uint8Array(c.width*c.height*4);
                gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
                return pixels;
            };
            const baseline=frame(.036);
            const difference=pixels=>pixels.reduce((sum,v,i)=>sum+Math.abs(v-baseline[i]),0);
            return [difference(frame(.056)),difference(frame(.6))];
        }""",code)
        assert 0<small<large/3,(code,small,large)
    # Force real draws through two style changes, including a reduced-motion
    # interruption. Gaze, an accent and a wave must not leak into the rest pose.
    before,moving,after=page.evaluate("""()=>{
        friend.update('idle',0,true);
        const before=capture().hash;
        friend.update('speaking',.72,false,'neutral','wide',6,4);
        friend.wave();
        const moving=capture().hash;
        friend.configure('f1-11111');
        friend.update('recording',0,true);
        friend.configure('f1-5201010');
        friend.update('idle',0,true,'neutral',null,-6,-4);
        return [before,moving,capture().hash];
    }""")
    assert before==after and before!=moving,(before,moving,after)
    assert len(fingerprints)==7
    assert page.evaluate("""()=>{try{friend.configure('f1-<svg>');return false}catch{return true}}""")
    # Expressions must remain legible even when all idle movement is off.
    # Interruption during a tooth-bearing phoneme must restore the rest pose.
    for code in ['5201010','5122001-10','5331002-21','5130002-31']:
        expressions=page.evaluate("""code=>{
            friend.configure('f1-'+code)
            const frame=(state,expression,pose=null)=>{
                friend.update(state,.92,true,expression,pose)
                return capture().hash
            }
            return [frame('idle','neutral'),frame('idle','happy'),frame('idle','surprised'),
                frame('speaking','neutral','teeth'),frame('recording','neutral'),frame('idle','neutral')]
        }""",code)
        assert len(set(expressions[:5]))==5 and expressions[0]==expressions[-1],(code,expressions)
    # Palette variations with the same short haircut must retain each face family.
    result=page.evaluate("""()=>{
      const heads=['00010','11211','22422','33110','42200','5201010','5130002','5331002','5122001'];
      const styles=new Set();
      let count=0
      for(const code of heads){
        for(const style of code.startsWith('5')?[0,1,2,3]:[0]){
          for(const look of [0,1,2]){
            friend.configure('f1-'+code+'-'+style+look)
            friend.update('idle',0,true)
            const {nonzero,hash}=capture()
            if(nonzero<5000)throw Error('Empty '+code)
            styles.add(hash)
            count++
          }
        }
      }
      for(const invalid of ['f1-00010-11','f1-5331002-40','f1-5130002-13','f1-5130002-00-10']){
        let denied=false
        try{friend.configure(invalid)}catch{denied=true}
        if(!denied)throw Error('Accepted invalid '+invalid)
      }
      return {unique:styles.size,count}
    }""")
    assert result['count']==result['unique'],result
    page.evaluate('friend.dispose()')
    assert page.locator('canvas').count()==0
    # Failure must not leave a new GPU canvas mounted or trigger a network fetch.
    failed=page.evaluate("async()=>{try{await avatarModule.loadAvatar(new Blob([new Uint8Array(32)]),document.querySelector('#mount'));return false}catch{return true}}")
    assert failed and page.locator('canvas').count()==0 and not errors and not requests,(errors,requests)
    browser.close()
print(json.dumps({'custom_3d_styles_checked':len(fingerprints),'actual_webgl':True,'renderer':renderer,'style_matrix':result,'rest':report,'speaking':speaking,'cleanup':True,'external_requests':0},indent=2))
