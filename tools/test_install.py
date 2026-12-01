"""Installer QA in disposable directories; no real client installations changed."""
import copy
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import install as setup

class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name).resolve();self.root=self.base/'repo';self.home=self.base/'user'
        self.skill=self.root/'skills/glyphs-panose';self.skill.mkdir(parents=True)
        (self.skill/'SKILL.md').write_text('---\nname: glyphs-panose\ndescription: Fixture\n---\nQA fixture')
        (self.skill/'scripts').mkdir();(self.skill/'scripts/probe.py').write_text('print("fixture")\n')
        manifest={'version':'test.1','files':['SKILL.md','distribution.json','scripts/probe.py']}
        (self.skill/'distribution.json').write_text(json.dumps(manifest))
        self.item={'name':'glyphs-panose','path':'skills/glyphs-panose','skill_build':'test.1',
                   'file_hashes':{n:setup.digest((self.skill/n).read_bytes()) for n in manifest['files']}}
        self.catalog={'skills':[self.item]};self.save_catalog()
    def save_catalog(self):(self.root/'catalog.json').write_text(json.dumps(self.catalog))
    def put(self,**kwargs):
        return setup.install(self.root,'glyphs-panose',kwargs.pop('agent','codex'),home=self.home,environ={},**kwargs)
    def target(self):return self.home/'.codex/skills/glyphs-panose'
    def app_cli(self,version='4.1.1'):
        app=self.base/'Glyphs Fixture.app';(app/'Contents').mkdir(parents=True,exist_ok=True)
        with (app/'Contents/Info.plist').open('wb') as f:plistlib.dump({'CFBundleIdentifier':'com.GeorgSeifert.Glyphs4','CFBundleShortVersionString':version},f)
        cli=self.base/'glyphs';cli.write_text('#!/bin/sh\nexit 0\n');cli.chmod(0o700)
        return app,cli
    def doctor(self,runner=None,version='4.1.1'):
        app,cli=self.app_cli(version)
        return setup.doctor(app,cli,self.home,'Darwin',runner or (lambda args:(0,'0.7.0','') if args[-1]=='--version' else (0,'VTF_ENGINE_PROBE={"version":"4.1.1","serialization_api":true}','')))
    def test_codex_install_exact_files(self):
        r=self.put();self.assertEqual(r['status'],'installed')
        self.assertEqual(set(setup.existing_hashes(self.target())),set(self.item['file_hashes']))
        self.assertEqual(setup.existing_hashes(self.target()),self.item['file_hashes'])
    def test_claude_destination_independent_of_codex(self):
        r=self.put(agent='claude');self.assertEqual(Path(r['destination']),self.home/'.claude/skills/glyphs-panose')
        self.assertFalse(self.target().exists())
    def test_codex_home_override(self):
        p=setup.destination('codex','glyphs-panose',home=self.home,environ={'CODEX_HOME':str(self.base/'custom')})
        self.assertEqual(p,self.base/'custom/skills/glyphs-panose')
    def test_generic_requires_known_host_directory(self):
        with self.assertRaises(ValueError):self.put(agent='generic')
        r=self.put(agent='generic',skills_dir=self.home/'supported-host/skills')
        self.assertTrue(Path(r['entrypoint']).exists())
    def test_idempotent_repeat_preserves_installation(self):
        self.put();before=self.target().stat().st_ino
        r=self.put();self.assertEqual(r['status'],'already_installed');self.assertEqual(self.target().stat().st_ino,before)
        self.assertFalse((self.home/'.local').exists())
    def test_different_copy_preserved_without_upgrade(self):
        self.put();p=self.target()/'SKILL.md';p.write_text('local customization')
        with self.assertRaises(ValueError):self.put()
        self.assertEqual(p.read_text(),'local customization')
    def test_upgrade_preserves_old_copy_outside_discovery(self):
        self.put();old=self.target()/'private-note.txt';old.write_text('private local annotation')
        r=self.put(upgrade=True);backup=Path(r['backup'])
        self.assertEqual(r['status'],'updated');self.assertEqual((backup/'private-note.txt').read_text(),'private local annotation')
        self.assertFalse((self.target()/'private-note.txt').exists());self.assertNotIn(self.target().parent,backup.parents)
        self.assertEqual(setup.existing_hashes(self.target()),self.item['file_hashes'])
    def test_source_hash_mismatch_fails_before_install(self):
        (self.skill/'SKILL.md').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):self.put()
        self.assertFalse(self.target().exists())
    def test_unlisted_source_secret_is_not_copied(self):
        (self.skill/'private.json').write_text('{"secret":"fixture"}')
        self.put();self.assertFalse((self.target()/'private.json').exists())
    def test_manifest_catalog_mismatch_rejected(self):
        self.item['file_hashes'].pop('scripts/probe.py');self.save_catalog()
        with self.assertRaises(ValueError):self.put()
    def test_catalog_path_escape_rejected(self):
        self.item['path']='../elsewhere';self.save_catalog()
        with self.assertRaises(ValueError):self.put()
    def test_invalid_skill_name_rejected(self):
        for name in ('../escape','A','a/b',''):
            with self.subTest(name=name),self.assertRaises(ValueError):setup.payload(self.root,name)
    def test_source_file_symlink_rejected(self):
        p=self.skill/'SKILL.md';raw=p.read_bytes();p.unlink();other=self.base/'outside.md';other.write_bytes(raw);p.symlink_to(other)
        with self.assertRaises(ValueError):self.put()
    def test_destination_symlink_rejected(self):
        self.target().parent.mkdir(parents=True);self.target().symlink_to(self.skill,target_is_directory=True)
        with self.assertRaises(ValueError):self.put(upgrade=True)
    def test_existing_linked_file_is_preserved(self):
        self.put();(self.target()/'external').symlink_to(self.root/'catalog.json')
        with self.assertRaises(ValueError):self.put(upgrade=True)
        self.assertTrue((self.target()/'external').is_symlink())
    def test_install_inside_checkout_rejected(self):
        with self.assertRaises(ValueError):self.put(skills_dir=self.root/'installations')
    def test_install_inside_font_source_rejected(self):
        with self.assertRaises(ValueError):self.put(skills_dir=self.base/'Font.glyphspackage/skills')
    def test_bad_backup_location_preserves_existing(self):
        self.put();(self.target()/'SKILL.md').write_text('custom')
        for location in (self.root/'backups',self.target()/'backups',self.target().parent/'backups'):
            with self.subTest(location=location),self.assertRaises(ValueError):self.put(upgrade=True,backup_dir=location)
        self.assertEqual((self.target()/'SKILL.md').read_text(),'custom')
    def test_failed_activation_restores_previous_copy(self):
        self.put();(self.target()/'SKILL.md').write_text('custom');original=Path.rename
        def fail_stage(path,target):
            if path.name.startswith('.glyphs-panose-install-'):raise OSError('simulated activation failure')
            return original(path,target)
        with patch.object(Path,'rename',fail_stage),self.assertRaises(OSError):self.put(upgrade=True)
        self.assertEqual((self.target()/'SKILL.md').read_text(),'custom')
    def test_other_client_and_memory_remain_untouched(self):
        memory=self.home/'private-memory';memory.mkdir(parents=True);p=memory/'ledger.sqlite3';p.write_bytes(b'private fixture')
        self.put(agent='claude');self.put()
        self.assertEqual(p.read_bytes(),b'private fixture');self.assertTrue((self.home/'.claude/skills/glyphs-panose/SKILL.md').exists())
    def test_existing_receipt_fails_before_installing(self):
        receipt=self.base/'receipt.json';receipt.write_text('preserve')
        r=subprocess.run([sys.executable,str(setup.ROOT/'tools/install.py'),'--root',str(self.root),'--agent','generic','--skills-dir',str(self.home/'skills'),'--receipt',str(receipt)],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertEqual(receipt.read_text(),'preserve');self.assertFalse((self.home/'skills').exists())
    def test_doctor_blocks_non_mac_without_executing_tools(self):
        r=setup.doctor(system='Linux',runner=lambda args:self.fail('unexpected execution'))
        self.assertFalse(r['ready']);self.assertIn('Mac',r['blockers'][0])
    def test_doctor_missing_cli(self):
        app,_=self.app_cli();r=setup.doctor(app,self.base/'missing',self.home,'Darwin',lambda args:self.fail('unexpected execution'))
        self.assertFalse(r['ready']);self.assertIn('glyphs-cli executable missing',r['blockers'])
    def test_doctor_missing_app(self):
        _,cli=self.app_cli();r=setup.doctor(self.base/'missing.app',cli,self.home,'Darwin',lambda args:self.fail('unexpected execution'))
        self.assertFalse(r['ready'])
    def test_doctor_checks_engine_without_fonts_or_plugins(self):
        commands=[]
        def runner(args):
            commands.append(args)
            return (0,'0.7.0','') if args[-1]=='--version' else (0,'VTF_ENGINE_PROBE={"version":"4.1.1","serialization_api":true}','')
        r=self.doctor(runner);self.assertTrue(r['ready']);self.assertTrue(r['tested_version_match'])
        self.assertEqual(commands[1][commands[1].index('--plugins')+1],'')
        self.assertFalse(set(commands[1])&{'-i','--input','export'})
    def test_doctor_engine_failure_never_reports_ready(self):
        r=self.doctor(lambda args:(0,'0.7.0','') if args[-1]=='--version' else (1,'','missing native Python framework'))
        self.assertFalse(r['ready']);self.assertIn('framework',r['blockers'][0])
    def test_doctor_requires_serialization_api(self):
        r=self.doctor(lambda args:(0,'0.7.0','') if args[-1]=='--version' else (0,'VTF_ENGINE_PROBE={"version":"4.1.1","serialization_api":false}',''))
        self.assertFalse(r['ready'])
    def test_other_version_is_not_labeled_tested(self):
        r=self.doctor(version='4.2');self.assertTrue(r['ready']);self.assertFalse(r['tested_version_match'])

if __name__=='__main__':unittest.main()
