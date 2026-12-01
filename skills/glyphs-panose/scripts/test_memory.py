"""Adversarial memory QA with simulated reviewers. No optical accuracy claim."""
import copy
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import memory
from package_skill import package
import test_report_html

BASE=[2,11,6,3,3,5,3,2,3,4]
REGISTRY={'test:human':{'kind':'human','provenance':'Synthetic QA owner'},
          'test:independent':{'kind':'independent','provenance':'Simulated second reviewer'},
          'test:agent':{'kind':'independent','provenance':'Only used to test self-review rejection'}}

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.root=self.base/'private'
        memory.init(self.root,'test:human',REGISTRY,'test');self.m=memory.Memory(self.root)
        self.proof=self.base/'proof.svg'
        self.proof.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0L40 0L40 70Z"/></svg>')
        self.case={'source_sha256':'a'*64,'family_label':'Synthetic QA fixture',
          'sample':{'scope_id':'instance:0','axes':[400,100]},'values':BASE[:],
          'actor':'test:agent','tags':['serif:bracketed','anatomy:h-foot'],
          'synthetic':True,'evidence':memory.file_evidence([self.proof])}
        self.obs=self.m.observe(self.case)

    def proposal(self,changes=None,obs=None,actor='test:agent'):
        changes=changes or {'2':4}
        return self.m.propose(obs or self.obs,changes,{k:'Synthetic reviewed feature at '+k for k in changes},actor,memory.file_evidence([self.proof]))

    def attestation(self,correction,**overrides):
        c=self.m.find(correction,'correction');o=self.m.find(c['observation_id'],'observation')
        a={'schema':'glyphs-panose-attestation/1','mode':'test','correction_id':correction,
           'decision':'accept','reviewer_id':'test:human','basis':'human_visual_review',
           'positions':sorted(c['changes']),'source_ref':'qa://simulated-review/'+correction,
           'observed_features':'Synthetic fixture: test the state machine, not real optical judgment.',
           'evidence_sha256':sorted({x['sha256'] for x in c['evidence']+o['evidence']})}
        a.update(overrides);p=self.base/(memory.digest(a)+'.json');p.write_text(json.dumps(a));return p

    def verify(self,correction=None,**overrides):
        correction=correction or self.proposal()
        return self.m.accept(correction,self.attestation(correction,**overrides))

    def query(self,**kwargs):
        return self.m.query(kwargs.pop('family_kind',2),kwargs.pop('position',2),kwargs.pop('tags',['serif:bracketed']),**kwargs)

    def test_observations_and_proposals_are_never_references(self):
        self.assertEqual(self.query()['references'],[])
        self.proposal();self.assertEqual(self.query()['references'],[])

    def test_repetition_does_not_promote_or_change_ranking(self):
        for _ in range(100):self.assertEqual(self.m.observe(self.case),self.obs)
        self.assertEqual(self.m.stats()['observations'],1)
        for i in range(12):
            c=copy.deepcopy(self.case);c['context']={'run':i,'confidence':1.0,'published_panose_agrees':True};self.m.observe(c)
        self.assertEqual(self.query()['references'],[])
        self.verify();before=self.query()['references']
        for i in range(12,24):
            c=copy.deepcopy(self.case);c['context']={'run':i};self.m.observe(c)
        self.assertEqual(self.query()['references'],before)
        self.assertNotIn('confidence',before[0])

    def test_observation_cannot_self_certify(self):
        for field in ('verified','trusted','reviewer_id'):
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.m.observe(dict(self.case,**{field:True}))

    def test_only_reviewed_field_is_recalled(self):
        self.verify();self.assertEqual(self.query()['references'][0]['value'],4)
        for p in (1,3,4,5,6,7,8,9,10):self.assertEqual(self.query(position=p)['references'],[])

    def test_same_value_can_be_explicitly_verified(self):
        self.verify(self.proposal({'2':11}));self.assertEqual(self.query()['references'][0]['value'],11)

    def test_unknown_reviewer_rejected(self):
        c=self.proposal()
        with self.assertRaisesRegex(ValueError,'trusted registry'):self.verify(c,reviewer_id='unregistered')
        self.assertEqual(self.query()['references'],[])

    def test_self_review_rejected(self):
        c=self.proposal()
        with self.assertRaisesRegex(ValueError,'own correction'):
            self.verify(c,reviewer_id='test:agent',basis='independent_visual_review')

    def test_independent_reviewer_allowed_with_provenance(self):
        self.verify(reviewer_id='test:independent',basis='independent_visual_review')
        self.assertEqual(self.query()['references'][0]['value'],4)

    def test_metadata_software_and_self_confidence_not_review(self):
        c=self.proposal()
        for basis in ('metadata_agreement','unit_tests','confidence','repetition','human_visual_review '):
            with self.subTest(basis=basis),self.assertRaises(ValueError):self.verify(c,basis=basis)
        self.assertEqual(self.m.stats()['reviews'],0)

    def test_review_bound_to_exact_proposal(self):
        c=self.proposal();other=self.proposal({'2':10})
        with self.assertRaises(ValueError):self.m.accept(other,self.attestation(c))
        self.assertEqual(self.m.stats()['reviews'],0)

    def test_review_bound_to_all_evidence_and_positions(self):
        c=self.proposal({'2':4,'3':5})
        for kw in ({'evidence_sha256':[]},{'evidence_sha256':['b'*64]}, {'positions':['2']}, {'positions':['2','3','3']}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.verify(c,**kw)
        self.assertEqual(self.m.stats()['reviews'],0)

    def test_review_requires_external_reference_and_observation(self):
        c=self.proposal()
        for kw in ({'source_ref':''},{'source_ref':'memory://self'},{'observed_features':' '}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.verify(c,**kw)

    def test_review_is_idempotent(self):
        c=self.proposal();r=self.verify(c)
        self.assertEqual(r,self.verify(c));self.assertEqual(self.m.stats()['reviews'],1)

    def test_conflict_quarantined_without_voting(self):
        self.verify(self.proposal({'2':4}));self.verify(self.proposal({'2':10}))
        for i in range(10):self.verify(self.proposal({'2':4}),source_ref='qa://repeat/'+str(i))
        self.assertEqual(self.query()['references'],[])
        self.assertEqual(len(self.query()['excluded_conflicts']),1)
        self.assertEqual(self.query(position=3)['references'],[])

    def test_revocation_removes_reference_and_keeps_history(self):
        review=self.verify();count=self.m.stats()['events'];self.m.revoke(review,'test:human','Withdraw synthetic review')
        self.assertEqual(self.query()['references'],[]);self.assertEqual(self.m.stats()['events'],count+1)
        self.assertEqual(self.m.stats()['reviews'],1)
        self.assertEqual(self.verify(),review) # Replaying the same attestation cannot undo revocation.
        self.assertEqual(self.query()['references'],[])

    def test_revoking_conflicting_review_restores_other(self):
        self.verify(self.proposal({'2':4}));r=self.verify(self.proposal({'2':10}))
        self.m.revoke(r,'test:human','Synthetic wrong alternative withdrawn')
        self.assertEqual(self.query()['references'][0]['value'],4)
        self.assertEqual(self.m.stats()['conflicting_cases'],0)

    def test_unauthorized_revocation_rejected(self):
        r=self.verify()
        with self.assertRaises(ValueError):self.m.revoke(r,'random','reason')
        self.assertEqual(self.query()['references'][0]['value'],4)

    def test_family_schemas_do_not_mix(self):
        self.verify()
        for family in (3,4,5):self.assertEqual(self.query(family_kind=family)['references'],[])
        with self.assertRaises(ValueError):self.query(family_kind=True)

    def test_family_change_requires_all_ten_fields(self):
        with self.assertRaises(ValueError):self.proposal({'1':3})
        values=[3,5,4,2,4,2,2,2,2,4]
        self.verify(self.proposal({str(i):v for i,v in enumerate(values,1)}))
        self.assertEqual(self.query(family_kind=3)['references'][0]['value'],5)
        self.assertEqual(self.query()['references'],[])

    def test_cross_field_inconsistency_is_quarantined(self):
        with self.assertRaises(ValueError):self.proposal({'5':2})
        self.assertEqual(self.m.stats()['proposed_corrections'],0)

    def test_handwritten_decorative_and_symbol_references(self):
        for values in ([3,5,4,2,4,2,2,2,2,4],[4,5,6,3,2,13,2,2,5,4],[5,6,1,3,1,0,0,0,0,0]):
            case=copy.deepcopy(self.case);case['values']=values;case['sample']['scope_id']='schema:'+str(values[0])
            obs=self.m.observe(case);self.verify(self.proposal({'2':values[1]},obs=obs))
            self.assertEqual(self.query(family_kind=values[0])['references'][0]['value'],values[1])

    def test_valid_corrections_can_have_invalid_merge(self):
        # Base has unknown variation; each review is valid, their union is not.
        c=copy.deepcopy(self.case);c['values'][5]=0;o=self.m.observe(c)
        self.verify(self.proposal({'5':2},obs=o));self.verify(self.proposal({'6':5},obs=o))
        self.assertEqual(self.query(position=5)['references'],[])
        self.assertEqual(self.m.stats()['conflicting_cases'],1)

    def test_zero_is_abstention_not_positive_example(self):
        self.verify(self.proposal({'2':0}));self.assertEqual(self.query()['references'],[])

    def test_exact_identity_includes_source_and_axes(self):
        self.verify();identity={k:self.case[k] for k in ('source_sha256','sample')}
        self.assertEqual(self.query(tags=[],identity=identity)['references'][0]['match'],'exact')
        changed=copy.deepcopy(identity);changed['source_sha256']='b'*64
        self.assertEqual(self.query(tags=[],identity=changed)['references'],[])
        changed=copy.deepcopy(identity);changed['sample']['axes']=[700,100]
        self.assertEqual(self.query(tags=[],identity=changed)['references'],[])
        contextual=self.query(identity=changed)['references'][0]
        self.assertEqual(contextual['match'],'contextual')
        self.assertIn('never copy',contextual['use'])

    def test_no_anatomical_match_returns_no_reference(self):
        self.verify();self.assertEqual(self.query(tags=['unrelated'])['references'],[])

    def test_invalid_values_rejected(self):
        for values in ([2]*9,[True]+BASE[1:],[2,99]+BASE[2:],[2,11,float('nan')]+BASE[3:]):
            with self.subTest(values=values),self.assertRaises(ValueError):self.m.observe(dict(self.case,values=values))
        with self.assertRaises(ValueError):self.proposal({'2':True})

    def test_evidence_hash_mismatch_rejected(self):
        c=copy.deepcopy(self.case);c['evidence'][0]['sha256']='b'*64
        with self.assertRaises(ValueError):self.m.observe(c)

    def test_source_evidence_snapshot_survives_original_edit(self):
        self.verify();self.proof.write_text('later local edit')
        self.assertEqual(self.query()['references'][0]['value'],4)

    def test_stored_evidence_tampering_fails_closed(self):
        self.verify();p=next((self.root/'evidence').glob('*.svg'));p.write_text('corrupted')
        with self.assertRaisesRegex(ValueError,'Evidence changed'):self.query()

    def test_ledger_tampering_fails_closed(self):
        self.verify()
        with sqlite3.connect(self.root/'memory.sqlite3') as db:db.execute("UPDATE events SET data='{}' WHERE seq=1")
        with self.assertRaisesRegex(ValueError,'integrity'):self.query()

    def test_policy_tampering_fails_closed(self):
        policy=memory.read(self.root/'policy.json');policy['owner']='intruder'
        (self.root/'policy.json').write_text(json.dumps(policy))
        with self.assertRaises(ValueError):memory.Memory(self.root).stats()

    def test_persistence_in_new_process(self):
        self.verify()
        out=subprocess.check_output([sys.executable,str(memory.SKILL/'scripts/memory.py'),'--root',str(self.root),'query','--family-kind','2','--position','2','--tags','serif:bracketed'])
        self.assertEqual(json.loads(out)['references'][0]['value'],4)

    def test_test_data_and_attestation_cannot_enter_production(self):
        prod=self.base/'production';memory.init(prod,'test:human',REGISTRY)
        m=memory.Memory(prod)
        with self.assertRaises(ValueError):m.observe(self.case)
        case=dict(self.case,synthetic=False);o=m.observe(case)
        c=m.propose(o,{'2':4},{'2':'Not a real optical claim'},'test:agent',case['evidence'])
        a=json.loads(self.attestation(self.proposal()).read_text());a['correction_id']=c
        path=self.base/'wrong-mode.json';path.write_text(json.dumps(a))
        with self.assertRaisesRegex(ValueError,'cannot mix'):m.accept(c,path)

    def test_private_modes_and_no_font_copy(self):
        self.assertEqual(self.root.stat().st_mode & 0o777,0o700)
        for p in [self.root/'policy.json',self.root/'memory.sqlite3',*list((self.root/'evidence').iterdir())]:
            self.assertEqual(p.stat().st_mode & 0o777,0o600)
        font=self.base/'source.ttf';font.write_bytes(b'font sentinel')
        with self.assertRaises(ValueError):self.m.evidence(memory.file_evidence([font]))
        self.assertEqual(font.read_bytes(),b'font sentinel')

    def test_private_root_cannot_be_skill_font_or_symlink(self):
        for root in (memory.SKILL/'private',memory.SKILL.parent,self.base/'A.glyphspackage'/'memory'):
            with self.subTest(root=root),self.assertRaises(ValueError):memory.external(root)
        link=self.base/'link';link.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):memory.external(link)

    def test_external_configuration_and_off_switch(self):
        with patch.object(memory,'CONFIG',self.base/'config'/'memory.json'),patch.dict(os.environ,{},clear=True):
            self.assertIsNone(memory.resolve_root())
            memory.configure(self.root);self.assertEqual(memory.resolve_root(),self.root.resolve())
            with patch.dict(os.environ,{'GLYPHS_PANOSE_MEMORY':'off'}):self.assertIsNone(memory.resolve_root())

    def test_report_cli_records_unverified_and_does_not_mutate_source(self):
        fixture=test_report_html.ReportTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        plan=self.base/'plan.json';inv=self.base/'inventory.json';out=self.base/'report.html'
        plan.write_text(json.dumps(fixture.plan));inv.write_text(json.dumps(fixture.inv))
        old=fixture.source.read_bytes()
        command=[sys.executable,str(memory.SKILL/'scripts/report_html.py'),'--plan',str(plan),'--inventory',str(inv),'--out',str(out),'--memory-root',str(self.root),'--synthetic']
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['memory']['verified_by_this_run'],0)
        self.assertEqual(self.m.stats()['observations'],2)
        self.assertEqual(self.m.stats()['reviews'],0)
        self.assertEqual(fixture.source.read_bytes(),old)
        self.assertEqual(out.read_text(),fixture.build()) # HTML template is unchanged.
        # Same inputs are idempotent on a different report path.
        command[command.index(str(out))]=str(self.base/'report2.html')
        self.assertEqual(subprocess.run(command,capture_output=True).returncode,0)
        self.assertEqual(self.m.stats()['observations'],2)

    def test_report_memory_failure_preserves_html_and_is_reported(self):
        fixture=test_report_html.ReportTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        plan=self.base/'p.json';inv=self.base/'i.json';out=self.base/'r.html'
        plan.write_text(json.dumps(fixture.plan));inv.write_text(json.dumps(fixture.inv))
        command=[sys.executable,str(memory.SKILL/'scripts/report_html.py'),'--plan',str(plan),'--inventory',str(inv),'--out',str(out),'--memory-root',str(self.base/'missing')]
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stderr);self.assertTrue(out.exists())
        self.assertEqual(json.loads(result.stdout)['memory']['status'],'failed')
        command[command.index(str(out))]=str(self.base/'disabled.html');command+=['--no-memory']
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['memory']['status'],'disabled')

    def test_zip_allowlist_excludes_private_data_and_is_reproducible(self):
        root=self.base/'public';shutil.copytree(memory.SKILL,root,ignore=shutil.ignore_patterns('__pycache__'))
        sentinel=os.urandom(24).hex().encode()
        (root/'private').mkdir();(root/'private'/'secret.txt').write_bytes(sentinel)
        (root/'rogue.sqlite3').write_bytes(sentinel)
        one=self.base/'one.zip';two=self.base/'two.zip'
        a=package(root,one);b=package(root,two);self.assertEqual(a['sha256'],b['sha256'])
        with zipfile.ZipFile(one) as z:
            self.assertTrue(all(sentinel not in z.read(n) for n in z.namelist()))
            self.assertFalse(any('sqlite' in n or '/private/' in n for n in z.namelist()))
        with self.assertRaises(ValueError):package(root,one)

    def test_zip_rejects_symlink_and_private_allowlist_injection(self):
        root=self.base/'public';shutil.copytree(memory.SKILL,root,ignore=shutil.ignore_patterns('__pycache__'))
        p=root/'references'/'private-memory.md';p.unlink();p.symlink_to(self.proof)
        with self.assertRaises(ValueError):package(root,self.base/'bad.zip')
        p.unlink();p.write_text('public instructions')
        manifest=memory.read(root/'distribution.json');manifest['files']+=['private/data.json']
        (root/'distribution.json').write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):package(root,self.base/'bad2.zip')

if __name__=='__main__':unittest.main()
