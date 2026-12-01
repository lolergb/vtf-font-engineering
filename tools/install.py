"""Install a reviewed skill for the current agent; no model, font or memory writes."""
import argparse
import hashlib
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def require(value,message):
    if not value:raise ValueError(message)

def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads(Path(path).read_text())

def payload(root,name):
    require(isinstance(name,str) and name and all(c.islower() or c.isdigit() or c=='-' for c in name),'Invalid skill name')
    catalog=read(root/'catalog.json')
    rows=[r for r in catalog['skills'] if r['name']==name]
    require(len(rows)==1,'Unknown or ambiguous skill; select one catalog entry')
    item=rows[0];source=root/item['path']
    require(source.resolve()==(root/'skills'/name).resolve(),'Unexpected source path')
    require(not source.is_symlink(),'Linked source is not an installable release')
    manifest=read(source/'distribution.json');files=item.get('file_hashes')
    require(isinstance(files,dict) and set(files)==set(manifest['files']),'Missing or inconsistent release file hashes')
    require(manifest['version']==item['skill_build'],'Version does not match catalog')
    data={}
    for name_in_skill,h in files.items():
        relative=Path(name_in_skill)
        require(not relative.is_absolute() and '..' not in relative.parts,'Unsafe release file path')
        path=source/relative
        require(not any(p.is_symlink() for p in (path,*path.parents) if p!=root and root in p.parents),'Linked release file')
        require(path.is_file() and source.resolve() in path.resolve().parents,'Missing or escaped release file')
        raw=path.read_bytes();require(digest(raw)==h,'Release file hash mismatch: '+name_in_skill)
        data[name_in_skill]=raw
    require('SKILL.md' in data,'Missing SKILL.md')
    return source,item,data

def destination(agent,name,skills_dir=None,home=None,environ=None):
    home=Path(home or Path.home());environ=os.environ if environ is None else environ
    if skills_dir is not None:base=Path(skills_dir).expanduser().absolute()
    elif agent=='codex':base=Path(environ.get('CODEX_HOME',str(home/'.codex'))).expanduser()/'skills'
    elif agent=='claude':base=home/'.claude/skills'
    else:raise ValueError('Generic agents need --skills-dir from their actual host configuration')
    require(base.is_absolute(),'Skill directory must be absolute')
    target=base/name
    require(not target.is_symlink(),'Refuse to replace a symlinked installation')
    require(not any(p.suffix in ('.glyphs','.glyphspackage') for p in (base,*base.parents)),'Installation cannot be inside a font source')
    return target

def existing_hashes(target):
    require(target.is_dir() and not target.is_symlink(),'Existing installation is not an ordinary directory')
    result={}
    for p in target.rglob('*'):
        require(not p.is_symlink(),'Existing installation contains links; inspect before replacing')
        if p.is_file() and '__pycache__' not in p.parts and p.name!='.DS_Store':result[str(p.relative_to(target))]=digest(p.read_bytes())
    return result

def install(root,name,agent,skills_dir=None,upgrade=False,backup_dir=None,home=None,environ=None):
    root=Path(root).resolve();source,item,data=payload(root,name)
    target=destination(agent,name,skills_dir,home,environ)
    require(target.resolve()!=source.resolve() and root not in target.resolve().parents,'Install outside the source checkout')
    expected={n:digest(raw) for n,raw in data.items()}
    result={'skill':name,'version':item['skill_build'],'agent':agent,'destination':str(target),'files':len(data),
            'entrypoint':str(target/'SKILL.md'),'memory':'untouched; optional and separate'}
    if target.exists():
        if existing_hashes(target)==expected:return dict(result,status='already_installed',backup=None)
        require(upgrade,'Different existing installation preserved; review it and rerun with --upgrade to back it up')
    target.parent.mkdir(parents=True,exist_ok=True)
    staged=Path(tempfile.mkdtemp(prefix='.'+name+'-install-',dir=target.parent));backup=None
    try:
        for n,raw in data.items():
            p=staged/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        require(existing_hashes(staged)==expected,'Staged installation failed verification')
        if target.exists():
            require(upgrade,'An installation appeared while staging; preserve it and inspect before retrying')
            backups=Path(backup_dir) if backup_dir else Path(home or Path.home())/'.local/share/vtf-font-engineering/backups'
            backups=backups.expanduser().absolute()
            require(not backups.is_symlink(),'Backup directory cannot be linked')
            br=backups.resolve();tr=target.resolve()
            require(root!=br and root not in br.parents and tr!=br and tr not in br.parents and br not in tr.parents,'Backup must be outside source checkout and installation')
            require(target.parent.resolve()!=br and target.parent.resolve() not in br.parents,'Backup must be outside agent skill discovery directory')
            backups.mkdir(parents=True,exist_ok=True,mode=0o700)
            backup=backups/(name+'-'+uuid.uuid4().hex)
            # Refuse cross-device rename before moving anything; no destructive fallback.
            require(target.stat().st_dev==backups.stat().st_dev,'Use a backup directory on the installation filesystem')
            target.rename(backup)
        try:staged.rename(target)
        except BaseException:
            if backup is not None and not target.exists():backup.rename(target)
            raise
        require(existing_hashes(target)==expected,'Installed files failed verification')
        return dict(result,status='updated' if backup else 'installed',backup=str(backup) if backup else None)
    finally:
        if staged.exists():shutil.rmtree(staged)

