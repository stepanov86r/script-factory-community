import json
import tempfile
import unittest
from pathlib import Path
from factory.runner import execute, COMMANDS

class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def write(self,name,data):
        f=self.root/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(data,encoding='utf-8')
        return f
    def test_all_current_ids(self):
        self.assertEqual(len(COMMANDS),16)
        self.assertFalse(execute('NX01',{'path':str(self.root)})['ok'])
    def test_dry_run_and_no_overwrite(self):
        src=self.write('input.csv','name\nsame\nsame\n')
        out=self.root/'out.csv'
        a={'path':str(src),'output':str(out)}
        self.assertTrue(execute('BZ03',a)['ok'])
        self.assertFalse(out.exists())
        self.assertTrue(execute('BZ03',{**a,'apply':True})['ok'])
        saved=out.read_bytes()
        self.assertFalse(execute('BZ03',{**a,'apply':True})['ok'])
        self.assertEqual(saved,out.read_bytes())
        self.assertEqual(src.read_text(),'name\nsame\nsame\n')
    def test_unity_five_tools(self):
        self.write('Assets/one.txt','same')
        self.write('Assets/two.txt','same')
        self.write('Packages/manifest.json','{"dependencies":{}}')
        self.write('ProjectSettings/ProjectVersion.txt','m_EditorVersion: 6000.0.0f1\n')
        for ident in ('UN01','UN02','UN03','UN04','UN05'):
            self.assertTrue(execute(ident,{'path':str(self.root)})['ok'],ident)
        self.assertEqual(execute('UN04',{'path':str(self.root)})['data']['duplicate_groups'],1)
    def test_roblox_five_tools(self):
        self.write('src/Script.luau','print("demo")')
        self.write('src/Other.luau','print("demo")')
        self.write('default.project.json',json.dumps({'name':'test','tree':{'$path':'src'}}))
        for ident in ('RB01','RB02','RB03','RB04','RB05'):
            self.assertTrue(execute(ident,{'path':str(self.root)})['ok'],ident)
        self.assertEqual(execute('RB02',{'path':str(self.root)})['data']['missing_paths'],[])
    def test_reference_outside_project_is_not_followed(self):
        self.write('default.project.json',json.dumps({'name':'test','tree':{'$path':'../outside'}}))
        r=execute('RB02',{'path':str(self.root)})
        self.assertTrue(r['ok'])
        self.assertEqual(r['data']['missing_paths'],['../outside'])
    def test_secret_dir_skipped(self):
        self.write('private-key/hidden.lua','hidden')
        self.write('visible.lua','ok')
        r=execute('RB03',{'path':str(self.root)})
        self.assertEqual(r['data']['files'],1)
    def test_game_apply_refused(self):
        self.assertFalse(execute('RB01',{'path':str(self.root),'apply':True})['ok'])
    def test_csv_filter_and_validation(self):
        f=self.write('input.csv','name,quantity\napple,2\npear,3\n')
        out=self.root/'filter.csv'
        self.assertTrue(execute('BZ04',{'path':str(f),'column':'name','value':'pear','output':str(out),'apply':True})['ok'])
        self.assertIn('pear,3',out.read_text(encoding='utf-8-sig'))
        self.assertNotIn('apple',out.read_text(encoding='utf-8-sig'))
