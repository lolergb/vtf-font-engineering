"""Build a shareable skill from an explicit public allowlist, never a directory zip."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile


def package(root, output):
    root = Path(root).resolve()
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.suffix != '.zip':
        raise ValueError('Output must be a new .zip file')
    if root == output.resolve() or root in output.resolve().parents:
        raise ValueError('Release must be outside the skill')
    manifest = root/'distribution.json'
    if manifest.is_symlink():
        raise ValueError('Public manifest cannot be a symlink')
    data = json.loads(manifest.read_text())
    if data.get('schema') != 'glyphs-panose-distribution/1':
        raise ValueError('Invalid distribution manifest')
    names = data['files']
    if not isinstance(names, list) or not names or len(names) != len(set(names)):
        raise ValueError('Public files must be unique')
    entries = []
    for name in sorted(names):
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or str(rel) != name or '\\' in name:
            raise ValueError('Unsafe public path')
        allowed = name in ('SKILL.md', 'distribution.json', 'agents/openai.yaml') or (
            rel.parts[0] == 'scripts' and rel.suffix == '.py') or (
            rel.parts[0] == 'references' and rel.suffix in ('.md','.json','.svg','.txt'))
        if not allowed or any(x.lower() in ('private','memory','evidence','__pycache__') for x in rel.parts):
            raise ValueError('Private or unsupported artifact in public allowlist')
        path = root.joinpath(*rel.parts)
        if any(p.is_symlink() for p in (path, *path.parents) if p != root and root in p.parents):
            raise ValueError('Public assets cannot be symlinks')
        if not path.is_file() or root not in path.resolve().parents:
            raise ValueError('Missing or escaped public asset')
        entries.append((name,path.read_bytes()))
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in entries:
            info=zipfile.ZipInfo('glyphs-panose/'+name,date_time=(2026,12,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,raw)
    return {'version':data['version'],'zip':str(output),'files':len(entries),
            'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'entries':{name:hashlib.sha256(raw).hexdigest() for name,raw in entries}}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(package(a.root,a.out),indent=2))
