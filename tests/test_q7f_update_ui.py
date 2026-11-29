"""Run the real UI update recipe against a fake TV tree with stubbed tools."""
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RECIPE=ROOT/'recipes/q7f-update-ui.sh'
HOST='com.samsung.tv.bixby-promotion'
SQLITE3_STUB=f'''#!{sys.executable}
import sqlite3, sys
args = [a for a in sys.argv[1:] if a != "-readonly"]
db, sql = args[0], args[1]
with sqlite3.connect(db) as conn:
    for row in conn.execute(sql):
        print("|".join("" if v is None else str(v) for v in row))
'''
STUBS={
 'id':'echo 0',
 'app_launcher':'exit 0',
 'chown':'exit 0',
 'chsmack':'exit 0',
 'vconftool':'cat "$Q7F_TEST_ROOT/vconf-$(basename "$2")"',
}
digest=lambda data:hashlib.sha256(data).hexdigest()


class UpdateUiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=root=Path(self.tmp.name)
        tools=root/'stub-bin';tools.mkdir()
        for name,body in STUBS.items():
            (tools/name).write_text('#!/bin/sh\n'+body+'\n');(tools/name).chmod(0o755)
        if shutil.which('sqlite3') is None:
            (tools/'sqlite3').write_text(SQLITE3_STUB);(tools/'sqlite3').chmod(0o755)
        self.env=dict(os.environ,Q7F_TEST_ROOT=str(root),PATH=str(tools)+':'+os.environ['PATH'])
        self.app=root/'opt/usr/apps'/HOST
        (self.app/'bin/.native_image').mkdir(parents=True)
        (self.app/'bin/.native_image/old.ni').write_bytes(b'aot')
        self.old=b'old entry'
        (self.app/'bin/BixbyPromotion.dll').write_bytes(self.old)
        res=self.app/'res/quiet-home';res.mkdir(parents=True)
        (res/'.q7f-owned').write_text('phase-a\n');(res/'apps.json').write_text('[]')
        (root/'opt/usr/share/quiet-tizen-backups/phase-a').mkdir(parents=True)
        (root/'opt/usr/share/quiet-tizen-backups/phase-a/state').write_text('installed\n')
        for key in ['home_appid','startup_appid']:(root/('vconf-'+key)).write_text(HOST+'\n')
        (root/'opt/dbspace').mkdir(parents=True)
        with sqlite3.connect(root/'opt/dbspace/.pkgmgr_parser.db') as db:
            db.execute('CREATE TABLE package_app_info(app_id TEXT, app_disable TEXT, app_onboot TEXT, app_autorestart TEXT)')
            db.execute('INSERT INTO package_app_info VALUES(?,?,?,?)',(HOST,'false','false','false'))
        stage=root/'home/owner/share/tmp/sdk_tools';stage.mkdir(parents=True)
        self.package=stage/'phase-b.tar.gz'
        self.files={'BixbyPromotion.dll':b'new entry','quiet-home/apps.json':b'[1]','quiet-home/home.json':b'{}'}

    def tearDown(self):self.tmp.cleanup()

    def build(self,files):
        with tarfile.open(self.package,'w:gz') as tar:
            for name,data in files.items():
                path=self.root/'src'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
                tar.add(path,name)
        return digest(self.package.read_bytes())

    def run_recipe(self,*args):
        return subprocess.run(['sh','-s','--',*args],input=RECIPE.read_bytes(),env=self.env,capture_output=True)

    def test_apply_then_restore_round_trips(self):
        package=self.build(self.files)
        result=self.run_recipe('apply','phase-b',package,digest(self.old),'phase-a')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((self.app/'bin/BixbyPromotion.dll').read_bytes(),b'new entry')
        self.assertEqual((self.app/'res/quiet-home/.q7f-owned').read_text().strip(),'phase-b')
        self.assertFalse((self.app/'bin/.native_image').exists())
        self.assertFalse(self.package.exists())
        result=self.run_recipe('restore','phase-b')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((self.app/'bin/BixbyPromotion.dll').read_bytes(),self.old)
        self.assertEqual((self.app/'res/quiet-home/.q7f-owned').read_text().strip(),'phase-a')
        self.assertEqual((self.app/'res/quiet-home/apps.json').read_text(),'[]')
        self.assertEqual((self.app/'bin/.native_image/old.ni').read_bytes(),b'aot')
        self.assertEqual(sorted(p.name for p in (self.app/'res').iterdir()),['quiet-home'])
        self.assertEqual((self.root/'opt/usr/share/quiet-tizen-backups/phase-a/state').read_text(),'installed\n')

    def test_unexpected_live_entry_refuses_before_mutation(self):
        package=self.build(self.files)
        result=self.run_recipe('apply','phase-b',package,'0'*64,'phase-a')
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/'opt/usr/share/quiet-tizen-backups/phase-b').exists())
        self.assertEqual((self.app/'bin/BixbyPromotion.dll').read_bytes(),self.old)

    def test_flag_drift_after_swap_rolls_back(self):
        package=self.build(self.files)
        # Home changes underneath the update: the final check fails, the trap restores.
        stub=self.root/'stub-bin/app_launcher'
        stub.write_text('#!/bin/sh\necho other > "$Q7F_TEST_ROOT/vconf-home_appid"\n')
        result=self.run_recipe('apply','phase-b',package,digest(self.old),'phase-a')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual((self.app/'bin/BixbyPromotion.dll').read_bytes(),self.old)
        self.assertEqual((self.app/'res/quiet-home/.q7f-owned').read_text().strip(),'phase-a')
        self.assertEqual((self.app/'bin/.native_image/old.ni').read_bytes(),b'aot')


if __name__=='__main__':unittest.main()
