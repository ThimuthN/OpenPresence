"""Private checklists. Only a reviewed draft can add tasks to the conversation."""
import uuid

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import library, private_store

router = APIRouter(prefix='/api/agents/{agent_id}/tasks')
MAX_TASKS = 200


class Task(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    title: str = Field(min_length=1, max_length=200)
    due: int | None = Field(default=None, ge=0, le=253402300799999)
    done: bool = False

    @field_validator('title')
    @classmethod
    def clean_title(cls, title):
        if not title.strip() or any(ord(c) < 32 for c in title):
            raise ValueError('Enter a single line of text.')
        return title.strip()


def check_owner(conn, agent_id):
    try:
        library.check_agent(conn, agent_id)
    except KeyError:
        raise HTTPException(404, 'Agent not found.') from None


def insert_task(conn, agent_id, task):
    key = uuid.uuid4().hex
    conn.execute('INSERT INTO tasks (id,agent_id,title,due,done) VALUES (?,?,?,?,?)',
                 (key, agent_id, private_store.seal(task.title, agent_id, 'task:'+key), task.due, task.done))


def rows(conn, agent_id):
    result = conn.execute('''SELECT id,title,due,done,revision FROM tasks
        WHERE agent_id=? ORDER BY done,due IS NULL,due,rowid''', (agent_id,))
    return [dict(row, done=bool(row['done']),
                 title=private_store.unseal(row['title'], agent_id, 'task:'+row['id']))
            for row in result]


@router.get('')
def list_tasks(agent_id: str):
    with library.db() as conn:
        check_owner(conn, agent_id)
        return rows(conn, agent_id)


@router.post('', status_code=201)
def create_task(agent_id: str, data: Task):
    with library.db() as conn:
        check_owner(conn, agent_id)
        if conn.execute('SELECT count(*) FROM tasks WHERE agent_id=?', (agent_id,)).fetchone()[0] >= MAX_TASKS:
            raise HTTPException(409, 'Remove a task before adding another. Limit of 200 per companion.')
        insert_task(conn, agent_id, data)
        return rows(conn, agent_id)


def require_current(cursor):
    if cursor.rowcount != 1:
        raise HTTPException(409, 'List changed in another window. Review the refreshed list.')


@router.put('/{task_id}')
def update_task(agent_id: str, task_id: str, data: Task, revision: int = Query(ge=1, le=2147483647)):
    with library.db() as conn:
        check_owner(conn, agent_id)
        require_current(conn.execute('''UPDATE tasks SET title=?,due=?,done=?,revision=revision+1
            WHERE id=? AND agent_id=? AND revision=?''',
            (private_store.seal(data.title, agent_id, 'task:'+task_id), data.due, data.done, task_id, agent_id, revision)))
        return rows(conn, agent_id)


@router.delete('/{task_id}')
def delete_task(agent_id: str, task_id: str, revision: int = Query(ge=1, le=2147483647)):
    with library.db() as conn:
        check_owner(conn, agent_id)
        require_current(conn.execute('DELETE FROM tasks WHERE id=? AND agent_id=? AND revision=?',
                                    (task_id, agent_id, revision)))
        return rows(conn, agent_id)
