"""Local companion bridge client for cooperating external agents."""
import os
import httpx

class DelegateClient:
    def __init__(self, token, port=8765, transport=None):
        if not token or len(token)>128:raise ValueError('Set OPENPRESENCE_DELEGATE_TOKEN from the meeting pairing screen.')
        if not 1<=int(port)<=65535:raise ValueError('Invalid local port.')
        self.client=httpx.Client(base_url=f'http://127.0.0.1:{int(port)}/api/delegation',headers={'x-op-delegate':token},timeout=25,trust_env=False,follow_redirects=False,transport=transport)

    def request(self,method,path,body=None,timeout=None):
        r=self.client.request(method,path,json=body,**({'timeout':timeout} if timeout is not None else {}))
        try:data=r.json()
        except ValueError:raise RuntimeError('OpenPresence returned an invalid response.') from None
        if r.status_code!=200:
            raise RuntimeError(data.get('detail','OpenPresence bridge rejected request.') if isinstance(data,dict) else 'OpenPresence bridge rejected request.')
        return data

    def status(self):return self.request('GET','/status')
    def transcript(self):return self.request('GET','/transcript')
    def propose(self,text,assignment_id=None):
        body={'text':text}
        if assignment_id is not None:body['assignment_id']=assignment_id
        return self.request('POST','/proposal',body)
    def run_assignment(self,assignment_id,model='qwen3:4b',include_transcript=False):
        return self.request('POST','/run-assignment',{'assignment_id':assignment_id,'model':model,'include_transcript':include_transcript},timeout=70)
    def close(self):self.client.close()


def from_environment():
    return DelegateClient(os.environ.get('OPENPRESENCE_DELEGATE_TOKEN',''),os.environ.get('OPENPRESENCE_PORT','8765'))
