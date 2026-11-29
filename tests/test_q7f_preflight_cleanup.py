"""Exercise an actual pre-mutation SQL refusal and retry of the installer."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class PreflightCleanupTests(unittest.TestCase):
    def test_failed_sql_preflight_removes_only_its_new_unpack_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            backup=root/'backups/phase'
            stage=root/'sdk'
            apps=root/'apps/com.samsung.tv.bixby-promotion'
            tools=root/'bin'
            for path in [backup,stage,apps/'bin',tools]:path.mkdir(parents=True)
            original=b'original fixture'
            entry=apps/'bin/BixbyPromotion.dll'
            entry.write_bytes(original)
            saved=backup/'original-host/bin/BixbyPromotion.dll'
            saved.parent.mkdir(parents=True)
            saved.write_bytes(original)
            digest=lambda data:hashlib.sha256(data).hexdigest()
            (backup/'original-host.sha256').write_text(digest(original)+'  '+str(saved)+'\n')
            (backup/'state').write_text('prepared\n')
            (backup/'export.sha256').write_text('a'*64+'  verified-export\n')
            # A rollback must never run before any application mutation.
            inverse=b'exit 97\n'
            (backup/'restore-manual-v2.sh').write_bytes(inverse)
            for name in ['home','startup']:(backup/(name+'-before.txt')).write_text(name+'\n')
            archive=stage/'q7f-manual-package.tar.gz'
            with tarfile.open(archive,'w:gz') as tar:
                for name,data in [('BixbyPromotion.dll',b'new fixture'),('quiet-home/apps.json',b'[]')]:
                    info=tarfile.TarInfo(name);info.size=len(data)
                    tar.addfile(info,io.BytesIO(data))
            adapter='''#!/usr/bin/env python3
import hashlib,os,sys
from pathlib import Path
name=Path(sys.argv[0]).name
a=sys.argv[1:]
if name=='id': print(0)
elif name=='sha256sum':
 if a[0]=='-c':
  digest,path=Path(a[1]).read_text().strip().split(None,1)
  sys.exit(0 if hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest else 1)
 print(hashlib.sha256(Path(a[0]).read_bytes()).hexdigest()+'  '+a[0])
elif name=='vconftool': print('home' if a[-1].endswith('/home_appid') else 'startup')
elif name=='sqlite3':
 p=Path(os.environ['PREFLIGHT_TEST_CALLS'])
 p.write_text(p.read_text()+'sql\\n' if p.exists() else 'sql\\n')
 sys.exit(23)
elif name in ('app_launcher','chsmack'): sys.exit(98)
'''
            for name in ['id','sha256sum','vconftool','sqlite3','app_launcher','chsmack']:
                path=tools/name;path.write_text(adapter);path.chmod(0o755)
            source=(ROOT/'recipes/q7f-apply-manual.sh').read_text()
            for old,new in [('/opt/usr/share/quiet-tizen-backups',str(root/'backups')),
                            ('/home/owner/share/tmp/sdk_tools',str(stage)),
                            ('/opt/usr/apps',str(root/'apps'))]:source=source.replace(old,new)
            script=root/'apply.sh';script.write_text(source)
            calls=root/'sql-calls'
            for attempt in range(2):
                result=subprocess.run(['/bin/sh',str(script),'phase',digest(archive.read_bytes()),'a'*64,digest(inverse)],
                    env={**os.environ,'PATH':str(tools)+':'+os.environ['PATH'],
                         'PREFLIGHT_TEST_CALLS':str(calls)},capture_output=True,text=True)
                self.assertNotEqual(0,result.returncode)
                self.assertEqual(attempt+1,len(calls.read_text().splitlines()),result.stderr)
                self.assertFalse((backup/'unpacked').exists())
                self.assertEqual(original,entry.read_bytes())
                self.assertEqual('prepared',(backup/'state').read_text().strip())
                self.assertEqual(inverse,(backup/'restore-manual-v2.sh').read_bytes())
