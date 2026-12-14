"""Exercise live avatar previews and persistent, per-agent saves on localhost."""
import os
from pathlib import Path
import socket
import tempfile
import threading
import time

import uvicorn
from playwright.sync_api import sync_playwright


def exercise(page, library):
    initial = library.agents()
    page.wait_for_selector('#openAvatarChooser:enabled')
    page.focus('#openAvatarChooser')
    page.keyboard.press('Enter')
    dialog = page.locator('#avatarChooser')
    dialog.wait_for()
    page.wait_for_selector('#avatarChooserPreview[data-ready=true][data-look=fox]')
    assert page.locator('#avatarChoices [role=radio]').count() == 15
    assert page.inner_text('#avatarChooserTitle') == 'Choose a look for ' + page.inner_text('#avatarName')
    assert page.inner_text('#avatarChoices [data-look=ink]') == 'Cat'
    assert page.inner_text('#avatarChoices [data-look=nova]') == 'Classic'
    assert page.locator('#avatarChoices [data-look=fox]').evaluate('el=>el===document.activeElement')
    assert page.inner_text('#avatarChooserDescription') == 'Your custom look'
    page.keyboard.press('ArrowRight')
    page.wait_for_selector('#avatarChooserPreview[data-ready=true][data-look=human] canvas')
    page.keyboard.press('ArrowDown')
    page.wait_for_selector('#avatarChooserPreview[data-ready=true][data-look=rabbit] canvas')
    page.keyboard.press('Escape')
    dialog.wait_for(state='hidden')
    assert page.locator('#openAvatarChooser').evaluate('el=>el===document.activeElement')
    assert page.locator('#avatarChooserPreview canvas').count() == 0
    assert library.agents() == initial

    page.click('#openAvatarChooser')
    page.wait_for_function("""()=>[...document.querySelectorAll('#avatarChoices img')].every(
        image=>image.complete&&image.naturalWidth>0)""")
    for look in ('ink','anime','cyber','presenter','bear','rabbit','dragon','unicorn','aster', 'nova', 'orbit', 'miso', 'sage'):
        page.click(f'#avatarChoices [data-look={look}]')
        page.wait_for_selector(f'#avatarChooserPreview[data-ready=true][data-look={look}]')
        assert page.locator('#stage').get_attribute('data-character') == initial[0]['avatar']
    page.click('#avatarChoices [data-look=anime]')
    page.click('#lookWardrobe [data-outfit="1"]')
    page.wait_for_selector('#avatarChooserPreview[data-code="f1-5122001-11"][data-ready=true] canvas')
    page.click('#avatarChoices [data-look=ink]')
    page.click('#lookWardrobe [data-outfit="2"]')
    page.wait_for_selector('#avatarChooserPreview[data-code="ink-02"][data-ready=true] canvas')
    page.click('#cancelAvatarChoice')
    dialog.wait_for(state='hidden')
    assert library.agents() == initial

    page.click('[data-page=studio]')
    page.fill('#name', 'Unsaved name')
    page.click('#studioAvatarChooser')
    page.set_viewport_size({'width':390, 'height':844})
    page.evaluate("document.documentElement.dataset.theme='dark'")
    page.click('#avatarChoices [data-look=dragon]')
    page.wait_for_selector('#avatarChooserPreview[data-ready=true][data-look=dragon]')
    page.click('#lookWardrobe [data-outfit="1"]')
    page.wait_for_selector('#avatarChooserPreview[data-code="f1-33110-01"][data-ready=true] canvas')
    assert dialog.evaluate('el=>el.scrollWidth<=el.clientWidth')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.route('**/api/agents/default', lambda r: r.fulfill(status=409, json={'detail':'Test conflict'}), times=1)
    page.click('#saveAvatarChoice')
    page.get_by_text('Test conflict').wait_for()
    assert dialog.is_visible() and library.agents() == initial
    page.click('#saveAvatarChoice')
    dialog.wait_for(state='hidden')
    assert page.input_value('#name') == 'Unsaved name'
    assert library.agents() == [dict(initial[0], avatar='f1-33110-01'), initial[1]]
    page.reload()
    page.wait_for_selector('#stage[data-character="f1-33110-01"] canvas')
    assert page.inner_text('#avatarName') == 'Ari'
    assert page.locator('#avatarMount canvas').count() == 1

    # A core-only install can still choose an illustration. A missing WebGL
    # bundle must not silently commit a 3D look the user could not preview.
    page.route('**/assets/vendor/vrm.js', lambda route: route.abort())
    page.reload()
    page.click('#openAvatarChooser')
    page.get_by_text('This look needs the 3D renderer', exact=False).wait_for()
    assert page.is_disabled('#saveAvatarChoice')
    page.click('#avatarChoices [data-look=orbit]')
    page.click('#saveAvatarChoice')
    dialog.wait_for(state='hidden')
    assert library.agents() == [dict(initial[0], avatar='orbit'), initial[1]]


with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
    os.environ['OPENPRESENCE_DB'] = str(Path(tmp) / 'library.db')
    from openpresence import library
    from openpresence.app import BOOTSTRAP_TOKEN, app

    profile = dict(name='Ari', personality='Be brief.', avatar='f1-03421', accent='#aabbee')
    library.save_agent('default', profile)
    library.set_voice_preferences('default', {'voice':'bf_emma', 'rate':187, 'speak':False})
    library.set_engine_preferences('default', {'model':'local:qa'})
    library.save_agent(None, dict(profile, name='Morgan', avatar='ink'))
    sock.bind(('127.0.0.1', 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level='error'))
    thread = threading.Thread(target=server.run, kwargs={'sockets':[sock]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        with sync_playwright() as pw:
            gpu = ['--use-angle=d3d11','--enable-gpu'] if os.getenv('OP_AVATAR_GPU') else [
                '--use-angle=swiftshader','--enable-unsafe-swiftshader']
            browser = pw.chromium.launch(args=['--use-gl=angle',*gpu])
            page = browser.new_page(viewport={'width':1440,'height':900}, reduced_motion='reduce')
            page.set_default_timeout(15000)
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.add_init_script("""window.initialLooks = [];
              new MutationObserver(changes=>{
                for(const change of changes) if(change.target.id==='stage')
                  initialLooks.push(change.target.dataset.character);
              }).observe(document,{attributes:true,subtree:true,attributeFilter:['data-character']});""")
            page.goto(f'http://127.0.0.1:{sock.getsockname()[1]}/#op={BOOTSTRAP_TOKEN}')
            page.wait_for_selector('#stage[data-character="f1-03421"] canvas')
            assert page.evaluate('initialLooks[0]') == 'f1-03421', page.evaluate('initialLooks')
            exercise(page, library)
            assert not errors, errors
            browser.close()
    finally:
        server.should_exit = True
        thread.join(10)
print('PASS: 15 looks, wardrobe, keyboard, cancellation, mobile retry, per-agent save, reload and 2D fallback')
