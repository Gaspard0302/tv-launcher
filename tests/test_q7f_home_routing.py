"""Execute the routing recipe against disposable command/filesystem adapters."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'com.samsung.tv.bixby-promotion'
OLD = dict(main='vendor.original-main', home='vendor.original-home',
           startup='vendor.original-startup', unrelated='preserve-me')


class HomeRoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.backup = self.root/'backups/test-phase'
        self.backup.mkdir(parents=True)
        self.stage = self.root/'sdk'
        self.stage.mkdir()
        self.bin = self.root/'bin'
        self.bin.mkdir()
        self.state = self.root/'state.json'
        self.state.write_text(json.dumps(OLD))
        adapter = '''#!/usr/bin/env python3
import hashlib,json,os,sys
from pathlib import Path
name=Path(sys.argv[0]).name
args=sys.argv[1:]
p=Path(os.environ['ROUTING_TEST_STATE'])
s=json.loads(p.read_text())
if name=='id': print(0)
elif name=='sha256sum': print(hashlib.sha256(Path(args[0]).read_bytes()).hexdigest()+'  '+args[0])
elif name=='dotnet':
 if len(args)==3 and args[1]=='set-home': s['main']=args[2];p.write_text(json.dumps(s));print('set_home=0')
 else: print('home_result=0 home='+s['main'])
elif name=='vconftool':
 key=args[-1] if args[0]=='get' else args[-2]
 short='home' if key.endswith('/home_appid') else 'startup'
 if args[0]=='get': print(key+', value = '+s[short]+' (String)')
 else:
  if s.get('fail_once')==short:
   del s['fail_once'];p.write_text(json.dumps(s));sys.exit(39)
  s[short]=args[-1];p.write_text(json.dumps(s))
'''
        for name in ['id', 'sha256sum', 'dotnet', 'vconftool']:
            p=self.bin/name
            p.write_text(adapter)
            p.chmod(0o755)
        self.apps=self.root/'apps'
        entry=self.apps/TARGET/'bin/BixbyPromotion.dll'
        entry.parent.mkdir(parents=True)
        entry.write_bytes(b'test candidate')
        resource=self.apps/TARGET/'res/quiet-home'
        resource.mkdir(parents=True)
        (resource/'.q7f-owned').write_text('test-phase\n')
        (self.backup/'intended-entry.sha256').write_text(hashlib.sha256(entry.read_bytes()).hexdigest()+'\n')
        (self.backup/'state').write_text('installed-manual\n')
        (self.backup/'Probe.dll').write_bytes(b'test probe')
        (self.backup/'operation-and-sources-before.txt').write_text('home_result=0 home='+OLD['main']+'\n')
        for key,short in [('home_appid','home'),('startup_appid','startup')]:
            (self.backup/(short+'-before.txt')).write_text('db/appfw/'+key+', value = '+OLD[short]+' (String)\n')
        # Replace only machine-specific executable and filesystem locations.
        script=(ROOT/'recipes/q7f-home-routing.sh').read_text()
        for before,after in [('/opt/usr/share/quiet-tizen-backups',str(self.root/'backups')),
                             ('/home/owner/share/tmp/sdk_tools',str(self.stage)),
                             ('/opt/usr/apps',str(self.apps)),
                             ('/usr/bin/dotnet',str(self.bin/'dotnet'))]:
            script=script.replace(before,after)
        self.script=self.stage/'q7f-home-routing.sh'
        self.script.write_text(script)
        self.digest=hashlib.sha256(self.script.read_bytes()).hexdigest()

    def run_recipe(self, action):
        return subprocess.run(['/bin/sh',str(self.script),action,'test-phase',self.digest],
            env={**os.environ,'PATH':str(self.bin)+':'+os.environ['PATH'],
                 'ROUTING_TEST_STATE':str(self.state)},capture_output=True,text=True)

    def current(self): return json.loads(self.state.read_text())

    def test_apply_restore_actual_recorded_ids_preserves_unrelated_state(self):
        result=self.run_recipe('apply')
        self.assertEqual(0,result.returncode,result.stderr)
        self.assertEqual({**OLD,'main':TARGET,'home':TARGET,'startup':TARGET},self.current())
        self.assertTrue((self.backup/'restore-home-routing.sh').is_file())
        result=self.run_recipe('restore')
        self.assertEqual(0,result.returncode,result.stderr)
        self.assertEqual(OLD,self.current())

    def test_partial_assignment_failure_restores_prior_selectors(self):
        self.state.write_text(json.dumps({**OLD,'fail_once':'startup'}))
        result=self.run_recipe('apply')
        self.assertNotEqual(0,result.returncode)
        self.assertEqual(OLD,self.current())
        self.assertEqual('restored',(self.backup/'home-routing-state').read_text().strip())

    def test_rolled_back_apply_can_retry_without_deleting_recovery_copy(self):
        self.state.write_text(json.dumps({**OLD,'fail_once':'startup'}))
        self.assertNotEqual(0,self.run_recipe('apply').returncode)
        saved=(self.backup/'restore-home-routing.sh').read_bytes()
        result=self.run_recipe('apply')
        self.assertEqual(0,result.returncode,result.stderr)
        self.assertEqual(saved,(self.backup/'restore-home-routing.sh').read_bytes())
        self.assertEqual(TARGET,self.current()['home'])

    def test_apply_refuses_drift_before_writes(self):
        state={**OLD,'main':'vendor.updated-main'}
        self.state.write_text(json.dumps(state))
        self.assertNotEqual(0,self.run_recipe('apply').returncode)
        self.assertEqual(state,self.current())
        self.assertFalse((self.backup/'restore-home-routing.sh').exists())

    def test_restore_refuses_unknown_preference_before_writes(self):
        state={**OLD,'main':TARGET,'home':'vendor.updated-home'}
        self.state.write_text(json.dumps(state))
        self.assertNotEqual(0,self.run_recipe('restore').returncode)
        self.assertEqual(state,self.current())

    def test_apply_requires_the_installed_candidate(self):
        (self.apps/TARGET/'bin/BixbyPromotion.dll').write_bytes(b'updated by vendor')
        self.assertNotEqual(0,self.run_recipe('apply').returncode)
        self.assertEqual(OLD,self.current())
