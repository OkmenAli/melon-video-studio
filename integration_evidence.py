"""Isolated non-publishable evidence-style integration test; no user assets."""
import sys,json
from pathlib import Path
from studio import Studio,ff,hashfile,atomic,validate
from hyperframes_render import render
sys.path.insert(0,str(Path(__file__).parent/"tests"))
from test_evidence_style import fixture

def main():
    root=Path(sys.argv[1]).resolve()
    r=fixture();validate(r)
    st=Studio(root/"shared-test",root/"private-test")
    p=st.private
    assets={}
    def register(aid,file,kind,extra=None):
        assets[aid]={"kind":kind,"file":file.name,"source":"Technical fixture only","rights":"Generated for private test","sha256":hashfile(file),"reviewed":True,"genuine":True,**(extra or {})}
    colors=["0x678d6d","0xcfbf8b","0x55765c","0x897859","0xe4dabc","0x6c8c88"]
    for i,s in enumerate(r["scenes"]):
        if s["kind"] in {"hook","footage"}:
            f=p/f"clip-{i}.mp4"
            ff("-f","lavfi","-i",f"color={colors[i]}:s=360x640:r=30:d=4","-vf","drawbox=x=80:y=160:w=200:h=300:color=white@0.9:t=fill","-c:v","libx264","-pix_fmt","yuv420p",f)
            register(s["asset_id"],f,"footage")
        elif s["kind"] in {"compare","product"}:
            entries=s["items"] if s["kind"]=="compare" else [s]
            for j,x in enumerate(entries):
                f=p/f"photo-{i}-{j}.png"
                ff("-f","lavfi","-i",f"color={colors[(i+j)%len(colors)]}:s=540x680:d=1","-vf", "drawbox=x=65:y=80:w=410:h=520:color=white:t=fill,drawbox=x=100:y=150:w=340:h=18:color=black:t=fill,drawbox=x=100:y=220:w=340:h=12:color=black:t=fill","-frames:v","1","-threads","1",f)
                register(x["asset_id"],f,"product_photo")
    logo=p/"logo.png"
    ff("-f","lavfi","-i","color=0x102717:s=440x200:d=1","-frames:v","1","-threads","1",logo)
    voice=p/"voice.wav"; end=r["scenes"][-1]["end"]
    ff("-f","lavfi","-i",f"sine=frequency=400:sample_rate=48000:duration={end}","-af","volume=0.5",voice)
    register(r["narration_asset"],voice,"narration",dict(voice_reviewed=True,synthetic=True,transcript=r["narration_script"],captions=r["captions"]))
    # Evidence-first allows real ambient/narrated clips without a required music bed.
    r.pop("music_asset")
    st.cfg["curated_assets"]=assets
    work=root/"technical-render";work.mkdir(exist_ok=True)
    m=render(st,r,"technical-evidence-fixture",work)
    assert m["status"]=="fixture_not_publishable" and not m["publishable"]
    assert not list((st.shared/"Review").iterdir()) and not list((st.shared/"Completed").iterdir())
    atomic(work/"metadata.json",m)
    print(json.dumps(m["qc"],indent=2))
if __name__=="__main__":main()
