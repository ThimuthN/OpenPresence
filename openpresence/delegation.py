"""Meeting-bound, short-lived capabilities for up to four trusted local agents.

No external client can speak, execute tools, read the library or see other drafts.
The owner receives a bounded FIFO review queue. This is not an OS sandbox.
"""
import hashlib
import secrets
import time
from dataclasses import dataclass

MAX_AGENTS = 4

@dataclass
class Pairing:
    id: str
    name: str
    task: object
    digest: bytes
    expires: float
    share_transcript: bool
    allow_local_worker: bool = False
    running_assignment: str | None = None
    proposal: dict | None = None
    sequence: int = 0
    assignment: dict | None = None


class Delegation:
    def __init__(self, ttl=1800, clock=time.monotonic):
        self.ttl=ttl
        self.clock=clock
        self.pairings: dict[str,Pairing]={}
        self.sequence=0

    def active(self, meeting):
        for pid,p in list(self.pairings.items()):
            if p.task is not meeting.task or meeting.task is None or meeting.task.done() or meeting.state not in {'connected','speaking'} or self.clock()>=p.expires:
                del self.pairings[pid]
        return self.pairings

    def pair(self, meeting, share_transcript, name='External agent', add=False, allow_local_worker=False):
        if meeting.state!='connected' or meeting.task is None or meeting.task.done():
            raise ValueError('Join a meeting before pairing an external agent.')
        name=name.strip()
        if not name or len(name)>60: raise ValueError('Enter an agent name of 1–60 characters.')
        active=self.active(meeting)
        if add:
            if any(p.name.casefold()==name.casefold() for p in active.values()): raise ValueError('Choose a different agent name.')
            if len(active)>=MAX_AGENTS: raise ValueError('Up to 4 agents can be paired. Revoke one before adding another.')
        else:self.revoke()
        token=secrets.token_urlsafe(32)
        pid=secrets.token_hex(12)
        self.pairings[pid]=Pairing(pid,name,meeting.task,hashlib.sha256(token.encode()).digest(),self.clock()+self.ttl,share_transcript,allow_local_worker=allow_local_worker)
        return {'id':pid,'name':name,'token':token,'expires_in':self.ttl,'share_transcript':share_transcript,'allow_local_worker':allow_local_worker}

    def authorize(self,meeting,token):
        if not token or len(token)>128: raise PermissionError('Pairing missing, expired or revoked.')
        digest=hashlib.sha256(token.encode()).digest()
        for p in self.active(meeting).values():
            if secrets.compare_digest(p.digest,digest): return p
        raise PermissionError('Pairing missing, expired or revoked.')

    def assign(self, meeting, pid, text, expected_id=None):
        """One owner-authored task per client; never silently discard a pending reply."""
        p=self.active(meeting).get(pid)
        if p is None:raise ValueError('This pairing is no longer available.')
        if p.proposal:raise ValueError('Review the pending proposal before changing its task.')
        if expected_id!=(p.assignment['id'] if p.assignment else None):
            raise ValueError('The task changed. Refresh before assigning again.')
        if not text.strip() or len(text)>2000:
            raise ValueError('Enter a non-empty task of up to 2,000 characters.')
        p.assignment={'id':secrets.token_hex(12),'text':text.strip(),'completed':False}
        return dict(p.assignment)

    def worker_assignment(self, meeting, token, assignment_id, include_transcript):
        p=self.authorize(meeting,token)
        if not p.allow_local_worker:
            raise PermissionError('The owner has not enabled the local task worker.')
        if include_transcript and not p.share_transcript:
            raise PermissionError('The owner has not shared the transcript.')
        if not p.assignment or p.assignment['id']!=assignment_id:
            raise ValueError('Task changed or is not assigned. Read meeting_status first.')
        if p.assignment['completed'] or p.proposal:
            raise ValueError('This task already has a reply or has been reviewed.')
        return p

    def propose(self, meeting, token, text, assignment_id=None):
        p=self.authorize(meeting,token)
        if p.proposal:raise ValueError('The owner has a pending proposal to review.')
        if assignment_id!=(p.assignment['id'] if p.assignment else None):
            raise ValueError('Task changed. Read meeting_status before submitting a proposal.')
        if p.assignment and p.assignment['completed']:
            raise ValueError('This task has been reviewed. Wait for a new assignment.')
        if not text.strip() or len(text)>3000:raise ValueError('Enter a non-empty proposal of up to 3,000 characters.')
        self.sequence+=1
        p.sequence=self.sequence
        p.proposal={'id':secrets.token_hex(12),'text':text.strip(),'agent_id':p.id,'agent_name':p.name}
        if p.assignment:p.proposal['assignment']=dict(p.assignment)
        return {'accepted_for_review':True,'id':p.proposal['id']}

    def inbox(self,meeting):
        active=list(self.active(meeting).values())
        pending=sorted((p for p in active if p.proposal),key=lambda p:p.sequence)
        return {'paired':bool(active),'share_transcript':any(p.share_transcript for p in active),
                'expires_in':max((max(0,int(p.expires-self.clock())) for p in active),default=0),
                'proposal':pending[0].proposal if pending else None,'pending_count':len(pending),
                'agents':[{'id':p.id,'name':p.name,'share_transcript':p.share_transcript,'expires_in':max(0,int(p.expires-self.clock())),'pending':p.proposal is not None,'allow_local_worker':p.allow_local_worker,'worker_busy':p.running_assignment is not None,'assignment':dict(p.assignment) if p.assignment else None} for p in active]}

    def resolve(self,meeting,proposal_id):
        for p in self.active(meeting).values():
            if p.proposal and p.proposal['id']==proposal_id:
                p.proposal=None
                if p.assignment:p.assignment['completed']=True
                return
        raise ValueError('This proposal is no longer available.')

    def revoke(self,pid=None):
        if pid is None:self.pairings.clear()
        else:self.pairings.pop(pid,None)
