"""HyperFrames-only video compositor. No stock search or default TTS.

Incoming JSON is declarative data, never executable HTML or shell commands.
Media/voice must be a curated, rights-cleared private asset. Actual alignment
comes from the original voice recording + transcript; no estimated timings.
"""
import html, json, math, os, re, shutil, subprocess
from pathlib import Path
from style_profiles import STYLES, LEGACY_STYLE, EVIDENCE_STYLE, FORMATS, is_evidence, outro_seconds, beat_bounds, bounds

ROOT = Path(__file__).resolve().parent
ENGINE = "hyperframes"
STYLE = LEGACY_STYLE
KINDS = {"hook", "footage", "paper", "stat", "compare", "reveal", "product", "diagram"}
ASSET_ID = re.compile(r"[A-Za-z0-9_.-]{1,100}")

def fail(message):
    from studio import Blocked
    raise Blocked(message)

def normalized(s):
    return " ".join(re.findall(r"\w+",s.casefold()))

def finite_num(x):
    return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)

def require_id(x):
    if not isinstance(x,str) or not ASSET_ID.fullmatch(x): fail("Invalid curated asset identifier")
    return x

def label(x, limit, field):
    if not isinstance(x,str) or not x.strip() or len(x)>limit: fail("Invalid "+field)
    return x

def validate_hf(r):
    if r.get("style") not in STYLES: fail("Legacy non-HyperFrames renderer disabled. Submit a supported HyperFrames request.")
    evidence=is_evidence(r)
    lo,hi=beat_bounds(r)
    if not lo <= len(r.get("scenes", [])) <= hi: fail(f"Use {lo}–{hi} independent editorial beats with curated visuals")
    if evidence:
        if not isinstance(r.get("format"),str) or r["format"] not in FORMATS: fail("Select a supported evidence-first format")
        first=r["scenes"][0]
        if not first.get("narration","").strip() or not 2<=len(normalized(first.get("headline","")).split())<=9 or not finite_num(first.get("end")) or first["end"]>2.0:
            fail("Evidence-first hook needs immediate spoken subject, 2–9 concrete headline words, and at most 2 seconds")
        if normalized(first["headline"]) in {"did you know","food facts","know your food","the truth","watch this","you wont believe"}:
            fail("First-frame headline must name the specific product, question or result")
        label(r.get("payoff"),180,"concrete payoff")
        label(r.get("production_angle"),180,"original production angle")
    elif not normalized(r["scenes"][0]["narration"]).startswith("did you know "): fail("Classic narration must begin Did you know?!")
    require_id(r.get("narration_asset"))
    if r.get("music_asset") is not None: require_id(r["music_asset"])
    if r.get("mixed_audio_asset") is not None: require_id(r["mixed_audio_asset"])
    end=0
    footage=0
    kinds=set()
    narration_script=[]
    for i,s in enumerate(r["scenes"]):
        kind=s.get("kind")
        if kind not in KINDS or (i==0 and kind!="hook"): fail("Choose an explicit HyperFrames scene kind; first scene must be hook")
        kinds.add(kind)
        if s.get("query") or s.get("required_tags") or s.get("owned_asset"): fail("No automatic stock/legacy asset search; use curated asset_id")
        a,b=s.get("start"),s.get("end")
        if not finite_num(a) or not finite_num(b) or abs(a-end)>.001 or not .65 <= b-a <= 8:
            fail("Scene boundaries must be continuous, measured narration timestamps, 0.65–8 seconds per scene")
        end=b
        label(s.get("headline"),65,"headline")
        label(s.get("kicker"),40,"kicker")
        if kind in {"hook","footage","paper","product","diagram"}:
            require_id(s.get("asset_id"))
            offset=s.get("media_start",0)
            if not finite_num(offset) or offset<0: fail("Invalid clip trim offset")
            if kind in {"hook","footage"}: footage+=1
        if kind=="stat":
            label(s.get("stat"),32,"statistic"); label(s.get("stat_context"),90,"statistic context")
            if "ratio" in s:
                if not finite_num(s["ratio"]) or not 0<=s["ratio"]<=1: fail("Invalid sourced ratio")
        if kind=="compare":
            if not isinstance(s.get("items"),list) or len(s["items"])!=2: fail("Compare requires two sourced items")
            for item in s["items"]:
                require_id(item.get("asset_id")); label(item.get("label"),36,"comparison label")
        narration_script.append(s["narration"])
    lo,hi=bounds(r)
    if not lo<=end<=hi: fail(f"Measured narration must fit {lo}–{hi} seconds before the short outro")
    if evidence:
        if footage<3 or not (FORMATS[r["format"]]["required"] & kinds): fail("Use at least three genuine footage beats and format-specific visual evidence")
        if r["format"] in {"physical_demo","local_story"} and footage<4: fail("Demo and local stories need four or more distinct genuine footage beats")
        ids=[aid for s in r["scenes"] for aid in ([s["asset_id"]] if s["kind"] in {"hook","footage","paper","product","diagram"} else [x["asset_id"] for x in s["items"]] if s["kind"]=="compare" else [])]
        if len(ids)!=len(set(ids)): fail("Each evidence-first visual must have its own curated asset")
    elif footage<6 or len(kinds)<4: fail("Use at least six genuine footage scenes and four scene kinds")
    cue_end=0
    cue_text=[]
    cues=r.get("captions")
    if not isinstance(cues,list) or not cues: fail("Provide independently aligned spoken captions")
    for c in cues:
        a,b=c.get("start"),c.get("end")
        if not finite_num(a) or not finite_num(b) or a<cue_end or b<=a or b>end+.05 or b-a>4 or a-cue_end>2:
            fail("Invalid or excessively gapped measured captions")
        t=label(c.get("text"),70,"caption")
        if len(t.split())>8: fail("Caption groups must be short")
        cue_text.append(t); cue_end=b
    if cue_end<end-2 or normalized(" ".join(cue_text))!=normalized(" ".join(narration_script)):
        fail("Captions must reproduce all spoken words, with measured timings")
    return r

