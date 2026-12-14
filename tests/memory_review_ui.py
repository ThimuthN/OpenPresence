"""Run against the real local server with an isolated profile and synthetic notes."""
import os
from pathlib import Path

from direct_room_ui import run


def layout(page, state):
    for width, height in [(360, 690), (1280, 800)]:
        page.set_viewport_size(dict(width=width, height=height))
        assert page.locator('#learn').evaluate("""el => {
          const r = el.getBoundingClientRect();
          return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight &&
            [el, el.querySelector('#learnEntry'), el.querySelector('#learnReview')]
              .every(node=>node.scrollWidth <= node.clientWidth+1);
        }""")
        if output := os.getenv('OP_REVIEW_SHOTS'):
            page.screenshot(path=Path(output) / f'{state}-{width}.png')


def exercise(browser, address, key, temp, live):
    page = browser.new_page()
    page.set_default_timeout(12000)
    errors, sent = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: sent.append(r.url + (r.post_data or '')))
    if not live:
        def starting(route):
            response = route.fetch()
            route.fulfill(response=response, json={**response.json(), 'resident_model': True})
        page.route('**/api/session', starting)
        page.route('**/api/model-status', lambda r: r.fulfill(json={'state':'loading','verification':42}))
    page.goto(address+'#op='+key)
    page.wait_for_selector('#voiceSetup:enabled')
    if not live:
        progress = page.locator('#stage .stage-top span:first-child')
        progress.filter(has_text='42%').wait_for(state='visible')
        if output := os.getenv('OP_REVIEW_SHOTS'):
            page.screenshot(path=Path(output) / 'startup46.png')
    page.click('#introduce')
    page.click('#learnStarts button:first-child')
    page.keyboard.type('Kian.')
    page.click('#learnStarts button:nth-child(3)')
    page.keyboard.type('short answers.')
    assert page.input_value('#learnText') == 'My name is Kian.\nI prefer short answers.'
    layout(page,'intro')
    page.click('#learnRun')
    page.wait_for_selector('#learnItems li:nth-child(2)')
    page.click('#learnClose')
    page.wait_for_selector('#learnText:placeholder-shown',state='attached')
    draft = 'Unfinished question'
    page.fill('#prompt', draft)
    old = 'I prefer written project updates on Monday.'
    new = old.replace('Monday', 'Friday')
    other = 'Priya signs off the Atlas prototype.'
    marker = 'NEVER_SEND_RAW_TEXT'
    notes = ('Is this '+marker+'?\n')*26000 + old+'\n'+other
    page.locator('#prompt').evaluate("""(field,text)=>{
      const data=new DataTransfer();
      data.setData('text/plain',text);
      const event=new ClipboardEvent('paste',{clipboardData:data,bubbles:true,cancelable:true});
      field.dispatchEvent(event);
      if(!event.defaultPrevented)throw Error('paste truncated');
    }""", notes)
    page.wait_for_selector('#learn[open]')
    assert page.input_value('#learnText') == notes
    page.click('#learnRun')
    page.wait_for_selector('#learnItems input')
    assert page.is_disabled('#learnSave')
    assert page.locator('#learnItems li').count() == 2
    page.check('#learnItems input:first-of-type >> nth=0')
    page.click('#learnSave')
    page.wait_for_selector('#factList li')
    assert page.locator('#factList li span').all_text_contents() == [old]
    assert page.input_value('#learnText') == ''
    assert not any(marker in req or other in req for req in sent)
    page.click('#memoryDone')
    page.click('.memory-menu summary')
    page.click('#learnNotes')
    page.wait_for_selector('#learn[open]')
    assert page.input_value('#learnText') == draft
    assert page.is_hidden('#learnChat')
    page.fill('#learnText',new+'\n'+other+'\nMy team leads the design studio.')
    layout(page,'entry')
    page.click('#learnRun')
    page.wait_for_selector('#learnItems select')
    assert page.inner_text('.learn-prior p') == old
    assert page.input_value('#learnItems select') == 'keep'
    page.select_option('#learnItems select','replace')
    page.check('#learnItems li:has(select) input')
    page.check('#learnItems li:nth-child(2) input')
    layout(page,'review')
    page.click('#learnSave')
    page.wait_for_selector('#factList li:nth-child(2)')
    assert old not in page.inner_text('#factList') and new in page.inner_text('#factList')
    page.click('#memoryDone')
    assert page.input_value('#prompt') == draft
    page.click('.memory-menu summary')
    page.click('#learnNotes')
    page.wait_for_selector('#learn[open]')
    page.keyboard.press('Escape')
    page.wait_for_selector('#learnText:placeholder-shown',state='attached')
    assert not errors, errors
    page.close()
    print('PASS local paste, selection, replacement, layout, cancel and draft retention.')


if __name__ == '__main__':
    run(exercise)
