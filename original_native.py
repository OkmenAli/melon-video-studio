"""Inspect and privately render an existing original HyperFrames composition.

No publishing or queue approval. The original project is copied, never edited.
Only a trusted local original project can be rendered. Copies only referenced
local media, HTML, CSS and checks local source dependencies; no web caches.
"""
import argparse,json,re,shutil
from pathlib import Path
from html.parser import HTMLParser
from hyperframes_render import hf, prepare

class Refs(HTMLParser):
    def __init__(self):
        super().__init__();self.media=set();self.scripts=set();self.root=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "data-composition-id" in a and self.root is None:self.root=a
        if tag=="script" and a.get("src"):self.scripts.add(a["src"])
        if tag in {"video","audio","img","source"} and a.get("src"):self.media.add(a["src"])
        if tag=="link" and a.get("rel")=="stylesheet" and a.get("href"):self.media.add(a["href"])
        if a.get("data-composition-src"):self.media.add(a["data-composition-src"])

def inventory(project):
    source=(project/"index.html").read_text(encoding="utf-8")
    p=Refs();p.feed(source)
    refs=p.media|set(re.findall(r'url\(\s*["\']?([^)"\']+)["\']?\s*\)',source))
    missing=[];paths=[]
    for ref in sorted(refs):
        if ref.startswith(("data:","blob:")): continue
        path=(project/ref).resolve()
        if ":" in ref or not path.is_relative_to(project.resolve()): raise ValueError("Outside or remote media reference")
        if not path.is_file():missing.append(ref)
        else:paths.append((ref,path))
    if not p.root: raise ValueError("Missing original composition root")
    return source,p,paths,missing

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("project",nargs="?",default="NanoWater")
    ap.add_argument("--root",type=Path,default=Path.home()/"Projects"/"melon-video-studio")
    ap.add_argument("--render-test",action="store_true")
    a=ap.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+',a.project):raise SystemExit("Select a single original project name")
    root=a.root.resolve(); project=(root/a.project).resolve()
    if not project.is_relative_to(root) or not (project/"index.html").is_file():raise SystemExit("Original local project unavailable")
    source,p,paths,missing=inventory(project)
    print(json.dumps({"project":a.project,"dimensions":[p.root.get("data-width"),p.root.get("data-height")],"duration":p.root.get("data-duration"),"local_assets":len(paths),"missing":missing,"source_script_refs":sorted(p.scripts)},indent=2))
    if not a.render_test: return
    if missing:raise SystemExit("Missing media; original source cannot be rendered")
    if any(not re.fullmatch(r'https://cdn\.jsdelivr\.net/npm/gsap@[0-9.]+/dist/gsap\.min\.js',s) for s in p.scripts):raise SystemExit("Unexpected script source; inspect before rendering")
    import uuid
    dest=Path.home()/"MelonStudioPrivate"/"original-tests"/(a.project+"-"+uuid.uuid4().hex[:8])
    prepare(dest)
    for ref,path in paths:
        out=dest/ref;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,out)
    for src in p.scripts: source=source.replace(src,"gsap.min.js")
    (dest/"index.html").write_text(source,encoding="utf-8")
    # Existing compositions were hand authored and predate some current lint suggestions.
    # Do not alter original assets or try to publish this previously made Reel.
    hf(["render",".","--output",dest/"original-test.mp4","--fps","30","--quality","high","--no-best-effort","--refuse-outside-files"],dest,3600)
    print("Private render test only:",dest/"original-test.mp4")
if __name__=="__main__":main()