def run(command):
    r=subprocess.run(command,capture_output=True,text=True,timeout=60)
    return r.returncode,r.stdout.strip(),r.stderr.strip()

def doctor(app=None,cli=None,home=None,system=None,runner=run):
    system=system or platform.system();home=Path(home or Path.home())
    result={'system':system,'ready':False,'blockers':[],'optical_model_qa':'not tested by this installer'}
    if system!='Darwin':
        result['blockers'].append('Native Glyphs execution requires a Mac; installing instructions here does not provide that engine')
        return result
    candidates=[Path(cli)] if cli else [Path(p) for p in [shutil.which('glyphs'),str(home/'.local/bin/glyphs'),str(home/'.local/share/vtf-font-engineering/runtime/glyphs-cli/bin/glyphs')] if p]
    executable=next((p for p in candidates if p.is_file() and os.access(p,os.X_OK)),None)
    if executable is None:result['blockers'].append('glyphs-cli executable missing')
    apps=[Path(app)] if app else [p for base in (Path('/Applications'),home/'Applications') if base.exists() for p in base.glob('Glyphs*.app')]
    valid=[]
    for p in apps:
        try:
            with (p/'Contents/Info.plist').open('rb') as f:info=plistlib.load(f)
            if info.get('CFBundleIdentifier','').startswith('com.GeorgSeifert.Glyphs'):
                valid.append((p,str(info.get('CFBundleShortVersionString','unknown'))))
        except (OSError,ValueError,plistlib.InvalidFileException):continue
    # Prefer the actually tested major version. Do not silently select arbitrary installations.
    if not app:valid=[x for x in valid if x[1].startswith('4.')]
    if len(valid)!=1:result['blockers'].append('Glyphs app missing or ambiguous; resolve an explicit installed app path')
    if result['blockers']:return result
    app_path,app_version=valid[0];result.update(cli=str(executable),app=str(app_path),app_version=app_version)
    code,out,err=runner([str(executable),'--version'])
    if code!=0:result['blockers'].append('glyphs-cli version check failed: '+err);return result
    result['cli_version']=out
    probe='import json; from GlyphsApp import Glyphs, GSFont; print("VTF_ENGINE_PROBE="+json.dumps({"version":str(Glyphs.versionString),"serialization_api":hasattr(GSFont(),"propertyListValueFormat_error_")}))'
    code,out,err=runner([str(executable),'run','--app',str(app_path),'--plugins','','-c',probe])
    proof=next((line.split('=',1)[1] for line in out.splitlines() if line.startswith('VTF_ENGINE_PROBE=')),None)
    if code!=0 or proof is None:result['blockers'].append('Native Glyphs probe failed: '+(err or out)[-2000:]);return result
    result['engine']=json.loads(proof)
    if result['engine'].get('serialization_api') is not True:
        result['blockers'].append('Native serialization API required by the skill is missing');return result
    result['ready']=True
    result['tested_version_match']=result['cli_version']=='0.7.0' and app_version=='4.1.1'
    result['probe']='Read-only engine import; no input fonts, plugins, exports or live-document operations'
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--skill',default='glyphs-panose')
    p.add_argument('--agent',choices=['codex','claude','generic'])
    p.add_argument('--skills-dir',type=Path);p.add_argument('--upgrade',action='store_true');p.add_argument('--backup-dir',type=Path)
    p.add_argument('--doctor-only',action='store_true');p.add_argument('--app',type=Path);p.add_argument('--cli',type=Path)
    p.add_argument('--receipt',type=Path)
    a=p.parse_args()
    require(a.doctor_only or a.agent,'Identify the running agent with --agent; model provider does not identify a host')
    if a.receipt:
        receipt=a.receipt.expanduser().absolute();root=a.root.resolve()
        require(not receipt.exists() and not receipt.is_symlink(),'Receipt must be a new private file')
        require(root not in receipt.resolve().parents and receipt.resolve()!=root,'Receipt is private; write it outside the checkout')
        if not a.doctor_only:
            target=destination(a.agent,a.skill,a.skills_dir)
            require(target.resolve() not in receipt.resolve().parents,'Receipt must be outside the installed skill')
        require(not any(p.suffix in ('.glyphs','.glyphspackage') for p in (receipt,*receipt.parents)),'Receipt cannot be inside a font source')
    result={'schema':'vtf-font-engineering-installation/1'}
    if not a.doctor_only:result['installation']=install(a.root,a.skill,a.agent,a.skills_dir,a.upgrade,a.backup_dir)
    try:result['runtime']=doctor(a.app,a.cli)
    except (OSError,ValueError,subprocess.TimeoutExpired) as e:
        result['runtime']={'ready':False,'blockers':[str(e)]}
    if a.receipt:
        receipt.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        fd=os.open(receipt,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result['runtime']['ready'] else 2

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError) as error:sys.exit('Installation error: '+str(error))
