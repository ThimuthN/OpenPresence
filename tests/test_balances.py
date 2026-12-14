import pytest

from openpresence import balances, local_voice


def turns(*questions):
    messages = []
    for question in questions:
        if messages:
            messages.append({'role':'assistant','content':'The budget is $123. We spent $111.'})
        messages.append({'role':'user','content':question})
    return messages


@pytest.mark.parametrize('text,expected', [
    ('The budget is $1,000. We spent $315.55. How much is left?', '$684.45'),
    ('My budget is 50 euros, I spent 48.99. How much do I have left?', '€1.01'),
    ('Our budget is £400. We spent 400. What’s left?', '£0'),
    ('We have a budget of 720 dollars. We spent 721.20. How much is left?', '$1.20 over'),
])
def test_calculates_money_exactly(text, expected):
    result = balances.resolve(turns(text))
    assert expected in result.summary and not result.plan


def test_correction_uses_only_the_users_last_budget():
    query = 'Hey, Nova, our budget is $900. We spent 300. Can you suggest a plan for the rest?'
    assert balances.resolve(turns(query)).plan
    correction = 'Wait, we spent 400 instead. How much is left?'
    result = balances.resolve(turns(query, correction))
    assert '$500' in result.summary and not result.plan
    assert '$650' in balances.resolve(turns(query,correction,'Actually, we spent $250. What is left?')).summary
    assert balances.resolve(turns(query,'We changed projects.',correction)) is None


@pytest.mark.parametrize('text', [
    'The budget is $100 and I spent €20. How much is left?',
    'My budget is 930. I spent 25. What is left?',
    'My budget is $1,50. I spent 10. What is left?',
    'Our budget is $800. We spent 200 and 300. What is left?',
    'Our budget is $800. We spent 20%. What is left?',
    'Our budget is $800. We spent 20. Translate this to Swedish.',
    'Our budget is $800. We spent 20. How much is left after the rent?',
    'My budget is $900k. I spent 30. How much is left?',
    'My budget is $700. We spent -4. What is left?',
])
def test_ambiguous_numbers_and_other_requests_stay_with_normal_chat(text):
    assert balances.resolve(turns(text)) is None


def test_money_pronunciation():
    assert local_voice._words('$1,500.05 and £1.') == [
        'one','thousand','five','hundred','dollars','and','five','cents','and','one','pound','.']
    assert local_voice._words('€0.01.') == ['one','cent','.']
    assert local_voice._words('$0.00.') == ['zero','dollars','.']


def test_calculation_precedes_plan_and_unchecked_prices_do_not_stream(monkeypatch):
    import asyncio
    from openpresence import providers, starter
    generated = []

    async def propose(messages):
        generated.append(messages)
        yield 'Allocate $80 to groceries '
        yield 'and $80 to transport.'

    monkeypatch.setattr(starter, 'stream', propose)
    monkeypatch.setattr(starter, 'model_name', lambda: 'fixture')

    async def run():
        query = 'My budget is $180. I spent 80. How should I use the rest?'
        system = {'role':'system','content':'You are Nova, a clearly identified AI companion.'}
        async def answer(*questions):
            data = [system] + turns(*questions)
            return ''.join([t async for t in providers.stream_answer(
                'bundled','http://127.0.0.1','fixture',data,balance=balances.resolve(data))])
        plan = await answer(query)
        assert '$100 left' in plan and '$80' not in plan and 'transport' not in plan
        updated = await answer(query,'I spent $130 instead. How much is left?')
        assert '$50 left' in updated
        assert len(generated) == 1
    asyncio.run(run())


def test_correction_cannot_assign_currency_to_an_unknown_unit():
    query = 'Our budget is 800. We spent 200. What is left?'
    assert balances.resolve(turns(query,'We spent $220 instead. What is left?')) is None


def test_keep_qualitative_advice():
    text = 'Make safety your priority.'
    assert balances.checked_step(text) == text
    assert balances.checked_step('Use two thirds for travel.') != 'Use two thirds for travel.'
