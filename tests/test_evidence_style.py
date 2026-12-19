import copy,json,tempfile,unittest
from pathlib import Path
from studio import Studio, Blocked, validate
from style_profiles import EVIDENCE_STYLE, FORMATS
from evidence_style import author_evidence

def fixture(format="side_by_side"):
    """Schema/technical fixture only. Not a production request."""
    root=Path(__file__).resolve().parents[1]
    r=json.loads((root/"examples/fixture.json").read_text())
    r.update(style=EVIDENCE_STYLE,format=format,production_angle="Technical validation only",payoff="Proof layout",test_only=True)
    texts=["Which package has","a different ingredient list","compare both sides of the label","we test the two photographs","then carefully verify the actual primary source","and finish with the short brand outro"]
    durations=[1.8,3.5,3.5,3.5,3.5,3.2]
    kinds=["hook","footage","compare","footage","product","footage"]
    scenes=[]; cues=[]; start=0
    for i,(t,d,k) in enumerate(zip(texts,durations,kinds)):
        end=round(start+d,3)
        s=dict(kind=k,start=start,end=end,kicker="TEST ONLY",headline="WHICH PACKAGE IS DIFFERENT?" if i==0 else "CHECK THE LABEL",narration=t,visual="Technical placeholder",editing="No publication",source_ids=["test"])
        if k=="compare":
            s["items"]=[dict(asset_id="test-left",label="PACKAGE A"),dict(asset_id="test-right",label="PACKAGE B")]
        else: s["asset_id"]=f"test-{i}"
        scenes.append(s);cues.append(dict(start=start,end=end,text=t));start=end
    r.update(scenes=scenes,captions=cues,narration_script=" ".join(texts))
    return r

class EvidenceTests(unittest.TestCase):
    def test_short_new_profiles(self):
        for f in FORMATS:
            validate(fixture(f))
    def test_generic_hook_rejected(self):
        r=fixture();r["scenes"][0]["headline"]="DID YOU KNOW?!"
        with self.assertRaises(Blocked): validate(r)
    def test_long_hook_rejected(self):
        r=fixture();r["scenes"][0]["end"]=2.1
        with self.assertRaises(Blocked): validate(r)
    def test_duplicate_visual_rejected(self):
        r=fixture();r["scenes"][1]["asset_id"]=r["scenes"][0]["asset_id"]
        with self.assertRaises(Blocked): validate(r)
    def test_missing_compare_rejected(self):
        r=fixture();s=r["scenes"][2];s["kind"]="product";s["asset_id"]="new-proof"
        with self.assertRaises(Blocked): validate(r)
    def test_classic_unchanged(self):
        r=json.loads((Path(__file__).resolve().parents[1]/"examples/fixture.json").read_text())
        validate(r)
    def test_actual_hook_not_generic_and_short_outro(self):
        r=fixture()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            author_evidence(p,r["scenes"],r["captions"],20.2,test=True,format=r["format"])
            h=(p/"index.html").read_text()
            self.assertIn("WHICH PACKAGE IS DIFFERENT?",h)
            self.assertNotIn("DID YOU KNOW?!",h)
            self.assertIn('data-duration="1.200000"',h)
            self.assertIn("NOT FOR PUBLICATION",h)
    def test_new_style_preserved_on_restart(self):
        r=fixture();r.pop("test_only")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);s=Studio(p/"shared",p/"private");j=s.submit(r);s.db.close()
            s=Studio(p/"shared",p/"private");self.assertEqual(s.db.execute("select state from jobs where id=?",(j,)).fetchone()[0],"queued");s.db.close()

if __name__=="__main__":unittest.main()
