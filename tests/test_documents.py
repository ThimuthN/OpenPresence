from openpresence.app import BOOTSTRAP_TOKEN
import io
import zipfile
import pytest
from fastapi.testclient import TestClient
from openpresence.app import app

@pytest.fixture
def client():
    with TestClient(app) as c:
        c.headers.update({'x-op-token':c.get('/api/session',headers={'x-op-bootstrap':BOOTSTRAP_TOKEN}).json()['token']})
        yield c

def preview(client,name,raw):
    return client.post('/api/documents/preview',files={'document':(name,raw,'application/octet-stream')})

def docx(xml):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('word/document.xml',xml)
    return buf.getvalue()

def test_text_preview(client):
    r=preview(client,'brief.md',b'Private meeting brief')
    assert r.status_code==200 and r.json()=={'title':'brief.md','body':'Private meeting brief'}

def test_docx_preview(client):
    raw=docx('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Launch Friday</w:t></w:r></w:p></w:body></w:document>')
    r=preview(client,'brief.docx',raw)
    assert r.status_code==200 and r.json()['body']=='Launch Friday'

def test_pdf_preview(client):
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
    writer=PdfWriter(); page=writer.add_blank_page(612,792)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
    stream=DecodedStreamObject();stream.set_data(b'BT /F1 16 Tf 50 700 Td (Launch Friday) Tj ET');page[NameObject('/Contents')]=writer._add_object(stream)
    buf=io.BytesIO();writer.write(buf)
    r=preview(client,'brief.pdf',buf.getvalue());assert r.status_code==200 and 'Launch Friday' in r.json()['body']

def test_import_rejects_bad_data(client):
    assert preview(client,'bad.exe',b'abc').status_code==400
    assert preview(client,'bad.pdf',b'not pdf').status_code==400
    assert preview(client,'bad.docx',b'not zip').status_code==400
    assert preview(client,'empty.txt',b'   ').status_code==400
    assert preview(client,'large.txt',b'x'*200001).status_code==400
    assert preview(client,'bomb.docx',docx('x'*5_000_001)).status_code==400
    assert preview(client,'xxe.docx',docx('<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>')).status_code==400
    assert client.post('/api/documents/preview',headers={'x-op-token':'wrong'},files={'document':('a.txt',b'x')}).status_code==403
