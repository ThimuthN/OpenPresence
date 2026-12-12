"""Bounded opt-in semantic search using a trusted local Ollama runtime.

No model downloads, remote fallback, persistent vectors or extra dependencies.
The small-library limit keeps a first query predictable on consumer hardware.
"""
import asyncio
import json
import math
from urllib.parse import urlsplit
import httpx
from . import library

EMBED_URL = 'http://127.0.0.1:11434/api/embed'
MODEL = 'nomic-embed-text'
MAX_PASSAGES = 64
BATCH = 8
MAX_RESPONSE_BYTES = 2_000_000
MAX_DIMENSIONS = 4096
MIN_SIMILARITY = .35


def passages(agent_id):
    with library.db() as conn:
        library.check_agent(conn,agent_id)
        rows=conn.execute('SELECT id,title,body FROM documents WHERE agent_id=? ORDER BY id',(agent_id,))
        result=[]
        for row in rows:
            body=row['body']
            for offset in range(0,len(body),900):
                result.append({'id':row['id'],'title':row['title'],'offset':offset,'excerpt':body[offset:offset+1100]})
                if len(result)>MAX_PASSAGES:
                    raise ValueError('Library is too large for preview semantic search (64 passages). Switch to keyword search or split the library.')
        return result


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


async def embed(client, texts, last=False):
    async with client.stream('POST',EMBED_URL,json={'model':MODEL,'input':texts,'truncate':False,'keep_alive':0 if last else '30s'}) as response:
        if response.status_code!=200:
            raise RuntimeError('Local embedding model unavailable. Run ollama pull nomic-embed-text or select keyword search.')
        raw=bytearray()
        async for chunk in response.aiter_bytes():
            raw.extend(chunk)
            if len(raw)>MAX_RESPONSE_BYTES:
                raise RuntimeError('Local embedding response exceeded its limit.')
    try: rows=json.loads(raw)['embeddings']
    except (ValueError,KeyError,TypeError): raise RuntimeError('Local embedding server returned invalid data.') from None
    return normalize_vectors(rows,len(texts))


async def retrieve_semantic(agent_id,question,limit=3):
    url=urlsplit(EMBED_URL)
    if url.scheme!='http' or url.hostname!='127.0.0.1' or url.username or url.password or url.query or url.fragment or url.path!='/api/embed':
        raise RuntimeError('Semantic search requires the trusted local Ollama endpoint.')
    candidates=await asyncio.to_thread(passages,agent_id)
    if not candidates or not question.strip(): return []
    if len(question)>4000: raise ValueError('Semantic search questions must be at most 4,000 characters.')
    inputs=['search_query: '+question]+['search_document: '+r['title']+'\n'+r['excerpt'] for r in candidates]
    vectors=[]
    try:
        async with asyncio.timeout(60), httpx.AsyncClient(timeout=httpx.Timeout(20,connect=3),trust_env=False,follow_redirects=False) as client:
            for i in range(0,len(inputs),BATCH): vectors.extend(await embed(client,inputs[i:i+BATCH],i+BATCH>=len(inputs)))
    except (TimeoutError,httpx.HTTPError):
        raise RuntimeError('Local semantic search could not reach Ollama in time. Check the model or switch to keyword search.') from None
    if any(len(v)!=len(vectors[0]) for v in vectors): raise RuntimeError('Embedding dimensions changed during search.')
    ranked=[]
    for row,vec in zip(candidates,vectors[1:]):
        score=math.fsum(x*y for x,y in zip(vectors[0],vec))
        if score>=MIN_SIMILARITY: ranked.append((score,row))
    ranked.sort(key=lambda x:(-x[0],x[1]['id'],x[1]['offset']))
    return [row for _,row in ranked[:limit]]


async def retrieve(agent_id,question,mode='keyword'):
    if mode=='semantic': return await retrieve_semantic(agent_id,question)
    return await asyncio.to_thread(library.retrieve,agent_id,question)
