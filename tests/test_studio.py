import copy, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from studio import Studio, Blocked, Temporary, validate, identity, canon, atomic, hashfile, CHECKS

FIXTURE=json.loads((Path(__file__).resolve().parents[1]/'examples/fixture.json').read_text())
class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.st=Studio(root/'shared',root/'private')
        self.r=copy.deepcopy(FIXTURE); self.r.pop('test_only')
    def tearDown(self):
        self.st.db.close(); self.tmp.cleanup()
    def test_validation_and_dedup(self):
        validate(self.r); j=self.st.submit(self.r)
        self.r['caption']='New caption'
        self.assertEqual(j,self.st.submit(self.r))
        self.assertEqual(1,self.st.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0])
        self.r['sources'][0]['verified']=False
        with self.assertRaises(Blocked): self.st.submit(self.r)
    def test_fixture_cannot_submit(self):
        with self.assertRaises(Blocked): self.st.submit(FIXTURE)
    def test_invalid_request(self):
        with self.assertRaises(Blocked): self.st.submit({'title':'incomplete'})
    def test_footage_dedup(self):
        self.assertTrue(self.st.reserve_footage('curated:1','a','j'))
        self.assertFalse(self.st.reserve_footage('curated:1','b','k'))
        self.assertFalse(self.st.reserve_footage('curated:2','a','k'))
    def test_missing_asset_fails_closed(self):
        j=self.st.submit(self.r)
        self.st.work_once()
        self.assertEqual('failed',self.st.db.execute('SELECT state FROM jobs WHERE id=?',(j,)).fetchone()[0])
        self.assertFalse((self.st.shared/'Completed'/j).exists())
    def test_retry(self):
        j=self.st.submit(self.r)
        with patch('studio.render',side_effect=Temporary('transient provider failure')):
            self.st.work_once()
        row=self.st.db.execute('SELECT state,attempts,next_at FROM jobs WHERE id=?',(j,)).fetchone()
        self.assertEqual(('queued',1),(row[0],row[1])); self.assertGreater(row[2],0)
    def test_review_reserve_confirm(self):
        j=self.st.submit(self.r)
        work=self.st.private/'work'/j; work.mkdir()
        p=work/'video.mp4'; p.write_bytes(b'not a real video; state machine unit fixture')
        m={'job_id':j,'status':'review','sha256':hashfile(p),'publishable':False,'engine':'hyperframes','style':'did_you_know_hyperframes'}
        with self.st.db:
            self.st.db.execute("UPDATE jobs SET state='review',metadata=? WHERE id=?",(canon(m),j))
        self.st.export(j,'Review',m,p)
        with self.assertRaises(Blocked): self.st.action({'action':'reserve','job_id':j})
        with self.assertRaises(Blocked): self.st.action({'action':'approve','job_id':j,'checks':{}})
        a={'action':'approve','job_id':j,'checks':{c:True for c in CHECKS},'sha256':m['sha256'],'reviewer':'test reviewer'}
        self.assertEqual('ready',self.st.action(a)['status'])
        reserve={'action':'reserve','job_id':j,'sha256':m['sha256'],'action_nonce':'one'}
        res=self.st.action(reserve)
        self.assertEqual(res,self.st.action(reserve))
        with self.assertRaises(Blocked): self.st.action({**reserve,'action_nonce':'two'})
        with self.assertRaises(Blocked): self.st.action({'action':'confirm','job_id':j,'claim':'wrong','metricool_id':'TEST'})
        c={'action':'confirm','job_id':j,'claim':res['claim'],'metricool_id':'TEST-ID'}
        self.assertEqual('scheduled',self.st.action(c)['status'])
    def test_single_worker(self):
        self.st.submit(self.r)
        self.assertIsNotNone(self.st.next_job()); self.assertIsNone(self.st.next_job())
    def test_legacy_disabled(self):
        self.r['style']='did_you_know_v2'
        with self.assertRaises(Blocked): self.st.submit(self.r)
    def test_no_auto_search(self):
        self.r['scenes'][1]['query']='food'
        with self.assertRaises(Blocked): self.st.submit(self.r)
    def test_caption_mismatch(self):
        self.r['captions'][0]['text']='Wrong text'
        with self.assertRaises(Blocked): self.st.submit(self.r)
    def test_missing_alignment(self):
        self.r['captions']=[]
        with self.assertRaises(Blocked): self.st.submit(self.r)
    def test_old_metadata_rejected(self):
        j=self.st.submit(self.r)
        m={'job_id':j,'status':'review','sha256':'x','publishable':False}
        with self.st.db:
            self.st.db.execute("UPDATE jobs SET state='review',metadata=? WHERE id=?",(canon(m),j))
        with self.assertRaises(Blocked): self.st.action({'action':'approve','job_id':j,'sha256':'x','reviewer':'review','checks':{c:True for c in CHECKS}})
    def test_legacy_migration(self):
        j=self.st.submit(self.r)
        legacy=dict(self.r,style='did_you_know_v2')
        with self.st.db:
            self.st.db.execute('UPDATE jobs SET request=? WHERE id=?',(canon(legacy),j))
        self.st.db.close()
        root=Path(self.tmp.name); self.st=Studio(root/'shared',root/'private')
        self.assertEqual('failed',self.st.db.execute('SELECT state FROM jobs WHERE id=?',(j,)).fetchone()[0])
    
if __name__=='__main__': unittest.main()
