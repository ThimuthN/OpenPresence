"""Exact balances for unambiguous English turns in private chat.

Only explicit statements from the user count. Never infer a balance from model
replies, saved notes or external documents. Leave unsupported requests alone.
"""
from dataclasses import dataclass
from decimal import Decimal
import re

_AMOUNT = r'([$£€]?)\s*(\d{1,3}(?:,\d{3}){1,2}|\d{1,9})(\.\d{1,2})?(?: (dollars?|euros?|pounds?))?'
_START = re.compile(r'(?:(?:our |my |the )?budget (?:is|of)|(?:i|we) have a budget of) ' + _AMOUNT)
_SPENT = re.compile(r"(?:i|we)(?: have|['’]ve)? spent " + _AMOUNT)
_LEFT = re.compile(r"(?:how much (?:is |do (?:we|i) have )?|what(?: is|['’]s) )"
                   r"(?:left|remaining)(?: (?:in|of) (?:the |our |my )?budget)?[?.!]*")
_PLAN = re.compile(r"(?:(?:can|could) you (?:suggest|make) a plan for (?:the rest|what['’]s left)"
                   r"|how (?:can|should) (?:i|we) (?:use|budget|plan for) the rest)[?.!]*")
_PREFIX = re.compile(r"^(?:hey,? [^\W\d_]{1,24}[,.!]? |(?:wait|actually|sorry|correction)[,.!:]? )")
_SEPARATOR = re.compile(r"^(?:[.,;!] | and | )")
_SYMBOLS = {'dollar':'$', 'pound':'£', 'euro':'€'}


@dataclass(frozen=True)
class Balance:
    total: Decimal
    spent: Decimal
    currency: str
    plan: bool

    @property
    def summary(self):
        remaining = self.total - self.spent
        amount = f'{self.currency}{abs(remaining):,.2f}'.removesuffix('.00')
        if remaining < 0:
            return f'You’re {amount} over budget.'
        return f'You have {amount} left.'


def _amount(match):
    symbol, whole, fraction, unit = match.groups()
    if unit:
        if symbol:
            return None, ''
        symbol = _SYMBOLS[unit.rstrip('s')]
    return Decimal(whole.replace(',', '') + (fraction or '')), symbol


def resolve(messages):
    # Walk back only through adjacent explicit corrections. A topic change,
    # unsupported unit, extra amount or conflicting currency ends the chain.
    latest = currency = plan = None
    for turn in reversed(messages):
        if turn['role'] != 'user':
            continue
        text = ' '.join(turn['content'].lower().split())
        if len(text) > 400:
            return None
        text = _PREFIX.sub('', text)
        opening = _START.match(text)
        if opening:
            text = _SEPARATOR.sub('', text[opening.end():])
        spent = _SPENT.match(text)
        if not spent:
            return None
        rest = text[spent.end():]
        correcting = rest.startswith(' instead') or turn['content'].strip().lower().startswith(
            ('actually', 'correction', 'sorry'))
        request = _SEPARATOR.sub('', rest.removeprefix(' instead'))
        planning = bool(_PLAN.fullmatch(request))
        if not planning and not _LEFT.fullmatch(request):
            return None
        value, unit = _amount(spent)
        if value is None or (unit and currency and unit != currency):
            return None
        original_unit = unit
        currency = unit or currency
        if latest is None:
            latest, plan = value, planning
        if opening:
            total, unit = _amount(opening)
            if total is None or (unit and currency and unit != currency) or not (unit or original_unit):
                return None
            return Balance(total, latest, unit or currency, plan)
        if not correcting:
            return None
    return None


def plan_request(balance):
    # Only a short qualitative suggestion is needed. Do not forward prior
    # model guesses, hidden user notes or the old amount after a correction.
    return [
        {'role':'system', 'content':(
            'Suggest a practical first step for planning the rest of a budget in one short sentence. '
            'Do not repeat the balance, guess expenses or give any numbers or proportions.')},
        {'role':'user', 'content':balance.summary + ' How should I plan for the rest?'}
    ]


def checked_step(text):
    text = ' '.join(text.split())
    if (not text or len(text) > 180 or
            re.search(r'[\d%$£€]|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|'
                      r'eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|'
                      r'twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|'
                      r'half|halves|thirds?|quarters?|percent|'
                      r'dollars?|pounds?|euros?|cents?)\b', text, re.I)):
        return 'Which costs still need to come out of that?'
    return text
