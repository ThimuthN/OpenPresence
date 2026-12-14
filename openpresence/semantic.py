"""Local semantic retrieval with a bounded, revision-scoped SQLite vector cache.

Only document vectors persist; query vectors and provider credentials never do.
When the model digest is unavailable, use a transient search instead of guessing
whether cached embeddings are compatible with the running model.
"""
import asyncio
import hashlib
import json
import math
import re
import struct
from urllib.parse import urlsplit, urlunsplit
import httpx
from .model_admission import model_admission
from . import library, private_store

EMBED_URL = 'http://127.0.0.1:11434/api/embed'
MODEL = 'nomic-embed-text'
MAX_PASSAGES = 128
BATCH = 8
MAX_RESPONSE_BYTES = 2_000_000
MAX_DIMENSIONS = 4096
MIN_SIMILARITY = .35
INDEX_VERSION = 'v1:900:1100:search_document:'


def trusted_url():
    url = urlsplit(EMBED_URL)
    if (url.scheme != 'http' or url.hostname != '127.0.0.1' or url.username
            or url.password or url.query or url.fragment or url.path != '/api/embed'):
        raise RuntimeError('Semantic search requires the trusted local Ollama endpoint.')
    return url


def _snapshot(agent_id):
    with library.db() as conn:
        library.check_agent(conn, agent_id)
        generation = conn.execute('SELECT generation FROM semantic_state WHERE agent_id=?', (agent_id,)).fetchone()
        rows = conn.execute('SELECT id,title,body FROM documents WHERE agent_id=? ORDER BY id', (agent_id,))
        result = []
        ids = []
        for row in rows:
            row = library.read_document(row, agent_id)
            ids.append(row['id'])
            for offset in range(0, len(row['body']), 900):
                result.append({'id': row['id'], 'title': row['title'], 'offset': offset,
                               'excerpt': row['body'][offset:offset+1100]})
                if len(result) > MAX_PASSAGES:
                    raise ValueError(f'Library is too large for semantic search ({MAX_PASSAGES} passages). Switch to keyword search or split the library.')
        return result, tuple(ids), generation[0] if generation else 0


def passages(agent_id):
    return _snapshot(agent_id)[0]


def _document_text(row):
    return 'search_document: '+row['title']+'\n'+row['excerpt']


def _fingerprint(row):
    return hashlib.sha256((INDEX_VERSION+_document_text(row)).encode('utf-8')).hexdigest()


