"""Actual bundled 3D mesh animation through Canvas2D; no third-party JS."""
import base64,os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':900,'height':700});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content('<body style="background:#223438;margin:0"><div id="mount" style="width:540px;height:620px;margin:auto"></div></body>')
    page.add_script_tag(content=(ROOT/'web/aster.js').read_text(encoding='utf-8').replace('export function','function').replace('export async function','async function'))
    data=base64.b64encode((ROOT/'web/characters/aster.vrm').read_bytes()).decode()
    page.evaluate('''async data=>{window.avatar=await loadAster(new Blob([Uint8Array.from(atob(data),c=>c.charCodeAt(0))]),document.querySelector('#mount'));window.avatar.update('idle',0,true)}''',data)
    page.wait_for_timeout(70)
    page.evaluate("avatar.update('idle',0,true)")
    before=page.locator('canvas').evaluate('c=>c.toDataURL()')
    assert page.locator('canvas').evaluate("c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>0)")
    page.wait_for_timeout(70);page.evaluate("avatar.update('speaking',.9,true)")
    assert page.locator('canvas').get_attribute('data-mouth')=='0.90'
    assert page.locator('canvas').evaluate('c=>c.toDataURL()')!=before
    page.wait_for_timeout(70);page.evaluate("avatar.update('idle',0,true,'happy')");assert page.locator('canvas').get_attribute('data-expression')=='happy';assert page.locator('canvas').evaluate('c=>c.toDataURL()')!=before
    page.wait_for_timeout(70);page.evaluate("avatar.update('idle',0,true,'surprised')");assert page.locator('canvas').get_attribute('data-mouth')=='0.70'
    if os.getenv('OP_SCREENSHOT'):page.screenshot(path=os.environ['OP_SCREENSHOT'])
    page.evaluate('avatar.dispose()');assert page.locator('canvas').count()==0
    assert not errors,errors
    browser.close()
print('PASS: original mesh rendered, facial morph changed pixels, dispose removed canvas.')
