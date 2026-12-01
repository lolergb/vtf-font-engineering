"""Private, evidence-bound PANOSE case memory. No training or automatic font edits.
Trust is operational: an attestation records a real review; JSON cannot prove who
looked at a drawing. Never fabricate human/independent reviews for the agent.
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from panose_rules import validate

SKILL = Path(__file__).resolve().parents[1]
CONFIG = Path.home()/'.config/glyphs-panose/memory.json'
HEX = re.compile(r'^[0-9a-f]{64}$')
TAG = re.compile(r'^[a-z0-9][a-z0-9:_-]{0,79}$')
ALLOWED = {'.json','.svg','.png','.jpg','.jpeg','.txt','.md','.html'}


def require(ok, message):
    if not ok: raise ValueError(message)


def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)


def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(data):return hashlib.sha256(data).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def nonempty(x):return isinstance(x,str) and bool(x.strip())


def external(path):
    p=Path(path).expanduser().absolute();r=p.resolve()
    require(not p.is_symlink(),'Memory root cannot be a symlink')
    require(SKILL!=r and SKILL not in r.parents and r not in SKILL.parents,
            'Private memory must be disjoint from the skill folder')
    require(not any(x.suffix in ('.glyphs','.glyphspackage') for x in [r,*r.parents]),
            'Memory cannot be inside a font source')
    return r


def resolve_root(explicit=None):
    if explicit:return external(explicit)
    env=os.environ.get('GLYPHS_PANOSE_MEMORY')
    if env=='off':return None
    if env:return external(env)
    if not CONFIG.exists():return None
    require(not CONFIG.is_symlink(),'Memory configuration cannot be a symlink')
    cfg=read(CONFIG)
    require(cfg.get('schema')=='glyphs-panose-memory-config/1','Invalid private configuration')
    return external(cfg['root']) if cfg.get('enabled') is True else None


def write_private(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data)


def init(root,owner,reviewers,mode='production'):
    root=external(root)
    require(mode in ('production','test'),'Unknown memory mode')
    require(nonempty(owner),'Owner identity required')
    require(isinstance(reviewers,dict),'Reviewer registry required')
    for key,v in reviewers.items():
        require(nonempty(key) and v.get('kind') in ('human','independent') and nonempty(v.get('provenance')),
                'Each reviewer requires a human/independent kind and provenance')
    require(owner in reviewers and reviewers[owner]['kind']=='human','Owner must be a registered human')
    policy={'schema':'glyphs-panose-memory/1','mode':mode,'owner':owner,'reviewers':reviewers}
    if root.exists():
        require(root.is_dir(),'Memory root must be a directory')
        if (root/'policy.json').exists():
            require(read(root/'policy.json')==policy,'Existing policy differs; never silently replace it')
            return Memory(root).stats()
        require(not any(root.iterdir()),'Refuse to initialize a nonempty directory')
    root.mkdir(parents=True,exist_ok=True,mode=0o700);root.chmod(0o700)
    (root/'evidence').mkdir(mode=0o700)
    write_private(root/'policy.json',(canonical(policy)+'\n').encode())
    db=sqlite3.connect(root/'memory.sqlite3')
    try:
        db.execute('CREATE TABLE meta (name TEXT PRIMARY KEY, value TEXT NOT NULL)')
        db.execute('INSERT INTO meta VALUES (?,?)',('policy_hash',digest(policy)))
        db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL, created TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL)')
        db.execute('PRAGMA user_version=1');db.commit()
    finally:db.close()
    (root/'memory.sqlite3').chmod(0o600)
    return Memory(root).stats()


class Memory:
    def __init__(self,root):
        self.root=external(root)
        for name in ['policy.json','memory.sqlite3','evidence']:
            p=self.root/name
            require(p.exists() and not p.is_symlink(),'Missing or linked private memory component: '+name)
        self.policy=read(self.root/'policy.json')
        require(self.policy.get('schema')=='glyphs-panose-memory/1','Invalid memory schema')

    def connect(self):
        db=sqlite3.connect(self.root/'memory.sqlite3',timeout=10)
        require(db.execute('PRAGMA user_version').fetchone()[0]==1,'Unsupported database version')
        row=db.execute('SELECT value FROM meta WHERE name=?',('policy_hash',)).fetchone()
        require(row and row[0]==digest(self.policy),'Reviewer policy has changed outside the ledger')
        return db

    def events(self,db=None):
        own=db is None;db=db or self.connect();out=[];previous='0'*64
        try:
            for seq,event_id,kind,text,created,prev,h in db.execute('SELECT seq,id,kind,data,created,prev,hash FROM events ORDER BY seq'):
                data=json.loads(text)
                require(prev==previous and h==digest([seq,event_id,kind,data,created,prev]),'Memory history integrity failure')
                for e in data.get('evidence',[]):
                    p=self.root/'evidence'/e['blob']
                    require(p.parent==self.root/'evidence' and not p.is_symlink() and p.is_file(),'Missing or unsafe evidence blob')
                    require(sha(p.read_bytes())==e['sha256'],'Evidence changed; do not reuse this memory')
                out.append({'id':event_id,'kind':kind,'data':data,'hash':h,'seq':seq});previous=h
            return out
        finally:
            if own:db.close()

    def append(self,kind,data):
        event_id=kind+'-'+digest(data)
        db=self.connect()
        try:
            db.execute('BEGIN IMMEDIATE');events=self.events(db)
            if any(e['id']==event_id for e in events):db.rollback();return event_id
            seq=(events[-1]['seq']+1) if events else 1;prev=events[-1]['hash'] if events else '0'*64
            created=datetime.now(timezone.utc).isoformat();h=digest([seq,event_id,kind,data,created,prev])
            db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(seq,event_id,kind,canonical(data),created,prev,h));db.commit()
            return event_id
        except BaseException:db.rollback();raise
        finally:db.close()

    def evidence(self,files):
        require(isinstance(files,list) and bool(files),'Evidence files required')
        out=[]
        for item in files:
            require(set(item)<={'path','sha256','label'} and {'path','sha256'}<=set(item),'Evidence needs path and pinned SHA-256')
            p=Path(item['path']).expanduser().resolve(strict=True)
            require(p.is_file() and p.suffix.lower() in ALLOWED,'Unsupported evidence; do not copy font binaries or PDF books')
            require(p.stat().st_size<=20_000_000,'Evidence exceeds 20 MB; select a bounded artifact')
            raw=p.read_bytes();h=sha(raw);require(h==item['sha256'],'Evidence hash does not match the reviewed file')
            name=h+p.suffix.lower();dest=self.root/'evidence'/name
            if dest.exists():require(not dest.is_symlink() and sha(dest.read_bytes())==h,'Stored evidence integrity failure')
            else:write_private(dest,raw)
            out.append({'blob':name,'sha256':h,'label':item.get('label',p.name),'original_path':str(p)})
        return out

    def observe(self,case):
        allowed={'source_sha256','family_label','sample','values','actor','tags','evidence','synthetic','context'}
        require(set(case)<=allowed,'Unsupported observation field: observations cannot self-certify')
        require(HEX.fullmatch(case.get('source_sha256','')),'Source SHA-256 required')
        require(isinstance(case.get('sample'),dict) and nonempty(case['sample'].get('scope_id')),'Explicit sample scope required')
        require(nonempty(case.get('actor')) and nonempty(case.get('family_label')),'Actor and family label required')
        require(type(case.get('synthetic')) is bool,'Explicit synthetic flag required')
        require(self.policy['mode']=='test' or not case['synthetic'],'Synthetic QA cases cannot enter production memory')
        validate(case.get('values'))
        tags=case.get('tags',[]);require(isinstance(tags,list) and all(isinstance(t,str) and TAG.fullmatch(t) for t in tags),'Invalid anatomical tags')
        data=dict(case);canonical(data)
        data['case_id']='case-'+digest({'source_sha256':case['source_sha256'],'sample':case['sample']})
        data['tags']=sorted(set(tags));data['evidence']=self.evidence(case['evidence'])
        return self.append('observation',data)

    def find(self,event_id,kind):
        event=next((x for x in self.events() if x['id']==event_id),None)
        require(event and event['kind']==kind,'Unknown '+kind+' event')
        return event['data']

    def propose(self,observation_id,changes,rationale,actor,evidence):
        obs=self.find(observation_id,'observation')
        require(nonempty(actor),'Proposal author required')
        require(isinstance(changes,dict) and bool(changes),'Correction needs explicit positions')
        require(set(changes)==set(rationale),'Every correction needs its own rationale')
        values=obs['values'][:]
        for p,v in changes.items():
            require(p in [str(i) for i in range(1,11)] and type(v) is int,'Positions and values must be valid integers')
            require(nonempty(rationale[p]),'Missing correction rationale');values[int(p)-1]=v
        if values[0]!=obs['values'][0]:require(set(changes)=={str(i) for i in range(1,11)},'Family Kind change requires all ten fields to be reviewed')
        validate(values)
        return self.append('correction',{'observation_id':observation_id,'case_id':obs['case_id'],'values':values,'changes':changes,'rationale':rationale,'actor':actor,'evidence':self.evidence(evidence)})

    def accept(self,correction_id,attestation_file):
        correction=self.find(correction_id,'correction');obs=self.find(correction['observation_id'],'observation')
        p=Path(attestation_file).resolve(strict=True);raw=p.read_bytes();a=json.loads(raw)
        expected={'schema','mode','correction_id','decision','reviewer_id','basis','positions','source_ref','observed_features','evidence_sha256'}
        require(set(a)==expected and a['schema']=='glyphs-panose-attestation/1','Invalid verification attestation')
        require(a['mode']==self.policy['mode'],'Test and production attestations cannot mix')
        require(a['correction_id']==correction_id and a['decision']=='accept','Attestation is not for this exact correction')
        reviewer=a['reviewer_id'];person=self.policy['reviewers'].get(reviewer)
        require(person is not None,'Reviewer is not in the private trusted registry')
        require(reviewer not in (obs['actor'],correction['actor']),'An author cannot verify its own correction')
        require(a['basis']=={'human':'human_visual_review','independent':'independent_visual_review'}[person['kind']],
                'Published metadata, repetition, confidence and software tests are not optical review')
        require(sorted(a['positions'])==sorted(correction['changes']),'Review does not cover every changed field')
        hashes=sorted({x['sha256'] for x in obs['evidence']+correction['evidence']})
        require(sorted(a['evidence_sha256'])==hashes,'Review is not bound to all source and correction evidence')
        require(nonempty(a['source_ref']) and not a['source_ref'].startswith('memory://') and nonempty(a['observed_features']),
                'A real external review reference and observed features are required')
        return self.append('review',{'correction_id':correction_id,'reviewer_id':reviewer,'attestation':a,
               'evidence':self.evidence([{'path':str(p),'sha256':sha(raw),'label':'review attestation'}])})

    def revoke(self,review_id,actor,reason):
        review=self.find(review_id,'review')
        require(actor in (review['reviewer_id'],self.policy['owner']),'Only the reviewer or owner can revoke a verification')
        require(nonempty(reason),'Revocation reason required')
        return self.append('revocation',{'review_id':review_id,'actor':actor,'reason':reason})

    def state(self):
        events=self.events();index={e['id']:e for e in events};revoked={e['data']['review_id'] for e in events if e['kind']=='revocation'}
        groups={}
        for e in events:
            if e['kind']!='review' or e['id'] in revoked:continue
            correction=index[e['data']['correction_id']]['data'];obs=index[correction['observation_id']]['data']
            group=groups.setdefault(obs['case_id'],{'case':obs,'fields':{},'kinds':set(),'reviews':[]})
            group['kinds'].add(correction['values'][0]);group['reviews'].append(e['id'])
            for p,v in correction['changes'].items():
                field=group['fields'].setdefault(p,{});field.setdefault(v,[]).append({'review':e['id'],'correction':e['data']['correction_id'],'rationale':correction['rationale'][p]})
        eligible=[];conflicts=[]
        for case_id,g in groups.items():
            conflict=len(g['kinds'])!=1 or any(len(v)!=1 for v in g['fields'].values())
            if not conflict:
                values=g['case']['values'][:]
                for p,vs in g['fields'].items():values[int(p)-1]=next(iter(vs))
                try:validate(values)
                except ValueError:conflict=True
            if conflict:conflicts.append(case_id);continue
            g['case_id']=case_id;g['family_kind']=next(iter(g['kinds']));eligible.append(g)
        return events,eligible,conflicts

    def query(self,family_kind,position,tags=(),identity=None,limit=5):
        require(type(family_kind) is int and family_kind in (2,3,4,5),'Query needs the correct PANOSE family schema')
        require(type(position) is int and 1<=position<=10,'Query position must be 1..10')
        require(type(limit) is int and 1<=limit<=50,'Limit must be 1..50')
        require(all(isinstance(t,str) and TAG.fullmatch(t) for t in tags),'Invalid query tags')
        case_id=None
        if identity:
            require(set(identity)=={'source_sha256','sample'} and HEX.fullmatch(identity['source_sha256']) and nonempty(identity['sample'].get('scope_id')),'Invalid exact identity')
            case_id='case-'+digest(identity)
        events,eligible,conflicts=self.state();matches=[]
        for g in eligible:
            if g['family_kind']!=family_kind or str(position) not in g['fields']:continue
            value,refs=next(iter(g['fields'][str(position)].items()))
            if value==0:continue  # A verified abstention is not a positive class example.
            obs=g['case'];exact=case_id==g['case_id'];common=sorted(set(tags)&set(obs['tags']))
            if not exact and not common:continue
            matches.append({'case_id':g['case_id'],'family_label':obs['family_label'],'source_sha256':obs['source_sha256'],
              'sample':obs['sample'],'family_kind':family_kind,'position':position,'value':value,
              'match':'exact' if exact else 'contextual','matched_tags':common,'review_refs':sorted({x['review'] for x in refs}),
                'rationale':sorted({x['rationale'] for x in refs}),
                'evidence':obs['evidence'] + [item for ref in refs for item in self.find(ref['correction'],'correction')['evidence']],
              'use':'Review this example against the current drawing; never copy the vector automatically'})
        matches.sort(key=lambda x:(x['match']!='exact',-len(x['matched_tags']),x['case_id']))
        return {'schema':'glyphs-panose-recall/1','references':matches[:limit],'excluded_conflicts':conflicts,
                'provisional_observations':sum(e['kind']=='observation' for e in events),
                'notice':'Only verified fields are returned. Counts, repetitions and tag overlap are not confidence. Contextual matches do not authorize a new value.'}

    def stats(self):
        events,eligible,conflicts=self.state()
        return {'schema':'glyphs-panose-memory-status/1','mode':self.policy['mode'],'events':len(events),
                'head':events[-1]['hash'] if events else '0'*64,
                'observations':sum(e['kind']=='observation' for e in events),
                'proposed_corrections':sum(e['kind']=='correction' for e in events),
                'reviews':sum(e['kind']=='review' for e in events),'verified_cases':len(eligible),
                'conflicting_cases':len(conflicts),'revocations':sum(e['kind']=='revocation' for e in events)}


def file_evidence(paths):return [{'path':str(Path(p).resolve()),'sha256':sha(Path(p).read_bytes())} for p in paths]


def ingest_report(root,plan_path,inventory_paths,actor='agent:unverified',synthetic=False):
    # Validate exactly the same plan/sample evidence as the report; no native font write.
    from report_html import build_report
    plan=read(plan_path);inventories=[read(p) for p in inventory_paths];build_report(plan,inventories)
    memory=Memory(root);ids=[]
    for change in plan['changes']:
        sample={'scope_id':change['target'],'owner':change['expected_owner'],
                'variable_defaults':plan.get('variable_defaults',{})}
        ids.append(memory.observe({'source_sha256':plan['source_sha256'],'family_label':plan['family'],'sample':sample,
          'values':change['values'],'actor':actor,'tags':change.get('memory_tags',[]),'synthetic':synthetic,
          'context':{'status':'unverified agent observation','decisions':change['decisions']},
          'evidence':file_evidence([plan_path,*inventory_paths])}))
    return {'status':'recorded_unverified','observations':ids,'verified_by_this_run':0}


def configure(root):
    root=external(root);Memory(root).stats();CONFIG.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    require(not CONFIG.is_symlink(),'Configuration cannot be linked')
    data={'schema':'glyphs-panose-memory-config/1','enabled':True,'root':str(root)}
    if CONFIG.exists():require(read(CONFIG)==data,'Existing configuration differs; reconcile before replacing')
    else:write_private(CONFIG,(canonical(data)+'\n').encode())
    return {'configured':str(CONFIG),'private_root':str(root)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',help='Private directory outside the skill')
    sub=p.add_subparsers(dest='command',required=True)
    x=sub.add_parser('init');x.add_argument('--owner',required=True);x.add_argument('--reviewers',required=True);x.add_argument('--mode',choices=['production','test'],default='production')
    sub.add_parser('configure');sub.add_parser('status')
    x=sub.add_parser('observe');x.add_argument('case')
    x=sub.add_parser('propose');x.add_argument('proposal')
    x=sub.add_parser('accept');x.add_argument('correction');x.add_argument('attestation')
    x=sub.add_parser('revoke');x.add_argument('review');x.add_argument('--actor',required=True);x.add_argument('--reason',required=True)
    x=sub.add_parser('query');x.add_argument('--family-kind',type=int,required=True);x.add_argument('--position',type=int,required=True);x.add_argument('--tags',nargs='*',default=[]);x.add_argument('--identity');x.add_argument('--limit',type=int,default=5)
    x=sub.add_parser('ingest-report');x.add_argument('--plan',required=True);x.add_argument('--inventory',action='append',required=True);x.add_argument('--actor',default='agent:unverified');x.add_argument('--synthetic',action='store_true')
    a=p.parse_args();root=resolve_root(a.root)
    if root is None:
        require(a.command=='status','Private memory is not configured; initialize an explicit external root')
        result={'status':'disabled','reason':'No private configuration, or GLYPHS_PANOSE_MEMORY=off'}
    elif a.command=='init':result=init(root,a.owner,read(a.reviewers),a.mode)
    elif a.command=='configure':result=configure(root)
    elif a.command=='ingest-report':result=ingest_report(root,a.plan,a.inventory,a.actor,a.synthetic)
    else:
        m=Memory(root)
        if a.command=='status':result=m.stats()
        elif a.command=='observe':result={'observation_id':m.observe(read(a.case))}
        elif a.command=='propose':result={'correction_id':m.propose(**read(a.proposal))}
        elif a.command=='accept':result={'review_id':m.accept(a.correction,a.attestation)}
        elif a.command=='revoke':result={'revocation_id':m.revoke(a.review,a.actor,a.reason)}
        else:result=m.query(a.family_kind,a.position,a.tags,read(a.identity) if a.identity else None,a.limit)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,sqlite3.Error) as e:sys.exit('Memory error: '+str(e))
