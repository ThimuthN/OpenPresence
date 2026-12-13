import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def test_real_stdio_process_modern_and_legacy():
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def respond(self,data,status=200):
            payload=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_GET(self):
            assert self.headers['x-op-delegate']=='fixture-secret'
            calls.append(self.path)
            if self.path.endswith('/status'):self.respond({'state':'connected'})
            else:self.respond({'detail':'Transcript is not shared.'},403)
        def do_POST(self):
            assert self.headers['x-op-delegate']=='fixture-secret'
            calls.append(self.path);data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert data in ({'text':'A draft.'},{'text':'Assigned draft.','assignment_id':'a'*24});self.respond({'accepted_for_review':True})
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    meta={'io.modelcontextprotocol/protocolVersion':'2026-07-28','io.modelcontextprotocol/clientCapabilities':{}}
    def request(i,method,params=None):return {'jsonrpc':'2.0','id':i,'method':method,'params':params or {}}
    requests=[request(1,'server/discover',{'_meta':meta}),request(2,'tools/list',{'_meta':meta}),request(3,'tools/call',{'name':'meeting_status','_meta':meta}),request(4,'tools/call',{'name':'meeting_transcript','_meta':meta}),request(5,'tools/call',{'name':'propose_meeting_reply','arguments':{'text':'A draft.'},'_meta':meta}),request(6,'tools/call',{'name':'speak','arguments':{},'_meta':meta}),request(7,'tools/list',{'_meta':{**meta,'io.modelcontextprotocol/protocolVersion':'2099-01-01'}}),request(8,'initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'fixture','version':'1'}}),{'jsonrpc':'2.0','method':'notifications/initialized'},request(9,'tools/list'),request(10,'tools/call',{'name':'propose_meeting_reply','arguments':{'text':'','unexpected':True}}),request(11,'tools/call',{'name':'meeting_status'}),request(12,'tools/call',{'name':'propose_meeting_reply','arguments':{'text':'Assigned draft.','assignment_id':'a'*24}}),request(13,'tools/call',{'name':'propose_meeting_reply','arguments':{'text':'Invalid','assignment_id':'bad'}})]
    try:
        result=subprocess.run([sys.executable,'-m','openpresence.mcp_bridge'],input=''.join(json.dumps(r)+'\n' for r in requests),text=True,capture_output=True,timeout=15,cwd=Path(__file__).resolve().parents[1],env={**os.environ,'OPENPRESENCE_DELEGATE_TOKEN':'fixture-secret','OPENPRESENCE_PORT':str(server.server_port)})
    finally:server.shutdown();server.server_close();thread.join()
    assert result.returncode==0,result.stderr
    assert 'fixture-secret' not in result.stdout+result.stderr
    responses={r['id']:r for r in map(json.loads,result.stdout.splitlines())};assert len(responses)==13
    assert '2026-07-28' in responses[1]['result']['supportedVersions']
    assert {t['name'] for t in responses[2]['result']['tools']}=={'meeting_status','meeting_transcript','propose_meeting_reply'}
    assert responses[3]['result']['resultType']=='complete' and json.loads(responses[3]['result']['content'][0]['text'])['state']=='connected'
    assert responses[4]['result']['isError'] and 'not shared' in responses[4]['result']['content'][0]['text']
    assert json.loads(responses[5]['result']['content'][0]['text'])['accepted_for_review']
    assert responses[6]['error']['code']==-32602 and responses[7]['error']['code']==-32022
    assert responses[8]['result']['protocolVersion']=='2025-11-25' and 'resultType' not in responses[9]['result']
    assert responses[10]['error']['code']==-32602 and not responses[11]['result']['isError']
    assert not responses[12]['result']['isError'] and responses[13]['error']['code']==-32602
    assert calls==['/api/delegation/status','/api/delegation/transcript','/api/delegation/proposal','/api/delegation/status','/api/delegation/proposal']
