"""Check catalog, public skill payloads and their portable software tests."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PULL_HANDLES_ICON = ROOT / 'scripts/glyphs/Pull Handles.glyphsTool/Contents/Resources/PullHandles.pdf'
PULL_HANDLES_ICON_SHA256 = 'c9adeaea10e3bea408b873c88bd795c9a563f097fcdb95f0f5accd6fc996a349'

def check():
    catalog=json.loads((ROOT/'catalog.json').read_text())
    assert catalog['schema']=='vtf-font-engineering-catalog/1'
    env=dict(os.environ,GLYPHS_PANOSE_MEMORY='off',PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable,'-m','unittest','discover','-s',str(ROOT/'tools'),
                    '-p','test_*.py','-v'],env=env,check=True)
    names=set()
    for item in catalog['skills']:
        name=item['name'];assert name not in names;names.add(name)
        folder=(ROOT/item['path']).resolve()
        assert folder.parent==ROOT/'skills' and folder.name==name
        manifest=json.loads((folder/'distribution.json').read_text())
        expected=set(manifest['files'])
        actual={str(p.relative_to(folder)) for p in folder.rglob('*')
                if p.is_file() and '__pycache__' not in p.parts and p.name!='.DS_Store'}
        assert expected==actual, f'{name}: public payload differs from allowlist'
        assert manifest['version']==item['skill_build']
        assert set(item['file_hashes'])==expected
        assert all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==h
                   for name,h in item['file_hashes'].items())
        for path in folder.rglob('*'):
            assert not path.is_symlink(), f'{name}: symlink is not distributable'
        env=dict(os.environ,GLYPHS_PANOSE_MEMORY='off',PYTHONDONTWRITEBYTECODE='1')
        subprocess.run([sys.executable,'-m','unittest','discover','-s',str(folder/'scripts'),
                        '-p','test_*.py','-v'],env=env,check=True)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/(name+'.zip')
            result=subprocess.run([sys.executable,str(folder/'scripts/package_skill.py'),
                                   '--out',str(out)],env=env,check=True,capture_output=True,text=True)
            receipt=json.loads(result.stdout)
            assert receipt['sha256']==item['package_sha256'], f'{name}: release hash differs'
            assert len(receipt['entries'])==len(expected)
        print(f'{name}: public payload, tests and reproducible package passed')
    for path in ROOT.rglob('*'):
        if '.git' in path.parts or '__pycache__' in path.parts or not path.is_file():continue
        if path == PULL_HANDLES_ICON:
            assert hashlib.sha256(path.read_bytes()).hexdigest() == PULL_HANDLES_ICON_SHA256, path
        else:
            assert path.suffix.lower() not in ('.sqlite3','.db','.glyphs','.ttf','.otf','.woff','.woff2','.pdf','.zip'),path
        # Publication check for accidental personal absolute paths, not a secret scanner.
        assert ('/'+'Users/').encode() not in path.read_bytes(),path
    print(f'{len(names)} skill(s) checked; no private font/memory artifacts or personal paths found')

if __name__=='__main__':check()