def cli_paths():
    n=shutil.which("node")
    if not n: fail("Node.js not found; use the original HyperFrames installation")
    root=Path(os.environ.get("MELON_HF_NODE_MODULES",ROOT/"node_modules"))
    cli=root/"hyperframes"/"bin"/"hyperframes.mjs"
    gsap=root/"gsap"/"dist"/"gsap.min.js"
    if not cli.is_file() or not gsap.is_file():
        fail("HyperFrames 0.10.42/GSAP not installed here; run npm install in the studio or configure MELON_HF_NODE_MODULES")
    return n,cli,gsap

def hf(args, project, timeout=300):
    node,cli,_=cli_paths()
    p=subprocess.run([node,str(cli),*map(str,args)],cwd=project,capture_output=True,text=True,timeout=timeout)
    if p.returncode:
        # Detailed local diagnostic; no secrets/paths in public Drive receipts.
        (project/"hyperframes-error.log").write_text(p.stdout+"\n"+p.stderr,encoding="utf-8")
        fail("HyperFrames "+str(args[0])+" failed; inspect local hyperframes-error.log")
    return p.stdout

def prepare(project):
    project.mkdir(parents=True,exist_ok=True)
    _,_,gsap=cli_paths()
    shutil.copyfile(gsap,project/"gsap.min.js")
    # Locally hosted free font asset, if the studio has the original font.
    fonts=gsap.parents[2]/"@fontsource"/"barlow-condensed"/"files"
    for variant in ("normal","italic"):
        font=fonts/f"barlow-condensed-latin-700-{variant}.woff2"
        if not font.is_file(): fail("Barlow Condensed font package missing; reinstall studio npm dependencies")
        shutil.copyfile(font,project/f"headline-{variant}.woff2")
    (project/"hyperframes.json").write_text(json.dumps({"paths":{"assets":"assets","blocks":"compositions","components":"compositions/components"}}),encoding="utf-8")
    shutil.copyfile(ROOT/"DESIGN.md",project/"DESIGN.md")

