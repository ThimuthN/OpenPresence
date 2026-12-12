"""Fetch known reviewed Git blobs as inert Markdown, with SHA-1 integrity checks.
Run on a networked machine. No packages or hooks executed. Full skill bundles separate.
"""
import base64
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

SOURCES = {
    'frontend-design': ('anthropics/skills','a5333457c414d20d625f307df945842c0952ecc3'),
    'find-skills': ('vercel-labs/skills','a41bdd074bb587afd861332cf2f473f3154de4d7'),
    'taste': ('Leonxlnx/taste-skill','7dc7a9fed097364515581a28ec45ef955620eede'),
    'anti-slop': ('muris11/anti-ai-slop','ab66292fff44ed5e581c16301fe067b47846cc0c'),
    'anti-slop-ui': ('muris11/anti-ai-slop','109eb85ad570b3c3ceb988e715e0aeb15c0b8f42'),
    'impeccable': ('pbakaus/impeccable','987c3788fe69e80b3d9a2d437e9ed7e3620f6443'),
    'ui-ux-pro-max': ('nextlevelbuilder/ui-ux-pro-max-skill','5345c6f08256e0d7ac5a107d4261cc69219f3d6d'),
    'systematic-debugging': ('obra/superpowers','49ac00f03e8d6cd4e5bcc231baab562530e0841d'),
    'test-driven-development': ('obra/superpowers','46838cc9e893c06259e3bdad0fc2425b36242f15'),
    'verification-before-completion': ('obra/superpowers','7d45333cc4a49c57a80df6c1fe2fa777a207afbc'),
    'web-design-guidelines': ('vercel-labs/agent-skills','6e67f6e080d104973fe89a7903464c74d980edca'),
    'webapp-testing': ('anthropics/skills','4726215301db64a0cc4d41fc3219c61f37a30f4a'),
    'mcp-builder': ('anthropics/skills','d61a9056202a0f8b2d064c896e62f415c45b1bf1'),
    'fastapi': ('mindrally/skills','225a45df6660447a74d03484aaad604c81485b9a'),
    'three-js': ('mindrally/skills','25e4c7f66a339878866430d54276d9caa05f84fc'),
    'electron': ('mindrally/skills','a32e2f1f3d2c05fb2e59a796dd983ed697dcc5b7'),
    'tauri': ('mindrally/skills','0583fa269a0db4116b6721641de6c49dc9207114'),
    'secure-ai': ('oakoss/agent-skills','41c69e612a0ffe047769b365f4994979f0eadd36'),
    'local-first': ('oakoss/agent-skills','ce18a9c7adaedf8931d38e2cbce2aaf5da116f29'),
}

def main():
    target=Path(__file__).resolve().parents[1]/'.skill-review'
    target.mkdir(exist_ok=True)
    failed=[]
    for name,(repo,sha) in SOURCES.items():
        try:
            req=Request(f'https://api.github.com/repos/{repo}/git/blobs/{sha}',headers={'Accept':'application/vnd.github+json','User-Agent':'OpenPresence-reference-review'})
            with urlopen(req,timeout=15) as response:
                payload=json.loads(response.read(2_000_001))
            raw=base64.b64decode(payload['content'])
            actual=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
            if actual!=sha or len(raw)>500_000:raise ValueError('Blob does not match reviewed source')
            (target/(name+'.md')).write_bytes(raw)
            print('Verified:',name)
        except Exception as e:
            print('Unavailable:',name,type(e).__name__);failed.append(name)
    return 1 if failed else 0

if __name__=='__main__':raise SystemExit(main())
