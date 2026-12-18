"""Run the actual HyperFrames production path using a marked synthetic fixture.
Never enters a live Drive or publication queue; technical audio tone, not a voice."""
import json, sys
from pathlib import Path
from studio import Studio, hashfile, read, ff, atomic
from hyperframes_render import render
def main():
    root=Path(sys.argv[1]).resolve()
    st=Studio(root/"shared-test",root/"private-test")
    r=read(Path(__file__).resolve().parent/"examples"/"fixture.json")
    p=st.private
    assets={}
    def reg(aid,file,kind,extra=None):
        assets[aid]=dict(file=file.name,kind=kind,sha256=hashfile(file),source="Generated technical test only — no genuine food claim",rights="Test-only synthetic fixture",reviewed=True,genuine=True,**(extra or {}))
    # Test media is intentionally artificial and the finished render is watermarked.
    for i,s in enumerate(r["scenes"]):
        if s["kind"] in ("hook","footage"):
            f=p/f"test-clip-{i}.mp4"
            rgb=f"0x{i*13+30:02x}{i*7+18:02x}{i*9+40:02x}"
            ff("-f","lavfi","-i",f"color={rgb}:s=540x960:r=30:d=3","-c:v","libx264","-pix_fmt","yuv420p",f)
            reg(s["asset_id"],f,"footage")
        elif s["kind"]=="paper":
            f=p/f"test-paper-{i}.png"
            ff("-f","lavfi","-i",f"color=white:s=800x940:d=1","-frames:v","1","-threads","1",f)
            reg(s["asset_id"],f,"paper")
        elif s["kind"]=="compare":
            for k,item in enumerate(s["items"]):
                f=p/f"test-photo-{i}-{k}.png"
                ff("-f","lavfi","-i",f"color={'red' if k else 'green'}:s=740x820:d=1","-frames:v","1","-threads","1",f)
                reg(item["asset_id"],f,"product_photo")
    logo=p/"logo.png"
    ff("-f","lavfi","-i","color=green:s=500x500:d=1","-frames:v","1","-threads","1",logo)
    voice=p/"voice.wav"
    ff("-f","lavfi","-i","sine=frequency=400:sample_rate=48000:duration=40","-af","volume=0.5",voice)
    reg(r["narration_asset"],voice,"narration",dict(voice_reviewed=True,synthetic=True,transcript=r["narration_script"],captions=r["captions"]))
    music=p/"music.wav"
    ff("-f","lavfi","-i","sine=frequency=600:sample_rate=48000:duration=42","-af","volume=0.2",music)
    reg(r["music_asset"],music,"music")
    st.cfg["curated_assets"]=assets
    work=root/"technical-render"
    work.mkdir(exist_ok=True)
    m=render(st,r,"technical-fixture",work)
    assert m["status"]=="fixture_not_publishable" and not m["publishable"]
    assert not list((st.shared/"Review").iterdir()) and not list((st.shared/"Completed").iterdir())
    atomic(work/"metadata.json",m)
    print(json.dumps(m["qc"],indent=2))
if __name__=="__main__":main()