def index_status(agent_id):
    with library.db() as conn:
        library.check_agent(conn, agent_id)
        docs = conn.execute('SELECT id,body FROM documents WHERE agent_id=?', (agent_id,))
        total = sum((len(private_store.unseal(body, agent_id, 'body:'+key))+899)//900 for key, body in docs)
        cached = conn.execute('SELECT count(*) FROM semantic_vectors JOIN documents ON documents.id=semantic_vectors.doc_id WHERE documents.agent_id=?', (agent_id,)).fetchone()[0]
        return {'total_passages': total, 'cached_passages': cached, 'limit': MAX_PASSAGES, 'model': MODEL}


def clear_index(agent_id):
    with library.db() as conn:
        library.check_agent(conn, agent_id)
        conn.execute('INSERT INTO semantic_state(agent_id,generation) VALUES(?,1) ON CONFLICT(agent_id) DO UPDATE SET generation=generation+1', (agent_id,))
        conn.execute('DELETE FROM semantic_vectors WHERE doc_id IN (SELECT id FROM documents WHERE agent_id=?)', (agent_id,))
    return index_status(agent_id)


def normalize_vectors(rows, expected):
    if not isinstance(rows,list) or len(rows)!=expected or not rows:
        raise RuntimeError('Local embedding model returned an invalid vector count.')
    if not isinstance(rows[0],list) or not 1<=len(rows[0])<=MAX_DIMENSIONS:
        raise RuntimeError('Local embedding model returned an invalid vector size.')
    size=len(rows[0]); result=[]
    for row in rows:
        if not isinstance(row,list) or len(row)!=size or any(type(v) not in (float,int) or abs(v)>1e100 or not math.isfinite(v) for v in row):
            raise RuntimeError('Local embedding model returned invalid vector values.')
        norm=math.hypot(*row)
        if norm<=0: raise RuntimeError('Local embedding model returned a zero vector.')
        result.append(tuple(v/norm for v in row))
    return result


def _cached_vectors(agent_id, candidates, revision):
    if not revision:
        return {}
    with library.db() as conn:
        library.check_agent(conn, agent_id)
        rows = conn.execute('SELECT doc_id,offset,content_hash,vector FROM semantic_vectors JOIN documents ON documents.id=semantic_vectors.doc_id WHERE documents.agent_id=? AND revision=?', (agent_id, revision))
        cached = {(r['doc_id'],r['offset']): (r['content_hash'],r['vector']) for r in rows}
    result = {}
    for i, row in enumerate(candidates):
        saved = cached.get((row['id'],row['offset']))
        if not saved or saved[0] != _fingerprint(row):
            continue
        raw = private_store.unseal_bytes(saved[1], agent_id, _vector_key(row, revision))
        if not isinstance(raw, bytes) or not 4<=len(raw)<=4*MAX_DIMENSIONS or len(raw)%4:
            continue
        try:
            result[i] = normalize_vectors([list(struct.unpack(f'<{len(raw)//4}f',raw))],1)[0]
        except (RuntimeError,struct.error):
            continue
    return result


def _vector_key(row, revision):
    return f"vector:{row['id']}:{row['offset']}:{revision}:{_fingerprint(row)}"


def _finish_snapshot(agent_id, ids, generation, revision, candidates, updates):
    with library.db() as conn:
        library.check_agent(conn, agent_id)
        current_ids = tuple(r[0] for r in conn.execute('SELECT id FROM documents WHERE agent_id=? ORDER BY id',(agent_id,)))
        if current_ids != ids:
            raise RuntimeError('The library changed during retrieval. Retry the question.')
        if not revision:
            return
        current = conn.execute('SELECT generation FROM semantic_state WHERE agent_id=?',(agent_id,)).fetchone()
        if (current[0] if current else 0) != generation:
            return  # an explicit clear wins over an in-flight search
        for i, vec in updates.items():
            row = candidates[i]
            packed = struct.pack(f'<{len(vec)}f', *vec)
            protected = private_store.seal_bytes(packed, agent_id, _vector_key(row, revision))
            conn.execute('INSERT INTO semantic_vectors VALUES(?,?,?,?,?) ON CONFLICT(doc_id,offset) DO UPDATE SET revision=excluded.revision,content_hash=excluded.content_hash,vector=excluded.vector',
                         (row['id'],row['offset'],revision,_fingerprint(row),protected))


async def _bounded_json(response, limit):
    raw = bytearray()
    async for chunk in response.aiter_bytes():
        raw.extend(chunk)
        if len(raw)>limit:
            raise RuntimeError('Local embedding response exceeded its limit.')
    return json.loads(raw)


async def model_revision(client):
    url = trusted_url()
    tags = urlunsplit((url.scheme,url.netloc,'/api/tags','',''))
    try:
        async with client.stream('GET',tags) as response:
            if response.status_code!=200:
                return None
            models = (await _bounded_json(response,256_000)).get('models',[])
        for item in models:
            if not isinstance(item,dict) or (item.get('name') or item.get('model')) not in {MODEL,MODEL+':latest'}:
                continue
            digest = item.get('digest')
            if isinstance(digest,str) and re.fullmatch(r'(?:sha256:)?[0-9a-fA-F]{64}',digest):
                return digest.removeprefix('sha256:').lower()
    except (httpx.HTTPError,ValueError,RuntimeError,AttributeError,TypeError):
        pass
    return None


async def embed(client, texts, last=False):
    async with client.stream('POST',EMBED_URL,json={'model':MODEL,'input':texts,'truncate':False,'keep_alive':0 if last else '30s'}) as response:
        if response.status_code!=200:
            raise RuntimeError('Local embedding model unavailable. Run ollama pull nomic-embed-text or select keyword search.')
        try: rows=(await _bounded_json(response,MAX_RESPONSE_BYTES))['embeddings']
        except (ValueError,KeyError,TypeError): raise RuntimeError('Local embedding server returned invalid data.') from None
    return normalize_vectors(rows,len(texts))


async def retrieve_semantic(agent_id,question,limit=3):
    with model_admission.claim('semantic search'):
        return await _retrieve_semantic(agent_id,question,limit)


async def _retrieve_semantic(agent_id,question,limit=3):
    trusted_url()
    candidates, ids, generation = await asyncio.to_thread(_snapshot,agent_id)
    if not candidates or not question.strip(): return []
    if len(question)>4000: raise ValueError('Semantic search questions must be at most 4,000 characters.')
    try:
        async with asyncio.timeout(120), httpx.AsyncClient(timeout=httpx.Timeout(20,connect=3),trust_env=False,follow_redirects=False) as client:
            revision = await model_revision(client)
            cached = await asyncio.to_thread(_cached_vectors,agent_id,candidates,revision)
            missing = [i for i in range(len(candidates)) if i not in cached]
            inputs = ['search_query: '+question]+[_document_text(candidates[i]) for i in missing]
            vectors = []
            for i in range(0,len(inputs),BATCH):
                vectors.extend(await embed(client,inputs[i:i+BATCH],i+BATCH>=len(inputs)))
            if revision and await model_revision(client)!=revision:
                raise RuntimeError('The local embedding model changed during retrieval. Retry the question.')
    except (TimeoutError,httpx.HTTPError):
        raise RuntimeError('Local semantic search could not reach Ollama in time. Check the model or switch to keyword search.') from None
    updates = dict(zip(missing,vectors[1:]))
    all_vectors = {**cached,**updates}
    if any(len(v)!=len(vectors[0]) for v in all_vectors.values()):
        raise RuntimeError('Embedding dimensions changed. Clear the semantic index and retry.')
    await asyncio.to_thread(_finish_snapshot,agent_id,ids,generation,revision,candidates,updates)
    ranked=[]
    for i,row in enumerate(candidates):
        score=math.fsum(x*y for x,y in zip(vectors[0],all_vectors[i]))
        if score>=MIN_SIMILARITY: ranked.append((score,row))
    ranked.sort(key=lambda x:(-x[0],x[1]['id'],x[1]['offset']))
    return [row for _,row in ranked[:limit]]


async def retrieve(agent_id,question,mode='keyword'):
    if mode=='semantic': return await retrieve_semantic(agent_id,question)
    return await asyncio.to_thread(library.retrieve,agent_id,question)
