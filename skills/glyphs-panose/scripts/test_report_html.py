"""Focused report regression: no optical oracle or production font changes."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from report_html import build_report, file_hash, proof_svg


class Page(HTMLParser):
    def __init__(self, value):
        super().__init__()
        self.tags = []
        self.feed(value)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root/'Fixture.glyphs'
        self.source.write_text('standalone report unit fixture')
        owner = {'target':'instance:0','name':'Regular','parameters':[], 'type':0,'active':True,'axes':[]}
        self.record = {'advance':500,'bounds':[0,0,400,700],
                       'elements':[[0,[[0,0]]],[1,[[400,0]]],[1,[[400,700]]],[1,[[0,700]]],[3,[]]],
                       'svg_d':'<script>unsafe()</script>', 'proof':'https://example.invalid/a.svg'}
        self.inv = {'schema':'glyphs-panose-inspection/1','source':str(self.source),
                    'source_sha256':file_hash(self.source),'family':'Test family',
                    'upm':1000,'owners':[owner], 'protected_sha256':'test-protected',
                    'samples':[{'sample':'instance:0','glyphs':{'H':copy.deepcopy(self.record)}}]}
        self.plan = {'schema':'glyphs-panose-plan/1',**{k:self.inv[k] for k in ('source','source_sha256','family')},
                     'changes':[{'target':'instance:0','expected_owner':copy.deepcopy(owner)}]}
        self.set_values([2,11,6,3,2,2,2,2,3,4])

    def set_values(self, values):
        self.plan['changes'][0].update(values=values, decisions=[
            {'position':i,'value':v,'basis':'unknown' if v == 0 else 'no-fit' if v == 1 else 'visual',
             'evidence':{'observed':'QA fixture'},'explanation':'Observed fixture contours.',
             'rule':'Test schema, not an optical judgment.',
             'visuals':[{'sample':'instance:0','glyphs':['H'],'caption':'Test contour'}]}
            for i,v in enumerate(values,1)])

    def build(self, **kw):
        return build_report(self.plan, [self.inv], **kw)

    def test_ten_fields_and_native_svg(self):
        report = self.build()
        page = Page(report)
        self.assertEqual(sum(t == 'article' for t,a in page.tags),10)
        self.assertEqual(sum(t == 'svg' for t,a in page.tags),10)
        self.assertIn('Propuesta · sin aplicar', report)
        self.assertNotIn('unsafe()', report)
        self.assertNotIn('example.invalid', report)
        self.assertFalse(any(t in ('script','link','iframe','img') for t,a in page.tags))
        for t, attrs in page.tags:
            self.assertFalse(any(k in ('src','href') and not v.startswith('#') for k,v in attrs.items()))

    def test_field_names_for_four_families(self):
        for values, expected in [([2,11,6,3,2,2,2,2,3,4],'Serif Style'),
                                 ([3,5,4,2,4,2,2,2,2,4],'Tool kind'),
                                 ([4,5,6,3,2,13,2,2,5,4],'Class'),
                                 ([5,6,1,3,1,0,0,0,0,0],'Aspect ratio of character 94')]:
            with self.subTest(family=values[0]):
                self.set_values(values)
                self.assertIn(expected, self.build())

    def test_unclassified_family(self):
        self.set_values([0]*10)
        self.assertIn('Campo sin clasificación', self.build())

    def test_unknown_has_explicit_gap(self):
        d = self.plan['changes'][0]['decisions'][2]
        self.plan['changes'][0]['values'][2] = d['value'] = 0
        d.update(basis='unknown', visuals=[], visual_gap='No control glyph available.')
        self.assertIn('Prueba visual incompleta', self.build())
        self.assertIn('1 campos con prueba incompleta', self.build())

    def test_missing_images_are_not_silently_substituted(self):
        d = self.plan['changes'][0]['decisions'][0]
        d['visuals'] = []
        with self.assertRaisesRegex(ValueError,'Missing visuals'):
            self.build()
        d['visuals'] = [{'sample':'instance:0','glyphs':['absent'],'caption':'x'}]
        with self.assertRaisesRegex(ValueError,'not captured'):
            self.build()

    def test_captured_missing_glyph(self):
        self.inv['samples'][0]['glyphs']['H'] = {'missing':True}
        with self.assertRaisesRegex(ValueError,'Empty proof'):
            self.build()
        for d in self.plan['changes'][0]['decisions']:
            d['visual_gap'] = 'Control missing.'
        self.assertIn('Glifo ausente', self.build())

    def test_partial_missing_control_requires_gap(self):
        self.inv['samples'][0]['glyphs']['Aring'] = {'missing':True}
        self.plan['changes'][0]['decisions'][9]['visuals'][0]['glyphs'].append('Aring')
        with self.assertRaisesRegex(ValueError,'Missing glyph'):
            self.build()
        self.plan['changes'][0]['decisions'][9]['visual_gap'] = 'No accented control.'
        self.assertIn('1 campos con prueba incompleta', self.build())

    def test_multiple_styles_keep_twenty_decisions(self):
        owner = copy.deepcopy(self.inv['owners'][0]); owner.update(target='instance:1', name='Bold')
        self.inv['owners'].append(owner)
        sample = copy.deepcopy(self.inv['samples'][0]); sample['sample'] = 'instance:1'
        self.inv['samples'].append(sample)
        change = copy.deepcopy(self.plan['changes'][0]); change.update(target='instance:1',expected_owner=owner)
        for d in change['decisions']:
            d['visuals'][0]['sample'] = 'instance:1'
        self.plan['changes'].append(change)
        page = Page(self.build())
        self.assertEqual(sum(t == 'article' for t,a in page.tags),20)
        ids = [a['id'] for t,a in page.tags if 'id' in a]
        self.assertEqual(len(ids),len(set(ids)))

    def test_inherited_variable_needs_origin_evidence(self):
        owner = {'target':'font','name':'Test family','parameters':[]}
        self.inv['owners'].append(owner)
        self.inv['owners'][0]['type'] = 1
        change = self.plan['changes'][0]; change.update(target='font',expected_owner=owner)
        self.inv['samples'][0]['sample'] = 'master:SECOND'
        for d in change['decisions']:
            d['visuals'][0]['sample'] = 'master:SECOND'
        with self.assertRaisesRegex(ValueError,'variable origin'):
            self.build()
        self.plan['variable_defaults'] = {'instance:0':{'sample':'master:SECOND','default_axes':{'wght':800},'basis':'Confirmed origin'}}
        self.assertIn('Hereda instance:0',self.build())

    def test_annotation_outside_glyph_is_rejected(self):
        v = self.plan['changes'][0]['decisions'][0]['visuals'][0]
        v['lines'] = [{'glyph':'H','from':[0,0],'to':[1e6,0],'label':'Wrong cota'}]
        with self.assertRaisesRegex(ValueError,'Annotation outside'):
            self.build()

    def test_empty_space_preserves_advance(self):
        self.inv['samples'][0]['glyphs']['H'] = {'advance':250,'elements':[],'bounds':[0,0,0,0]}
        for d in self.plan['changes'][0]['decisions']:
            d['visual_gap'] = 'No ink.'
        self.assertIn('Sin contorno · avance 250', self.build())

    def test_stale_source_rejected(self):
        self.source.write_text('changed')
        with self.assertRaisesRegex(ValueError,'Source changed'):
            self.build()

    def test_wrong_inventory_or_owner(self):
        self.inv['source_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError,'mismatch'):
            self.build()
        self.inv['source_sha256'] = self.plan['source_sha256']
        self.plan['changes'][0]['expected_owner']['name'] = 'Another owner'
        with self.assertRaisesRegex(ValueError,'owner descriptor'):
            self.build()

    def test_wrong_visual_style(self):
        self.inv['samples'].append({'sample':'instance:1','glyphs':{'H':self.record}})
        self.plan['changes'][0]['decisions'][0]['visuals'][0]['sample'] = 'instance:1'
        with self.assertRaisesRegex(ValueError,'another style'):
            self.build()

    def test_variable_uses_documented_origin(self):
        self.inv['owners'][0]['type'] = 1
        change = self.plan['changes'][0]
        change['expected_owner']['type'] = 1
        self.inv['samples'][0]['sample'] = 'master:SECOND'
        change['variable_default_evidence'] = {'sample':'master:SECOND','default_axes':{'wght':800},'basis':'Second master is origin'}
        for d in change['decisions']:
            d['visuals'][0]['sample'] = 'master:SECOND'
        self.assertIn('Origen variable: wght 800', self.build())
        change['variable_default_evidence']['sample'] = 'master:FIRST'
        with self.assertRaisesRegex(ValueError,'origin'):
            self.build()

    def saved(self):
        candidate = self.root/'Saved.glyphs'
        candidate.write_text('persisted candidate fixture')
        receipt = {'schema':'glyphs-panose-receipt/1','source':str(self.source),
                   'source_sha256':self.plan['source_sha256'],'output':str(candidate),
                   'output_sha256':file_hash(candidate),'protected_sha256':self.inv['protected_sha256'],
                   'changes':[{'target':c['target'],'values':c['values']} for c in self.plan['changes']]}
        checked = copy.deepcopy(self.inv)
        checked.update(source=str(candidate),source_sha256=receipt['output_sha256'])
        checked['owners'][0]['parameters'] = [{'name':'panose','value':self.plan['changes'][0]['values'],'active':True}]
        return receipt, checked

    def test_verified_status_requires_receipt_and_fresh_inspection(self):
        receipt, checked = self.saved()
        self.assertIn('Configurado · relectura verificada', self.build(receipt=receipt,verified=checked))
        with self.assertRaisesRegex(ValueError,'both receipt'):
            self.build(receipt=receipt)
        checked['protected_sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError,'Protected'):
            self.build(receipt=receipt,verified=checked)

    def test_candidate_changed_after_inspection(self):
        receipt, checked = self.saved()
        Path(receipt['output']).write_text('changed later')
        with self.assertRaisesRegex(ValueError,'Candidate changed'):
            self.build(receipt=receipt,verified=checked)

    def test_persisted_value_mismatch(self):
        receipt, checked = self.saved()
        checked['owners'][0]['parameters'] = []
        with self.assertRaisesRegex(ValueError,'Persisted values'):
            self.build(receipt=receipt,verified=checked)

    def test_boolean_and_wrong_decision(self):
        for value in (True, 123):
            with self.subTest(value=value):
                self.plan['changes'][0]['decisions'][0]['value'] = value
                with self.assertRaisesRegex(ValueError,'Decision/value'):
                    self.build()

    def test_missing_explanation(self):
        self.plan['changes'][0]['decisions'][0]['explanation'] = ' '
        with self.assertRaisesRegex(ValueError,'explanation'):
            self.build()

    def test_text_escape(self):
        payload = '<script>alert("x")</script><img src=x onerror=alert(1)>'
        self.plan['changes'][0]['decisions'][0]['explanation'] = payload
        self.plan['changes'][0]['decisions'][0]['evidence'] = {'html':payload}
        page = Page(self.build(title=payload))
        self.assertFalse(any(t in ('script','img') for t,a in page.tags))

    def test_finite_bezier_only(self):
        for bad in (float('nan'), float('inf'), True, '<svg onload=x>'):
            with self.subTest(bad=bad):
                self.inv['samples'][0]['glyphs']['H']['elements'][0][1][0][0] = bad
                with self.assertRaises(ValueError):
                    self.build()

    def test_bezier_and_annotations_are_valid_xml(self):
        r = copy.deepcopy(self.record)
        r['elements'].insert(2,[2,[[400,200],[400,400],[400,700]]])
        v = {'sample':'instance:0','glyphs':['H'],'show_advances':True,
             'lines':[{'glyph':'H','from':[0,0],'to':[0,700],'label':'700 u'}]}
        svg, visible, labels = proof_svg(v, {'glyphs':{'H':r}}, 1000)
        root = ET.fromstring(svg)
        self.assertEqual(root.tag,'{http://www.w3.org/2000/svg}svg')
        self.assertEqual(visible,1)
        self.assertIn('700 u', labels)
        self.assertIn('500 u',svg)

    def test_package_hash_matches_native_contract(self):
        package = self.root/'test.glyphspackage'
        package.mkdir()
        (package/'a.txt').write_text('data')
        entries = [['a.txt',hashlib.sha256(b'data').hexdigest()]]
        expected = hashlib.sha256(json.dumps(entries,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        self.assertEqual(file_hash(package),expected)
        (package/'link').symlink_to(self.source)
        with self.assertRaisesRegex(ValueError,'Symlink'):
            file_hash(package)

    def test_cli_writes_new_standalone_file_and_refuses_overwrite(self):
        plan = self.root/'plan.json'; inv = self.root/'inventory.json'; out = self.root/'report.html'
        plan.write_text(json.dumps(self.plan)); inv.write_text(json.dumps(self.inv))
        cmd = [sys.executable,str(Path(__file__).with_name('report_html.py')),'--plan',str(plan),'--inventory',str(inv),'--out',str(out)]
        result = subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        before = out.read_bytes()
        result = subprocess.run(cmd,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(before,out.read_bytes())


if __name__ == '__main__':
    unittest.main()
