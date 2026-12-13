"""Manual, synthetic conversation check against a running OpenPresence package.

Set OPENPRESENCE_BOOTSTRAP to the value used for launch and run
python tests/starter_quality.py --port 8765. No personal data or audio is used.
Read the replies to judge specificity, useful advice, context and format.
Timing measures HTTP text delivery, excluding speech synthesis.
"""
import argparse
import json
import os
from statistics import median
from time import perf_counter

import httpx


CASES = {
    'opening': [
        'I’m presenting to the library board tomorrow. Our pilot cut the wait for a library card '
        'from a week to ten minutes. What should my first line be?'],
    'nerves': [
        'I’m nervous about giving my first lightning talk. I always rush through the first minute.'],
    'followup': [
        "I'm talking to teachers about the time our app saves on marking. "
        'It gives teachers twenty minutes back each evening.',
        'Would you like help with an opening?',
        'Yes. Make it a question, just one line please.'],
    'choose': [
        "I'm opening a talk on accessible design. Should I start with a chart or with the story "
        "of a reader who couldn't use our form? Pick one and tell me why."],
    'format': [
        'Give me a numbered list of three tiny ways to prepare my desk for a video call.'],
}


def measure(client, session, turns):
    body = {
        'provider': 'bundled', 'endpoint': 'http://127.0.0.1', 'model': session['included_model'],
        'messages': [{'role': 'user' if i % 2 == 0 else 'assistant', 'content': text}
                     for i, text in enumerate(turns)],
    }
    first = None
    reply = ''
    start = perf_counter()
    with client.stream('POST', '/api/chat', headers={'x-op-token': session['token']}, json=body) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            event = json.loads(line)
            if 'error' in event:
                raise RuntimeError(event['error'])
            if event.get('done'):
                break
            if event.get('delta'):
                reply += event['delta']
                if first is None and reply.strip():
                    first = perf_counter() - start
        else:
            raise RuntimeError('Chat ended without a completion event.')
    if first is None or any(marker in reply for marker in ('<think>', '<|im_start|>', '[end of text]')):
        raise RuntimeError('Empty reply or leaked model framing.')
    return {'first_text_s': round(first, 3), 'complete_s': round(perf_counter() - start, 3), 'reply': reply}


def run(port):
    if not 1 <= port <= 65535:
        raise ValueError('Invalid port.')
    with httpx.Client(base_url=f'http://127.0.0.1:{port}', trust_env=False,
                      follow_redirects=False, timeout=125) as client:
        response = client.get('/api/session', headers={'x-op-bootstrap': os.environ['OPENPRESENCE_BOOTSTRAP']})
        response.raise_for_status()
        session = response.json()
        if not session['starter']:
            raise RuntimeError('Use a package containing the local model.')
        session.setdefault('included_model', 'Qwen3 0.6B')  # 0.26 baseline
        results = {name: measure(client, session, turns) for name, turns in CASES.items()}
        repeat = list(results.values())[1:]
        return {
            'version': session['version'], 'model': session['included_model'], 'cases': results,
            'after_first_median_s': {key: round(median(v[key] for v in repeat), 3)
                                     for key in ('first_text_s', 'complete_s')},
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, required=True)
    print(json.dumps(run(parser.parse_args().port), indent=2))
