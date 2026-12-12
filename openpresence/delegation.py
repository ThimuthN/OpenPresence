"""A single short-lived, meeting-bound pairing for a cooperating local external agent.

The bearer grants only status, optional transcript and a review-only proposal inbox.
It does not grant the owner API. This is not an OS sandbox against hostile local code.
"""
import hashlib
import secrets
import time
from dataclasses import dataclass

@dataclass
class Pairing:
    task: object
    digest: bytes
    expires: float
    share_transcript: bool
    proposal: dict | None = None


class Delegation:
    def __init__(self, ttl=1800, clock=time.monotonic):
        self.ttl=ttl; self.clock=clock; self.pairing=None

    def active(self, meeting):
        p=self.pairing
        if p and (p.task is not meeting.task or meeting.task is None or meeting.task.done() or meeting.state not in {'connected','speaking'} or self.clock()>=p.expires):
            self.pairing=None
        return self.pairing

    def pair(self, meeting, share_transcript):
        if meeting.state!='connected' or meeting.task is None or meeting.task.done():
            raise ValueError('Join a meeting before pairing an external agent.')
        token=secrets.token_urlsafe(32)
        self.pairing=Pairing(meeting.task,hashlib.sha256(token.encode()).digest(),self.clock()+self.ttl,share_transcript)
        return {'token':token,'expires_in':self.ttl,'share_transcript':share_transcript}

    def authorize(self,meeting,token):
        p=self.active(meeting)
        if not p or not token or len(token)>128 or not secrets.compare_digest(p.digest,hashlib.sha256(token.encode()).digest()):
            raise PermissionError('Pairing missing, expired or revoked.')
        return p

    def propose(self, meeting, token, text):
        p=self.authorize(meeting,token)
        if p.proposal:raise ValueError('The owner has a pending proposal to review.')
        if not text.strip():raise ValueError('Enter a non-empty proposal.')
        p.proposal={'id':secrets.token_hex(12),'text':text.strip()}
        return {'accepted_for_review':True,'id':p.proposal['id']}

    def inbox(self,meeting):
        p=self.active(meeting)
        return {'paired':bool(p),'share_transcript':p.share_transcript if p else False,'expires_in':max(0,int(p.expires-self.clock())) if p else 0,'proposal':p.proposal if p else None}

    def resolve(self,meeting,proposal_id):
        p=self.active(meeting)
        if not p or not p.proposal or p.proposal['id']!=proposal_id:raise ValueError('This proposal is no longer available.')
        p.proposal=None

    def revoke(self):self.pairing=None
