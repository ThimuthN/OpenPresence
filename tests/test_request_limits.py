import pytest
from fastapi.testclient import TestClient
from openpresence.app import app, TOKEN

@pytest.mark.parametrize('path', ['/api/transcribe','/api/documents/preview','/api/chat','/api/delegation/proposal'])
def test_reject_invalid_credentials_before_parsing(path):
    with TestClient(app) as client:
        r=client.post(path,content=b'not valid data',headers={'content-type':'application/json'})
        assert r.status_code==403

@pytest.mark.parametrize('path,limit', [('/api/transcribe',12_000_000+65536),('/api/documents/preview',5_000_000+65536),('/api/chat',4*1024*1024)])
def test_declared_oversize_rejected_before_parser(path,limit):
    with TestClient(app) as client:
        r=client.post(path,content=b'bad',headers={'x-op-token':TOKEN,'content-length':str(limit+1),'content-type':'application/json'})
        assert r.status_code==413

def test_streamed_oversize_rejected_even_without_declared_length():
    with TestClient(app) as client:
        def chunks():
            for _ in range(5):yield b'x'*(1024*1024)
        r=client.post('/api/chat',content=chunks(),headers={'x-op-token':TOKEN,'content-type':'application/json'})
        assert r.status_code==413

def test_understated_content_length_rejected():
    with TestClient(app) as client:
        r=client.post('/api/chat',content=b'{}',headers={'x-op-token':TOKEN,'content-length':'1','content-type':'application/json'})
        assert r.status_code==400
