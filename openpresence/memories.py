"""User-authored facts for a single companion. Never ingest model output."""
import re
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import library, private_store

router = APIRouter(prefix='/api/agents/{agent_id}/memories')
LIMIT = 200


class Fact(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    text: str = Field(min_length=1, max_length=500, pattern=r'^[^\x00-\x08\x0b-\x1f\x7f]+$')


def insert(conn, agent_id, text):
    key = uuid.uuid4().hex
    conn.execute('INSERT INTO memories(id,agent_id,text) VALUES(?,?,?)',
                 (key, agent_id, private_store.seal(text, agent_id, key)))
    return key


def rows(conn, agent_id):
    return [{'id':r['id'], 'text':private_store.unseal(r['text'], agent_id, r['id'])}
            for r in conn.execute(
        'SELECT id, text FROM memories WHERE agent_id=? ORDER BY rowid DESC', (agent_id,))]


@router.get('')
def read(agent_id: str):
    with library.db() as conn:
        return rows(conn, agent_id)


@router.post('', status_code=201)
def save(agent_id: str, fact: Fact):
    with library.db() as conn:
        try:
            library.check_agent(conn, agent_id)
        except KeyError:
            raise HTTPException(404, 'Companion unavailable.') from None
        items = rows(conn, agent_id)
        for item in items:
            if item['text'] == fact.text:
                return item
        if len(items) >= LIMIT:
            raise HTTPException(409, 'Forget a memory before saving another.')
        key = insert(conn, agent_id, fact.text)
        return {'id': key, 'text': fact.text}


class PreviousFact(Fact):
    id: str = Field(pattern=r'^[0-9a-f]{32}$')


class Selection(Fact):
    replace: PreviousFact | None = None


class Review(BaseModel):
    model_config = ConfigDict(extra='forbid')
    items: list[Selection] = Field(min_length=1, max_length=24)


def _identity(text):
    return ' '.join(text.casefold().split())


@router.post('/review')
def remember_selected(agent_id: str, review: Review):
    """Only receive reviewed facts. Compare revisions and apply the entire batch together."""
    with library.db() as conn:
        try:
            library.check_agent(conn, agent_id)
        except KeyError:
            raise HTTPException(404, 'Companion unavailable.') from None
        # library.db already holds a SQLite write transaction.
        current = {row['id']:row['text'] for row in rows(conn, agent_id)}
        updated = 0
        for item in review.items:
            if item.replace:
                if current.pop(item.replace.id, None) != item.replace.text:
                    raise HTTPException(409, 'A memory changed. Review the latest version and try again.')
                updated += 1
        if len(current) + len(review.items) > LIMIT:
            raise HTTPException(409, 'Not enough space. Choose fewer memories or forget an old one.')
        seen = {_identity(text) for text in current.values()}
        for item in review.items:
            key = _identity(item.text)
            if key in seen:
                raise HTTPException(409, 'This selection repeats a memory. Review your choices.')
            seen.add(key)
            if item.replace:
                uid = item.replace.id
                conn.execute('UPDATE memories SET text=? WHERE id=? AND agent_id=?',
                             (private_store.seal(item.text, agent_id, uid), uid, agent_id))
            else:
                insert(conn, agent_id, item.text)
        return {'added':len(review.items)-updated, 'updated':updated}


@router.put('/{key}')
def edit(agent_id: str, key: str, fact: Fact):
    with library.db() as conn:
        if not conn.execute('UPDATE memories SET text=? WHERE id=? AND agent_id=?',
                            (private_store.seal(fact.text, agent_id, key),key,agent_id)).rowcount:
            raise HTTPException(404, 'Memory unavailable.')
    return {'id': key, 'text': fact.text}


@router.delete('/{key}')
def forget(agent_id: str, key: str):
    with library.db() as conn:
        if not conn.execute('DELETE FROM memories WHERE id=? AND agent_id=?', (key,agent_id)).rowcount:
            raise HTTPException(404, 'Memory unavailable.')
    return {'forgotten': True}


_WEEKDAYS = {day+'s': day for day in
             ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')}
_RECALL_WORDS = {'remember', 'recall', 'know', 'saved', 'memory', 'memories', 'have', 'any'}


def _topics(text):
    return {_WEEKDAYS.get(term, term) for term in library.terms(text) if term not in _RECALL_WORDS}


def recall(agent_id, question):
    # Only explicit summary requests may fall back to unrelated recent notes.
    summary = re.fullmatch(
        r'what do you (?:remember|know) about me|(?:list|show) my (?:saved )?memories',
        question.casefold().strip(' .?!'))
    topics = _topics(question)
    ranked = []
    for row in read(agent_id):
        score = len(topics & _topics(row['text']))
        if score or summary:
            ranked.append((score, row))
    ranked.sort(key=lambda item: item[0], reverse=True)
    selected = []
    remaining = 1000
    for _, row in ranked:
        size = len(row['text'].encode())
        if size <= remaining:
            selected.append(row['text'])
            remaining -= size
            if len(selected) == 5:
                break
    return selected