def esc(x): return html.escape(str(x),quote=True)
def dt(id,a,d,track): return f'id="{id}" class="clip" data-start="{a:.6f}" data-duration="{d:.6f}" data-track-index="{track}"'

def author(project,scenes,captions,duration,narration=None,music=None,logo=None,test=False,style=STYLE,format=None):
    prepare(project)
    if style==EVIDENCE_STYLE:
        from evidence_style import author_evidence
        return author_evidence(project,scenes,captions,duration,narration,music,logo,test,format)
    from original_style import author_original
    return author_original(project,scenes,captions,duration,narration,music,logo,test)

def render(studio,r,j,work):
    from studio import check_video, hashfile, inroot, duration as media_duration, now, Blocked
    validate_hf(r)
    project=work/"composition"
    project.mkdir(parents=True,exist_ok=True)
    assets=[]
    sources={s["id"]:s for s in r["sources"]}
    bundle=studio.shared/"Requests"/"HyperFrames"/"Media"/j
    manifest=bundle/"manifest.json"
    # Private Drive handoff uses a data-only manifest and stays beneath the job directory.
    if manifest.is_file():
        if manifest.stat().st_size>1_000_000: fail("Asset manifest too large")
        bundles=json.loads(manifest.read_text(encoding="utf-8"))
        if bundles.get("job_id")!=j or not isinstance(bundles.get("assets"),dict): fail("Invalid job media manifest")
        bundles=bundles["assets"]
    else: bundles={}
    def locate(aid,types):
        entry=bundles.get(aid)
        root=bundle
        if entry is None:
            entry=studio.cfg.get("curated_assets",{}).get(aid)
            root=studio.private
        if not isinstance(entry,dict) or entry.get("kind") not in types or not entry.get("rights") or not entry.get("source") or entry.get("reviewed") is not True:
            fail("Curated asset missing, unreviewed or not rights-cleared: "+aid)
        source=str(entry["source"]).lower()
        if "pixabay.com" in source: fail("Pixabay is disabled")
        p=inroot(root,entry["file"])
        sha=hashfile(p)
        if entry.get("sha256")!=sha: fail("Curated asset checksum mismatch: "+aid)
        return entry,p,sha
    def copy_asset(aid,types,seconds=None,offset=0,unique=False):
        entry,p,sha=locate(aid,types)
        allowed={"footage":{".mp4",".mov",".webm"},"paper":{".png",".jpg",".jpeg"},"product_photo":{".png",".jpg",".jpeg"},"narration":{".wav",".mp3",".m4a"},"music":{".wav",".mp3",".m4a"},"mix":{".wav",".mp3",".m4a"}}
        if p.suffix.lower() not in allowed[entry["kind"]]: fail("Incorrect file format for curated asset")
        if entry["kind"] in {"footage","paper","product_photo"} and entry.get("genuine") is not True:
            fail("Genuine media verification missing: "+aid)
        if seconds is not None and media_duration(p)+.04<seconds+offset: fail("Curated clip too short: "+aid)
        if unique and not studio.reserve_footage("curated:"+aid,sha,j): fail("Previously used visual: "+aid)
        name=("mixed-" if entry["kind"]=="mix" else "asset-")+str(len(assets))+p.suffix.lower(); shutil.copyfile(p,project/name)
        assets.append({"id":aid,"sha256":sha,"kind":entry["kind"],"source":entry["source"],"rights":entry["rights"]})
        return name
    voice_entry,voice_path,voice_sha=locate(r["narration_asset"],{"narration"})
    if voice_entry.get("transcript")!=r["narration_script"] or voice_entry.get("captions")!=r["captions"] or voice_entry.get("voice_reviewed") is not True:
        fail("Original/approved narration and timestamped actual transcript must match; no substitute TTS")
    if voice_entry.get("synthetic") is not True and voice_entry.get("synthetic") is not False: fail("Declare narration disclosure status")
    end=r["scenes"][-1]["end"]; outro=outro_seconds(r); total=end+outro
    if abs(media_duration(voice_path)-end)>.25: fail("Narration duration does not match scene timing")
    narration=copy_asset(r["narration_asset"],{"narration"})
    music=copy_asset(r["music_asset"],{"music"},total) if r.get("music_asset") else None
    if not is_evidence(r) and not music and not r.get("mixed_audio_asset"): fail("Use the original licensed music bed or a reviewed properly licensed track; no generic substitute")
    if r.get("mixed_audio_asset"):
        if r.get("music_asset"): fail("Choose either the original premix or a separate music track")
        mix_entry,mp,sha=locate(r["mixed_audio_asset"],{"mix"})
        if mix_entry.get("voice_sha256")!=voice_sha or mix_entry.get("transcript")!=r["narration_script"]: fail("Mixed audio must match the reviewed narration")
        if abs(media_duration(mp)-total)>.25: fail("Mixed audio duration differs from project duration")
        narration=copy_asset(r["mixed_audio_asset"],{"mix"})
        music=None
    actual=[]
    for s in r["scenes"]:
        s=dict(s)
        s["source_label"]=" • ".join(sources[x]["title"] for x in s["source_ids"])[:120]
        if s["kind"] in {"hook","footage"}:
            s["media"]=copy_asset(s["asset_id"],{"footage"},s["end"]-s["start"],float(s.get("media_start",0)),True)
        elif s["kind"]=="paper": s["media"]=copy_asset(s["asset_id"],{"paper"},unique=True)
        elif s["kind"] in {"product","diagram"}: s["media"]=copy_asset(s["asset_id"],{"product_photo","paper"},unique=True)
        elif s["kind"]=="compare":
            s["items"]=[dict(x,media=copy_asset(x["asset_id"],{"product_photo"},unique=True)) for x in s["items"]]
        actual.append(s)
    logo_path=inroot(studio.private,studio.cfg.get("brand_logo","logo.png")); shutil.copyfile(logo_path,project/"logo.png")
    author(project,actual,r["captions"],total,narration,music,"logo.png",test=r.get("test_only") is True,style=r["style"],format=r.get("format"))
    video=work/"video.mp4"
    hf(["lint","."],project)
    hf(["validate","."],project,600)
    hf(["inspect",".","--samples","15","--strict"],project,600)
    hf(["render",".","--output",video,"--fps","30","--quality","high","--strict","--no-best-effort","--refuse-outside-files"],project,3600)
    lo,hi=bounds(r)
    qc=check_video(video,min_duration=lo+outro,max_duration=hi+outro,expected_duration=total)
    return {"job_id":j,"title":r["title"],"topic":r["topic"],"status":"fixture_not_publishable" if r.get("test_only") else "review","publishable":False,"sha256":hashfile(video),"duration":qc["duration"],"caption":r["caption"]+"\n\n"+" ".join(r["hashtags"])+("\n\nAI-generated narration." if voice_entry["synthetic"] else ""),"hashtags":r["hashtags"],"sources":r["sources"],"assets":assets,"qc":qc,"created_at":now(),"ai_disclosure":voice_entry["synthetic"],"editing_instructions":r["editing_instructions"],"style":r["style"],"format":r.get("format","classic_documentary"),"production_angle":r.get("production_angle"),"payoff":r.get("payoff"),"engine":ENGINE,"composition_style":"evidence-first" if is_evidence(r) else "original-nanowater","logo_sha256":hashfile(logo_path)}
