from pathlib import Path
import sqlite3
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
HOST='com.samsung.tv.bixby-promotion'
TV='HEPsqFNie0.tvplusstandalone'
STREMIO='IkWsFHtOY9.Stremio'

class ManualRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.before=Path(self.tmp.name)/'registry-before.db'
        self.live=Path(self.tmp.name)/'live.db'
        for path in [self.before,self.live]:
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE package_app_info(app_id TEXT, app_disable TEXT, app_onboot TEXT, app_autorestart TEXT, metadata TEXT)')
                db.executemany('INSERT INTO package_app_info VALUES(?,?,?,?,?)',[(HOST,'true','false','true','original'),(TV,'false','true','false','live'),(STREMIO,'false','false','false','account-preserved')])
        self.db=sqlite3.connect(self.live)
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def sql(self,recipe,index):
        text=(ROOT/'recipes'/recipe).read_text()
        return text.split('<<SQL\n')[index+1].split('\nSQL',1)[0].replace('$D/registry-before.db',str(self.before))
    def apply(self):
        self.db.executescript(self.sql('q7f-apply-manual.sh',0))
        # Preflight attached the snapshot for this process; final mutation is a
        # separate sqlite invocation in the recipe.
        self.db.execute('DETACH before')
        self.db.executescript(self.sql('q7f-apply-manual.sh',1))
    def test_restore_preserves_streaming_rows_and_unrelated_metadata(self):
        preserved=self.db.execute('SELECT * FROM package_app_info WHERE app_id!=?',(HOST,)).fetchall()
        self.apply()
        self.db.execute('UPDATE package_app_info SET metadata=? WHERE app_id=?',('new-vendor-metadata',HOST));self.db.commit()
        self.db.executescript(self.sql('q7f-restore-manual.sh',0));self.db.execute('DETACH before')
        self.db.executescript(self.sql('q7f-restore-manual.sh',1))
        self.assertEqual(self.db.execute('SELECT * FROM package_app_info WHERE app_id!=?',(HOST,)).fetchall(),preserved)
        self.assertEqual(self.db.execute('SELECT app_disable,app_onboot,app_autorestart,metadata FROM package_app_info WHERE app_id=?',(HOST,)).fetchone(),('true','false','true','new-vendor-metadata'))
    def test_apply_preflight_rejects_drift_before_mutation(self):
        self.db.execute('UPDATE package_app_info SET app_onboot=? WHERE app_id=?',('true',HOST));self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):self.db.executescript(self.sql('q7f-apply-manual.sh',0))
    def test_apply_preflight_rejects_missing_host(self):
        self.db.execute('DELETE FROM package_app_info WHERE app_id=?',(HOST,));self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):self.db.executescript(self.sql('q7f-apply-manual.sh',0))
    def test_restore_rejects_unknown_vendor_flag_changes(self):
        self.apply()
        self.db.execute('UPDATE package_app_info SET app_onboot=? WHERE app_id=?',('true',HOST));self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):self.db.executescript(self.sql('q7f-restore-manual.sh',0))

if __name__=='__main__':unittest.main()
