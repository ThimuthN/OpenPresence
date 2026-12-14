"""Authenticated, password-encrypted, portable per-agent backups.

Format v1: magic || random 16-byte salt || random 12-byte nonce || AES-256-GCM
ciphertext and tag. The header is authenticated. Fixed scrypt parameters prevent
untrusted files from choosing KDF cost. Backups exclude credentials, transient
meeting content, cached vectors and machine-local inference connection settings.
"""
import json
import os
import threading
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from . import private_store, library, daily, memories as personal_memory
from .preferences import Avatar, VoicePreferences
from .characters import Character, CharacterSettings

MAGIC = b'OPBACKUP\x01'
HEADER_BYTES = len(MAGIC) + 16 + 12
MAX_BYTES = 32 * 1024 * 1024
_lock = threading.Lock()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Profile(StrictModel):
    name: str = Field(min_length=1,max_length=60)
    personality: str = Field(max_length=2000)
    avatar: Avatar
    accent: str = Field(pattern=r'^#[0-9a-fA-F]{6}$')
    voice_settings: VoicePreferences | None = None
    character_settings: dict[Character, CharacterSettings] = Field(default_factory=dict)


class Document(StrictModel):
    title: str = Field(min_length=1,max_length=180)
    body: str = Field(min_length=1,max_length=library.MAX_CHARS)
    created: str = Field(max_length=19)


class Message(StrictModel):
    role: Literal['user','assistant']
    content: str = Field(min_length=1,max_length=12000)


class SavedChat(StrictModel):
    messages: list[Message] = Field(min_length=2,max_length=22)
    updated: str = Field(max_length=19)


class Backup(StrictModel):
    memories: list[personal_memory.Fact] = Field(default_factory=list, max_length=personal_memory.LIMIT)
    version: Literal[1]
    tasks: list[daily.Task] = Field(default_factory=list, max_length=daily.MAX_TASKS)
    profile: Profile
    documents: list[Document] = Field(max_length=library.MAX_DOCUMENTS)
    conversation: SavedChat | None
    chat_retention_days: Literal[0,7,30,90]


def _date(value):
    if datetime.strptime(value,'%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d %H:%M:%S') != value:
        raise ValueError('Invalid date in backup.')
    return value


def _validate(payload):
    try:
        data = Backup.model_validate(payload)
        for doc in data.documents:
            _date(doc.created)
            if not doc.body.strip(): raise ValueError('Empty document.')
        if data.conversation:
            _date(data.conversation.updated)
            messages=data.conversation.messages
            if len(messages)%2 or any(m.role!=('user' if i%2==0 else 'assistant') for i,m in enumerate(messages)) or sum(len(m.content) for m in messages)>24000:
                raise ValueError('Invalid conversation.')
        return data
    except (ValidationError,ValueError,TypeError):
        raise ValueError('Backup contents are invalid or unsupported.') from None


def _key(password, salt):
    if not isinstance(password,str) or not 12<=len(password)<=256:
        raise ValueError('Use a backup password of 12–256 characters.')
    return Scrypt(salt=salt,length=32,n=2**16,r=8,p=2).derive(password.encode('utf-8'))


def export_agent(agent_id,password):
    if not _lock.acquire(blocking=False):raise RuntimeError('Another backup operation is running.')
    try:
        with library.db() as c:
            library.check_agent(c,agent_id)
            size = 0
            p=library.agent_record(c.execute(library._AGENT_QUERY+' WHERE agents.id=?',(agent_id,)).fetchone());p.pop('id');p.pop('engine_settings',None)
            docs=[]
            for row in c.execute('SELECT id,title,body,created FROM documents WHERE agent_id=? ORDER BY created,id',(agent_id,)):
                doc = library.read_document(row, agent_id)
                size += len(doc['body'].encode())
                if size > MAX_BYTES:
                    raise ValueError('Agent library is too large for one backup.')
                doc.pop('id')
                docs.append(doc)
            row=c.execute('SELECT messages,updated FROM conversations WHERE agent_id=?',(agent_id,)).fetchone()
            chat={'messages':json.loads(private_store.unseal(row['messages'],agent_id)),'updated':row['updated']} if row else None
            policy=c.execute('SELECT chat_retention_days FROM privacy WHERE agent_id=?',(agent_id,)).fetchone()
            tasks=[{k:r[k] for k in ('title','due','done')} for r in daily.rows(c,agent_id)]
            facts = [{'text':r['text']} for r in reversed(personal_memory.rows(c,agent_id))]
            data={'version':1,'memories':facts,'tasks':tasks,'profile':p,'documents':docs,'conversation':chat,'chat_retention_days':policy[0] if policy else 0}
        raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        if len(raw)>MAX_BYTES-HEADER_BYTES-16:raise ValueError('Agent library is too large for one backup.')
        salt,nonce=os.urandom(16),os.urandom(12)
        header=MAGIC+salt+nonce
        return header+AESGCM(_key(password,salt)).encrypt(nonce,raw,header)
    finally:_lock.release()


def restore_agent(blob,password):
    if not HEADER_BYTES+16<=len(blob)<=MAX_BYTES or not blob.startswith(MAGIC):
        raise ValueError('Invalid or unsupported OpenPresence backup.')
    if not _lock.acquire(blocking=False):raise RuntimeError('Another backup operation is running.')
    try:
        header=blob[:HEADER_BYTES]
        salt,nonce=header[len(MAGIC):len(MAGIC)+16],header[-12:]
        try:
            raw=AESGCM(_key(password,salt)).decrypt(nonce,blob[HEADER_BYTES:],header)
            data=_validate(json.loads(raw))
        except (InvalidTag,UnicodeError,ValueError,RecursionError):
            raise ValueError('Could not open backup. Check the password and file integrity.') from None
        # Always import as a new agent; no overwrite and no partial writes.
        with library.db() as c:
            if c.execute('SELECT count(*) FROM agents').fetchone()[0]>=50:raise ValueError('Maximum 50 agents. Remove an unused agent before restoring.')
            aid=uuid.uuid4().hex
            p=data.profile
            c.execute('INSERT INTO agents VALUES(?,?,?,?,?)',(aid,p.name,p.personality,p.avatar,p.accent))
            if p.character_settings:
                library.write_characters(c, aid, {k: v.model_dump(exclude_none=True) for k, v in p.character_settings.items()})
            if p.voice_settings is not None:library.write_voice_preferences(c,aid,p.voice_settings.model_dump())
            c.execute('INSERT INTO privacy VALUES(?,?)',(aid,data.chat_retention_days))
            for doc in data.documents:
                library.insert_document(c, aid, doc.title, doc.body, doc.created)
            for fact in data.memories:
                personal_memory.insert(c, aid, fact.text)
            for task in data.tasks:
                daily.insert_task(c,aid,task)
            if data.conversation:
                c.execute('INSERT INTO conversations(agent_id,messages,updated) VALUES(?,?,?)',(aid,private_store.seal(json.dumps([m.model_dump() for m in data.conversation.messages],ensure_ascii=False),aid),data.conversation.updated))
            library.prune_expired_chats(c)
        return {'id':aid,**p.model_dump()}
    finally:_lock.release()
