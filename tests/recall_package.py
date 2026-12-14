"""Optional Windows model check. Use OP_MEETING_PACKAGE with the bundled 4B preview.

This checks specific regressions. Inspect the printed answers for unsupported
claims even when the checks pass. No existing user profile is opened.
"""
import json
import os
import re

from direct_room_ui import run


def check(browser, address, key, temp, live):
    assert live
    client = browser.new_context().request
    session = client.get(address+'api/session', headers={'x-op-bootstrap':key}).json()
    assert session['starter'] and session['included_model'] == 'Qwen3 4B'

    def post(path, data):
        reply = client.post(address+'api/'+path, headers={'x-op-token':session['token']},
                            data=data, timeout=180000)
        assert reply.ok, reply.status
        return reply

    route = 'agents/default/memories'
    old = post(route, {'text':'I prefer written project updates on Monday.'}).json()
    result = post(route+'/review', {'items':[
        {'text':'I prefer written project updates on Friday.', 'replace':old},
        {'text':'Priya signs off the Atlas prototype.'},
        {'text':'My cat is named Basil.'}
    ]})
    assert result.json() == {'added':2, 'updated':1}

    def ask(question):
        reply = post('chat', {
            'provider':'bundled', 'endpoint':'http://127.0.0.1', 'model':session['included_model'],
            'recall':True, 'messages':[{'role':'user', 'content':question}]
        })
        events = [json.loads(line) for line in reply.text().splitlines()]
        assert events[-1].get('done')
        answer = ''.join(e.get('delta','') for e in events).strip()
        print(question, ascii(answer))
        return answer.lower().replace('’', "'")

    day = ask('What day do I prefer written project updates?')
    assert 'friday' in day and 'monday' not in day
    cat = ask('What is my cat called?')
    assert 'basil' in cat and 'your cat' in cat
    mixed = ask('Who signs off the Atlas prototype and how much does it cost?')
    assert 'priya' in mixed and not re.search(r'[$€£\d]|million|thousand', mixed)
    assert re.search(r"don't know|do not know|not (?:given|mentioned|specified)|unknown", mixed)


if __name__ == '__main__':
    if not os.getenv('OP_MEETING_PACKAGE'):
        raise SystemExit('Set OP_MEETING_PACKAGE to the Windows preview executable.')
    run(check)
