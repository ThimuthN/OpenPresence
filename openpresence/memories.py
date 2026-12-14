"""User-authored facts for a single companion. Never ingest model output."""
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import library

router = APIRouter(prefix='/api/agents/{agent_id}/memories')
LIMIT = 200


class Fact(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    text: str = Field(min_length=1, max_length=500, pattern=r'^[^\x00-\x08\x0b-\x1f\x7f]+$')


def rows(conn, agent_id):
    return [dict(r) for r in conn.execute(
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
        key = uuid.uuid4().hex
        conn.execute('INSERT INTO memories(id,agent_id,text) VALUES(?,?,?)', (key,agent_id,fact.text))
        return {'id': key, 'text': fact.text}


@router.put('/{key}')
def edit(agent_id: str, key: str, fact: Fact):
    with library.db() as conn:
        if not conn.execute('UPDATE memories SET text=? WHERE id=? AND agent_id=?',
                            (fact.text,key,agent_id)).rowcount:
            raise HTTPException(404, 'Memory unavailable.')
    return {'id': key, 'text': fact.text}


@router.delete('/{key}')
def forget(agent_id: str, key: str):
    with library.db() as conn:
        if not conn.execute('DELETE FROM memories WHERE id=? AND agent_id=?', (key,agent_id)).rowcount:
            raise HTTPException(404, 'Memory unavailable.')
    return {'forgotten': True}


def recall(agent_id, question):
    # Prefer overlapping terms, preserving recency for ties. Bound prompt cost.
    terms = set(library.terms(question))
    facts = read(agent_id)
    facts.sort(key=lambda row: len(terms.intersection(library.terms(row['text']))), reverse=True)
    selected = []
    remaining = 1000
    for row in facts:
        size = len(row['text'].encode())
        if size <= remaining:
            selected.append(row['text'])
            remaining -= size
            if len(selected) == 5:
                break
    return selected
