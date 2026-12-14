"""Local, agent-scoped knowledge. No embedding downloads or cloud dependencies."""
import os
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from collections import Counter
import math

from . import private_store

MAX_DOCUMENTS = 100
MAX_CHARS = 200_000
DEFAULT_AGENT = 'default'


def database_path():
    default = Path(os.environ.get('LOCALAPPDATA', Path.home() / '.local' / 'share')) / 'OpenPresence' / 'library.sqlite3'
    return Path(os.getenv('OPENPRESENCE_DB', str(default)))


@contextmanager
def db():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA secure_delete=ON')
        conn.executescript('''CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY,name TEXT NOT NULL,personality TEXT NOT NULL,avatar TEXT NOT NULL,accent TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY,agent_id TEXT NOT NULL REFERENCES agents(id) ON DELETE CASCADE,text TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS memories_owner ON memories(agent_id);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,agent_id TEXT NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            title TEXT NOT NULL,due INTEGER,done INTEGER NOT NULL,revision INTEGER NOT NULL DEFAULT 1);
        CREATE INDEX IF NOT EXISTS tasks_owner ON tasks(agent_id);
        CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,agent_id TEXT NOT NULL REFERENCES agents(id) ON DELETE CASCADE,title TEXT NOT NULL,body TEXT NOT NULL,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS documents_agent ON documents(agent_id);
        CREATE TABLE IF NOT EXISTS conversations(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, messages TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS agent_characters(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS agent_voice(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS agent_engine(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS privacy(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, chat_retention_days INTEGER NOT NULL CHECK(chat_retention_days IN (0,7,30,90)));
        CREATE TABLE IF NOT EXISTS semantic_state(agent_id TEXT PRIMARY KEY REFERENCES agents(id) ON DELETE CASCADE, generation INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS semantic_vectors(doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, offset INTEGER NOT NULL, revision TEXT NOT NULL, content_hash TEXT NOT NULL, vector BLOB NOT NULL, PRIMARY KEY(doc_id,offset));''')
        from . import starter
        avatar = 'ink' if starter.available() else 'nova'
        conn.execute('INSERT OR IGNORE INTO agents VALUES(?,?,?,?,?)',(DEFAULT_AGENT,'Nova','Warm, thoughtful and concise.',avatar,'#a9f5c2'))
        prune_expired_chats(conn)
        private_store.migrate(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def agent_record(row):
    data=dict(row)
    raw=data.pop('character_settings',None)
    if raw:
        data['character_settings']=json.loads(raw)
    raw=data.pop('voice_settings',None)
    data['voice_settings']=json.loads(raw) if raw else None
    raw=data.pop('engine_settings',None)
    data['engine_settings']=json.loads(raw) if raw else None
    return data


_AGENT_QUERY = '''SELECT agents.*, agent_voice.settings AS voice_settings,
    agent_engine.settings AS engine_settings, agent_characters.settings AS character_settings
    FROM agents LEFT JOIN agent_voice ON agent_voice.agent_id=agents.id
    LEFT JOIN agent_engine ON agent_engine.agent_id=agents.id
    LEFT JOIN agent_characters ON agent_characters.agent_id=agents.id'''


def agents():
    with db() as c: return [agent_record(r) for r in c.execute(_AGENT_QUERY+' ORDER BY agents.rowid')]


def write_characters(c, agent_id, settings):
    if settings:
        c.execute('INSERT INTO agent_characters VALUES(?,?) ON CONFLICT(agent_id) DO UPDATE SET settings=excluded.settings',
                  (agent_id, json.dumps(settings, separators=(',', ':'))))
    else:
        c.execute('DELETE FROM agent_characters WHERE agent_id=?', (agent_id,))


def set_character(agent_id, key, settings):
    with db() as c:
        check_agent(c, agent_id)
        row = c.execute('SELECT settings FROM agent_characters WHERE agent_id=?', (agent_id,)).fetchone()
        characters = json.loads(row[0]) if row else {}
        if settings is None:
            characters.pop(key, None)
        else:
            characters[key] = settings.model_dump(exclude_none=True)
        write_characters(c, agent_id, characters)
        return characters


def set_voice_preferences(agent_id,data):
    from .preferences import VoicePreferences
    settings=VoicePreferences.model_validate(data).model_dump()
    with db() as c:
        check_agent(c,agent_id)
        write_voice_preferences(c,agent_id,settings)
    return settings


def write_voice_preferences(c,agent_id,settings):
    c.execute('INSERT INTO agent_voice(agent_id,settings) VALUES(?,?) ON CONFLICT(agent_id) DO UPDATE SET settings=excluded.settings',(agent_id,json.dumps(settings,separators=(',',':'))))


def set_engine_preferences(agent_id,data):
    from .preferences import EnginePreferences
    from .providers import validate_endpoint
    settings=EnginePreferences.model_validate(data).model_dump()
    settings['endpoint']=validate_endpoint(settings['endpoint'])
    with db() as c:
        check_agent(c,agent_id)
        c.execute('INSERT INTO agent_engine(agent_id,settings) VALUES(?,?) ON CONFLICT(agent_id) DO UPDATE SET settings=excluded.settings',(agent_id,json.dumps(settings,separators=(',',':'))))
    return settings


def save_agent(agent_id, data):
    with db() as c:
        if agent_id is None:
            if c.execute('SELECT count(*) FROM agents').fetchone()[0]>=50: raise ValueError('Maximum 50 agents.')
            agent_id=uuid.uuid4().hex
            c.execute('INSERT INTO agents VALUES(?,?,?,?,?)',(agent_id,data['name'],data['personality'],data['avatar'],data['accent']))
        else:
            if not c.execute('UPDATE agents SET name=?,personality=?,avatar=?,accent=? WHERE id=?',(data['name'],data['personality'],data['avatar'],data['accent'],agent_id)).rowcount: raise KeyError(agent_id)
        return agent_record(c.execute(_AGENT_QUERY+' WHERE agents.id=?',(agent_id,)).fetchone())


def delete_agent(agent_id):
    if agent_id==DEFAULT_AGENT: raise ValueError('The default agent cannot be deleted.')
    with db() as c:
        if not c.execute('DELETE FROM agents WHERE id=?',(agent_id,)).rowcount: raise KeyError(agent_id)


def check_agent(c, agent_id):
    if not c.execute('SELECT 1 FROM agents WHERE id=?',(agent_id,)).fetchone(): raise KeyError(agent_id)


def insert_document(conn, agent_id, title, body, created=None):
    key = uuid.uuid4().hex
    conn.execute('INSERT INTO documents(id,agent_id,title,body,created) VALUES(?,?,?,?,coalesce(?,CURRENT_TIMESTAMP))',
                 (key, agent_id, private_store.seal(title, agent_id, 'title:'+key),
                  private_store.seal(body, agent_id, 'body:'+key), created))
    return key


def read_document(row, agent_id):
    key = row['id']
    return dict(row, title=private_store.unseal(row['title'], agent_id, 'title:'+key),
                body=private_store.unseal(row['body'], agent_id, 'body:'+key))


def documents(agent_id):
    with db() as c:
        check_agent(c,agent_id)
        rows = c.execute('SELECT id,title,body,created FROM documents WHERE agent_id=? ORDER BY created DESC,id', (agent_id,))
        result = []
        for row in rows:
            doc = read_document(row, agent_id)
            doc['characters'] = len(doc.pop('body'))
            result.append(doc)
        return result


def add_document(agent_id,title,body):
    body=body.strip()
    if not body or len(body)>MAX_CHARS: raise ValueError('Document must contain 1–200,000 characters.')
    with db() as c:
        check_agent(c,agent_id)
        if c.execute('SELECT count(*) FROM documents WHERE agent_id=?',(agent_id,)).fetchone()[0]>=MAX_DOCUMENTS: raise ValueError('Maximum 100 documents per agent.')
        did=insert_document(c,agent_id,title,body)
        return {'id':did,'title':title,'characters':len(body)}


def delete_document(agent_id,doc_id):
    with db() as c:
        if not c.execute('DELETE FROM documents WHERE id=? AND agent_id=?',(doc_id,agent_id)).rowcount: raise KeyError(doc_id)


STOP=set('the a an and or is are was were in of to for on with it this that what who when where how can could would should please tell me my you your i we our do does did about'.split())

def terms(text):
    return [t for t in re.findall(r'[^\W_]+',text.casefold()) if len(t)>1 and t not in STOP]


def retrieve(agent_id,question,limit=3):
    query=set(terms(question))
    with db() as c:
        check_agent(c,agent_id)
        rows=c.execute('SELECT id,title,body FROM documents WHERE agent_id=?',(agent_id,)).fetchall()
    if not query:return []
    ranked=[]
    for row in rows:
        row=read_document(row,agent_id)
        body=row['body']
        for start in range(0,len(body),900):
            excerpt=body[start:start+1100]
            counts=Counter(terms(excerpt));hits=query & counts.keys()
            if not hits:continue
            score=sum(1+math.log(counts[t]) for t in hits)/math.sqrt(max(1,len(counts)))
            ranked.append((score,len(hits),row['id'],start,row['title'],excerpt))
    ranked.sort(key=lambda x:(-x[0],-x[1],x[2],x[3]))
    return [{'id':r[2],'title':r[4],'excerpt':r[5],'offset':r[3]} for r in ranked[:limit]]


def conversation(agent_id):
    with db() as c:
        check_agent(c, agent_id)
        row = c.execute('SELECT messages,updated FROM conversations WHERE agent_id=?', (agent_id,)).fetchone()
        return {'messages': json.loads(private_store.unseal(row['messages'], agent_id)), 'updated': row['updated']} if row else {'messages': [], 'updated': None}


def save_conversation(agent_id, messages):
    if not messages or len(messages) % 2 or any(m['role'] != ('user' if i % 2 == 0 else 'assistant') for i, m in enumerate(messages)):
        raise ValueError('Save a complete conversation with alternating user and assistant messages.')
    if sum(len(m['content']) for m in messages) > 24000:
        raise ValueError('Saved conversation exceeds 24,000 characters. Clear or shorten it first.')
    with db() as c:
        check_agent(c, agent_id)
        c.execute('INSERT INTO conversations(agent_id,messages) VALUES(?,?) ON CONFLICT(agent_id) DO UPDATE SET messages=excluded.messages,updated=CURRENT_TIMESTAMP', (agent_id,private_store.seal(json.dumps(messages,ensure_ascii=False),agent_id)))
    return conversation(agent_id)


def delete_conversation(agent_id):
    with db() as c:
        check_agent(c, agent_id)
        c.execute('DELETE FROM conversations WHERE agent_id=?',(agent_id,))


def prune_expired_chats(conn):
    # UTC timestamps from SQLite; 0 means explicitly saved until deleted.
    conn.execute("""DELETE FROM conversations WHERE EXISTS (
        SELECT 1 FROM privacy WHERE privacy.agent_id=conversations.agent_id
        AND chat_retention_days>0
        AND conversations.updated <= datetime('now', '-' || chat_retention_days || ' days'))""")


def privacy_policy(agent_id):
    with db() as c:
        check_agent(c,agent_id)
        row=c.execute('SELECT chat_retention_days FROM privacy WHERE agent_id=?',(agent_id,)).fetchone()
        return {'chat_retention_days': row[0] if row else 0}


def set_privacy_policy(agent_id, days):
    if days not in (0,7,30,90): raise ValueError('Unsupported retention period.')
    with db() as c:
        check_agent(c,agent_id)
        c.execute('INSERT INTO privacy VALUES(?,?) ON CONFLICT(agent_id) DO UPDATE SET chat_retention_days=excluded.chat_retention_days',(agent_id,days))
        prune_expired_chats(c)
    return {'chat_retention_days':days}


def erase_agent_data(agent_id):
    with db() as c:
        check_agent(c,agent_id)
        c.execute('DELETE FROM memories WHERE agent_id=?',(agent_id,))
        c.execute('DELETE FROM tasks WHERE agent_id=?',(agent_id,))
        c.execute('DELETE FROM documents WHERE agent_id=?',(agent_id,))
        c.execute('DELETE FROM conversations WHERE agent_id=?',(agent_id,))
        c.execute('INSERT INTO semantic_state(agent_id,generation) VALUES(?,1) ON CONFLICT(agent_id) DO UPDATE SET generation=generation+1',(agent_id,))
    return {'erased':True}
