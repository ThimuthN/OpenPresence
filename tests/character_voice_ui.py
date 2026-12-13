"""Real local settings and private chat behavior. Controlled text model and speech fixture."""
import json

from direct_room_ui import run, tone_wav


def exercise(browser, address, key, temp, live):
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    errors, speech, prompts = [], [], []
    page.set_default_timeout(25000)
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.on('request', lambda r: errors.append('unexpected request') if
            r.url.startswith('http') and not r.url.startswith(address) else None)
    session = page.request.get(address+'api/session', headers={'x-op-bootstrap':key}).json()
    auth = {'x-op-token':session['token']}
    profile = dict(name='Nova', personality='Original.', avatar='ink', accent='#466742')
    assert page.request.put(address+'api/agents/default', headers=auth, data=profile).ok

    if not live:
        session.update(studio_voice=True,studio_voices=['af_heart','af_bella','am_michael','bf_emma'],
                       kitten_voices=['kt_jasper','kt_bella'])
        page.route('**/api/session', lambda route: route.fulfill(json=session))

    def synthesize(route):
        speech.append(route.request.post_data_json)
        if live:
            return route.continue_()
        route.fulfill(body=tone_wav(),content_type='audio/wav')

    def chat(route):
        prompts.append(route.request.post_data_json)
        route.fulfill(body=json.dumps({'delta':'I can help.'})+'\n{"done":true}\n',
                      content_type='application/x-ndjson')

    page.route('**/api/speech', synthesize)
    page.route('**/api/chat', chat)
    page.goto(address+'#op='+key)
    page.wait_for_selector('#openAvatarChooser:enabled')
    page.click('#voiceSetup')
    page.wait_for_selector('#voiceChooser[open] #stage')
    assert page.input_value('#characterHello') == 'Meow!'
    page.click('[data-tone=playful]')
    page.select_option('#characterEngine','studio')
    page.select_option('#secondVoice','af_bella')
    assert not page.locator('#secondVoice option[value=bf_emma]').count()
    page.fill('#secondWeight','35')
    page.fill('#characterRate','160')
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=speaking]')
    assert speech[-1]['text'].startswith('Meow!') and speech[-1]['mix_percent']==35
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=idle]')
    page.click('#voiceSave')
    page.wait_for_selector('#voiceChooser',state='hidden')
    page.wait_for_selector('#companion #stage')
    page.reload()
    page.wait_for_selector('#openAvatarChooser:enabled')
    page.click('#voiceSetup')
    assert page.input_value('#secondVoice')=='af_bella' and page.input_value('#characterRate')=='160'
    assert page.input_value('#characterPersona').startswith('Playful')
    page.select_option('#characterEngine','kitten')
    assert page.is_hidden('#voiceBlend')
    assert page.input_value('#voiceChoices')=='kt_jasper'
    page.set_viewport_size({'width':375,'height':760})
    assert page.locator('#voiceChooser').evaluate('(el)=>el.scrollWidth<=el.clientWidth+1')
    page.keyboard.press('Escape')
    page.wait_for_selector('#voiceChooser',state='hidden')
    page.set_viewport_size({'width':1440,'height':900})
    if not live:
        for question in ('Ready?','Still there?'):
            page.fill('#prompt',question)
            page.click('#send')
            page.wait_for_selector('#send:enabled')
        assert prompts[0]['personality'].startswith('Playful')
        assert prompts[1]['messages'][1]['content']=='Meow! I can help.'
        assert page.inner_text('#messages').count('Meow!')==1
        assert speech[-1]['voice_provider']=='studio' and speech[-1]['mix_percent']==35
    if not live:
        # Opening a profile on an older pack must not silently swap its blend.
        session['studio_voices']=['af_heart','am_michael','bf_emma','bm_george']
        page.reload()
        page.wait_for_selector('#openAvatarChooser:enabled')
        page.click('#voiceSetup')
        page.wait_for_selector('#voiceChooser[open]')
        assert page.is_disabled('#audition') and page.input_value('#voiceChoices')==''
        page.fill('#characterPersona','Calm')
        assert 'unavailable' in page.inner_text('#voiceChoiceStatus')
        page.click('#voiceSave')
        page.wait_for_selector('#voiceChooser',state='hidden')
        agents=page.request.get(address+'api/agents',headers=auth).json()
        assert agents[0]['character_settings']['ink']['voice']['mix_voice']=='af_bella'
    page.click('#voiceSetup')
    page.click('#voiceReset')
    page.wait_for_selector('#voiceChooser',state='hidden')
    agents=page.request.get(address+'api/agents',headers=auth).json()
    assert not agents[0].get('character_settings') and agents[0]['personality']=='Original.'
    assert not errors, errors
    context.close()
    print('PASS character preview, stop, persistence, cancel, responsive layout and reset.',
          'Packaged speech.' if live else 'Fixture speech and first-turn greeting.')


if __name__=='__main__':
    run(exercise)
