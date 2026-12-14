"""Real local settings and private chat behavior. Controlled text model and speech fixture."""
import base64
import json

from direct_room_ui import run, tone_wav


def check_design(page, address, auth, session, speech, prompts):
    """Exercise the opt-in designer without a GPU, voice model or external connection."""
    presets = {'qd_warm':'Gentle and reassuring.', 'qd_bright':'Light and enthusiastic.',
               'qd_calm':'A quiet voice at a measured pace.', 'qd_direct':'Clear, precise diction.'}
    session.update(qwen_voices=list(presets), qwen_presets=presets)

    def reopen():
        page.reload()
        page.wait_for_selector('#openAvatarChooser:enabled')
        page.click('#voiceSetup')
        page.wait_for_selector('#voiceChooser[open]')

    def stored():
        return page.request.get(address+'api/agents',headers=auth).json()[0]['character_settings']['ink']

    reopen()
    assert not page.locator('#voiceProvider option[value=qwen]').count()
    assert page.is_hidden('#voiceDesignGroup')
    states = [False, True]

    def design_status(route):
        assert route.request.method == 'GET'
        assert route.request.headers.get('x-op-token')
        route.fulfill(json={'ready': states.pop(0) if states else True})

    page.route('**/api/speech/design-status', design_status)
    page.select_option('#characterEngine','qwen')
    page.wait_for_selector('#voiceDesignNote:has-text("First use")')
    page.wait_for_selector('#voiceDesignNote:has-text("Voice model loaded")')
    assert page.is_hidden('#voicePace') and page.is_hidden('#voiceBlend')
    assert page.input_value('#voiceDesign') == presets['qd_warm']
    assert page.get_attribute('#voiceDesign', 'maxlength') == '300'
    page.select_option('#voiceChoices','qd_calm')
    assert page.input_value('#voiceDesign') == presets['qd_calm']
    page.fill('#voiceDesign','Try a different sound.')
    page.click('#voiceUsePreset')
    assert page.input_value('#voiceDesign') == presets['qd_calm']
    failed = []

    def fail(route):
        failed.append(route.request.post_data_json)
        route.fulfill(status=503,json={'detail':'Local designer unavailable.'})

    endpoint = '**/api/speech/stream'
    page.route(endpoint,fail,times=1)
    page.click('#audition')
    page.wait_for_selector('#voiceChoiceStatus:has-text("Local designer unavailable.")')
    assert failed[0]['voice']=='qd_calm' and 'voice_design' not in failed[0]
    assert failed[0]['rate']==165 and 'mix_voice' not in failed[0]
    for body, message in [('{"error":"Engine stopped."}\n','Engine stopped.'),
                          ('{"pcm":"AAAAAA=="}\n','stream was incomplete')]:
        page.route(endpoint,lambda route:route.fulfill(content_type='application/x-ndjson',body=body),times=1)
        page.click('#audition')
        page.wait_for_selector(f'#voiceChoiceStatus:has-text("{message}")')
    # Deliver a fragmented NDJSON line and a second packet but never send
    # done. Playback must begin immediately and stop must close the stream.
    def packet(repeats):
        pcm = base64.b64encode(tone_wav()[44:24044] * repeats).decode('ascii')
        return json.dumps({'pcm':pcm})+'\n'
    page.evaluate("""packet=>{
      const original=window.fetch;
      window.probe={aborted:false,cancelled:false,starts:[],stops:0};
      const start=AudioBufferSourceNode.prototype.start;
      const stop=AudioBufferSourceNode.prototype.stop;
      AudioBufferSourceNode.prototype.start=function(at){
        probe.starts.push([at,this.buffer.duration,this.buffer.sampleRate]);
        return start.call(this,at);
      };
      AudioBufferSourceNode.prototype.stop=function(){probe.stops++;return stop.call(this)};
      window.fetch=(url,request)=>{
        if(url!=='/api/speech/stream')return original(url,request);
        window.fetch=original;
        request.signal.addEventListener('abort',()=>{probe.aborted=true});
        return Promise.resolve(new Response(new ReadableStream({
          start(c){
            const encoder=new TextEncoder();
            c.enqueue(encoder.encode(packet.slice(0,40)));
            c.enqueue(encoder.encode(packet.slice(40)+packet));
          },
          cancel(){probe.cancelled=true}
        }),{headers:{'Content-Type':'application/x-ndjson'}}));
      };
    }""", packet(8))  # Keep queued audio live while a slow CI runner sends Stop.
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=speaking]')
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=idle]')
    probe = page.evaluate('window.probe')
    assert probe['aborted'] and probe['cancelled'] and probe['stops'] > 0, probe
    first, second = probe['starts']
    assert first[2]==24000 and abs(first[0]+first[1]-second[0])<.00001

    def stream(route):
        speech.append(route.request.post_data_json)
        route.fulfill(content_type='application/x-ndjson',body=packet(1)*3+'{"done":true}\n')

    page.route(endpoint, stream)
    page.fill('#voiceDesign','A quiet alto.\nLeave a beat after each thought.')
    direction='A quiet alto. Leave a beat after each thought.'
    assert page.input_value('#voiceDesign') == direction
    page.select_option('#voiceChoices','qd_direct')
    assert page.input_value('#voiceDesign') == presets['qd_direct']
    page.select_option('#voiceChoices','qd_calm')
    assert page.input_value('#voiceDesign') == direction
    page.set_viewport_size({'width':375,'height':790})
    assert page.locator('#voiceChooser').evaluate('(el)=>el.scrollWidth<=el.clientWidth+1')
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=speaking]')
    assert speech[-1]['voice_design']==direction
    page.click('#audition')
    page.wait_for_selector('#stage[data-state=idle]')
    page.click('#voiceSave')
    page.wait_for_selector('#voiceChooser',state='hidden')
    assert stored()['voice']['voice_design']==direction
    page.set_viewport_size({'width':1440,'height':900})
    reopen()
    assert page.input_value('#voiceDesign')==direction
    page.keyboard.press('Escape')
    page.wait_for_selector('#voiceChooser',state='hidden')
    count = len(speech)
    page.fill('#prompt','Ready for a new question?')
    page.click('#send')
    page.wait_for_selector('#send:enabled')
    assert len(speech)==count+1 and speech[-1]['text']=='I can help.'
    assert speech[-1]['voice_provider']=='qwen' and speech[-1]['voice_design']==direction
    assert direction not in json.dumps(prompts)
    assert direction not in page.evaluate("localStorage.getItem('op.config')")
    session['qwen_voices']=[]
    reopen()
    assert page.is_disabled('#audition') and page.is_hidden('#voiceDesignGroup')
    page.fill('#characterPersona','Short answers.')
    page.click('#voiceSave')
    page.wait_for_selector('#voiceChooser',state='hidden')
    assert stored()['voice']['voice_design']==direction
    page.click('#voiceSetup')
    page.click('#voiceReset')
    page.wait_for_selector('#voiceChooser',state='hidden')
    session.update(qwen_voices=list(presets),studio_voice=False,kitten_voices=[],
                   speech=False,neural_speech_installed=False)
    reopen()
    assert page.input_value('#characterEngine')=='' and page.is_disabled('#audition')
    page.fill('#characterPersona','Calm')
    page.click('#voiceSave')
    page.wait_for_selector('#voiceChooser',state='hidden')
    assert not stored().get('voice')
    print('PASS voice design, streaming, stop, timing, errors, missing engine, greeting and opt-in.')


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
                       kitten_voices=['kt_jasper','kt_bella'], qwen_voices=[])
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
    def profile_loading(route):
        assert page.is_disabled('#voiceSetup')
        assert page.is_disabled('#studioCustomize')
        route.continue_()

    page.route('**/api/agents', profile_loading, times=1)
    page.goto(address+'#op='+key)
    page.wait_for_selector('#voiceSetup:enabled')
    page.click('#voiceSetup')
    page.wait_for_selector('#voiceChooser[open] #stage')
    assert page.input_value('#characterHello') == ''
    page.fill('#characterHello','Meow!')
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
        before_chat=len(speech)
        for question in ('Ready?','Still there?'):
            page.fill('#prompt',question)
            page.click('#send')
            page.wait_for_selector('#send:enabled')
        assert [part['text'] for part in speech[before_chat:]]==['Meow! I can help.', 'I can help.']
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
    if not live:
        check_design(page, address, auth, session, speech, prompts)
    assert not errors, errors
    context.close()
    print('PASS character preview, stop, persistence, cancel, responsive layout and reset.',
          'Packaged speech.' if live else 'Fixture speech and first-turn greeting.')


if __name__=='__main__':
    run(exercise)
