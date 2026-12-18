"""Native Melon documentary author, derived from recovered NanoWater composition.

No production uses the previous FFmpeg or generic V3 montage. The original
composition's hierarchy, timing, typography, research cards, whip transitions,
subtitle style and GSAP choreography are used here, with unique data per job.
"""
from pathlib import Path
from html import escape
import json
ROOT=Path(__file__).resolve().parent
def e(x): return escape(str(x),quote=True)
def d(id,a,b,track,classes=""):
    return f'id="{id}" class="clip {classes}" data-start="{a:.6f}" data-duration="{b-a:.6f}" data-track-index="{track}"'
def head(text,size=160,kind=""):
    # Limit display text to safe Impact width per line.
    words=str(text).split(); lines=[]; line=""
    for w in words:
        if line and len(line+" "+w)>17: lines.append(line);line=w
        else: line=(line+" "+w).strip()
    if line:lines.append(line)
    return "".join(f'<div class="fat {kind}" style="font-size:{min(size,round(1900/max(8,len(l))))}px">{e(l)}</div>' for l in lines)
def author_original(project,scenes,captions,duration,narration,music,logo,test):
    css=(ROOT/"templates"/"nanowater.css").read_text(encoding="utf-8")
    # Original Windows Impact is preserved. The local, bundled alternative is
    # used only when the same installed system font is unavailable.
    css+='''
@font-face{font-family:"MelonFallback";src:url("headline-italic.woff2") format("woff2");font-weight:700;font-style:italic}
.fat,.num{font-family:Impact,MelonFallback,Arial,sans-serif}
.hero{position:absolute;inset:0 0 auto;height:1250px;padding:110px 78px 25px;gap:14px;overflow:hidden}
.dots{gap:24px;margin:20px 0}.orb{width:115px;height:115px}.dots{grid-template-columns:repeat(5,115px)}
.hero:has(.dots) .stat-value{font-size:130px}
.fat{white-space:normal;max-width:920px;overflow-wrap:break-word}
.tag{max-width:920px;text-align:center}
.cap div{max-width:935px;line-height:1.14}
.note{top:200px;padding:34px;max-height:1000px}
.note img{width:100%;height:690px;object-fit:contain}
.cite{top:1570px;left:80px;width:920px;line-height:1.25}
.media{object-fit:cover;z-index:0}
.compare{display:flex;gap:28px;align-items:stretch;width:920px;margin:35px auto}
.compare figure{margin:0;width:446px;background:white;color:#081838;border-bottom:12px solid #ffea35;padding:18px}
.compare img{width:100%;height:410px;object-fit:contain}
.compare figcaption{font:bold 45px/1.05 Arial;padding:18px 4px}
.hero .sub{font:bold 44px/1.2 Arial;max-width:880px;margin-top:18px}
.product-photo{width:780px;height:670px;object-fit:contain;background:#fff;padding:25px;box-shadow:16px 18px 0 #021850}
.stat-value{font-family:Impact,MelonFallback,Arial,sans-serif;font-size:172px;line-height:1.04;color:#ffea35;max-width:920px;overflow-wrap:anywhere}
.mock{min-height:320px;display:grid;place-items:center;background:#fff;color:#071b3b;font:bold 44px Arial}
.testmark{position:absolute;z-index:20;top:45px;left:70px;background:#061638;color:white;padding:12px;font:bold 28px Arial}
'''
    parts=[]; animation=[]
    for i,s in enumerate(scenes):
        a,b=s["start"],s["end"];kind=s["kind"];uid=f"scene{i}";duration_s=b-a
        src=s.get("source_label","")
        if kind in {"hook","footage"} and s.get("media"):
            x=float(s.get("focus_x",.5))*100;y=float(s.get("focus_y",.5))*100
            parts.append(f'<video {d("shot"+str(i),a,b,0,"media")} data-media-start="{float(s.get("media_start",0)):.3f}" preload="auto" muted playsinline style="object-position:{x:.1f}% {y:.1f}%" src="{e(s["media"])}"></video>')
        theme="shade" if kind in {"hook","footage"} else ("dark" if kind=="diagram" else "blue")
        tag=f'<div class="tag">{e(s["kicker"])}</div>'
        if kind=="hook":
            content=head("DID YOU",195)+head("KNOW?!",222,"yellow")
        elif kind=="stat":
            content=tag+head(s["headline"],136)
            if "ratio" in s and abs(s["ratio"]*10-round(s["ratio"]*10))<.01:
                # Original NanoWater dot visual: exact rounded ratio, unless
                # author explicitly specifies an alternate bar presentation.
                dots=int(round(s["ratio"]*10)); content+='<div class="dots">'+''.join(f'<i class="orb" style="background:{"#ffea35" if k<dots else "#89cafa"}"></i>' for k in range(10))+'</div>'
            content+=f'<div class="stat-value">{e(s["stat"])}</div><div class="sub">{e(s["stat_context"])}</div>'
        elif kind=="paper":
            content=f'<div class="note"><div class="tag">{e(s["kicker"])}</div><h2>{e(s["headline"])}</h2>'
            content+=(f'<img src="{e(s["media"])}" alt="Research source excerpt">' if s.get("media") else '<div class="mock">SOURCE IMAGE — TEST ONLY</div>')+'</div>'
        elif kind=="compare":
            content=tag+head(s["headline"],126)+'<div class="compare">'
            for x in s["items"]:
                content+='<figure>'+(f'<img src="{e(x["media"])}" alt="{e(x["label"])}">' if x.get("media") else '<div class="mock">PRODUCT PHOTO</div>')+f'<figcaption>{e(x["label"])}</figcaption></figure>'
            content+='</div>'
        elif kind in {"product","diagram"}:
            content=tag+head(s["headline"],132)+(f'<img class="product-photo" src="{e(s["media"])}" alt="Verified visual">' if s.get("media") else '<div class="mock">VERIFIED VISUAL</div>')
        else:
            # The original hard-cut typography foreground, with emphasized final line.
            text=s["headline"];first,last=(text.rsplit(" ",1) if " " in text else ("",text))
            content=tag+(head(first,160) if first else "")+head(last,180,"yellow")
        frame=content if kind=="paper" else f'<div class="hero">{content}</div>'
        parts.append(f'<div {d(uid,a,b,3,theme)}>{frame}</div>')
        if src:parts.append(f'<div {d("cite"+str(i),a,b,5)}><div class="cite"><span>{e(src)}</span></div></div>')
        enter=a+min(.07,duration_s*.1)
        if kind=="paper":
            animation.append(f'tl.fromTo("#{uid} .note",{{scale:.86,rotation:-5,y:110,opacity:0}},{{scale:1,rotation:-2,y:0,opacity:1,duration:.28,ease:"power4.out"}},{enter:.4f});')
        else:
            animation.append(f'tl.fromTo("#{uid} .tag",{{x:-85,opacity:0}},{{x:0,opacity:1,duration:.16,ease:"expo.out"}},{enter:.4f});' if kind!="hook" else "")
            animation.append(f'tl.fromTo("#{uid} .fat,#{uid} .stat-value",{{scale:.75,y:28,opacity:0}},{{scale:1,y:0,opacity:1,duration:{min(.24,duration_s*.33):.3f},stagger:.035,ease:"back.out(1.5)"}},{enter:.4f});')
            if kind=="stat" and "ratio" in s and abs(s["ratio"]*10-round(s["ratio"]*10))<.01: animation.append(f'tl.from("#{uid} .orb",{{scale:.5,opacity:0,stagger:.035,duration:.16,ease:"power2.out"}},{enter+.1:.4f});')
            if kind=="stat":animation.append(f'tl.from("#{uid} .sub",{{opacity:0,y:18,duration:.20,ease:"sine.out"}},{enter+.2:.4f});')
            if kind=="compare":animation.append(f'tl.from("#{uid} figure",{{x:90,opacity:0,stagger:.09,duration:.24,ease:"power4.out"}},{enter+.09:.4f});')
            if kind in {"product","diagram"}:animation.append(f'tl.from("#{uid} .product-photo",{{scale:.86,opacity:0,duration:.3,ease:"power3.out"}},{enter+.09:.4f});')
        if i:
            # Exact 160ms swipe used by recovered NanoWater; fast, not a slow dissolve.
            start=a-.08
            parts.append(f'<div {d("whip"+str(i),start,start+.16,6,"whip")} data-layout-ignore><div></div></div>')
            animation.append(f'tl.fromTo("#whip{i} div",{{xPercent:-130}},{{xPercent:130,duration:.16,ease:"power2.inOut"}},{start:.4f});')
    for i,c in enumerate(captions):
        parts.append(f'<div {d("cap"+str(i),c["start"],c["end"],7,"cap")}><div>{e(c["text"]).replace("|","<br>")}</div></div>')
        animation.append(f'tl.fromTo("#cap{i} div",{{scale:.9,y:12}},{{scale:1,y:0,duration:.14,ease:"power3.out"}},{c["start"]:.4f});')
    end=duration-2
    brand=f'<img src="{e(logo)}" alt="Official Melon logo">' if logo else '<div class="fat">STYLE TEST</div>'
    parts.append(f'<div {d("outro",end,duration,3,"end")}><div class="hero">{brand}<p>{"NOT FOR PUBLICATION" if test else "Know your food."}</p></div></div>')
    animation.append(f'tl.from("#outro .hero",{{opacity:0,scale:.86,duration:.35,ease:"power3.out"}},{end:.4f});')
    if narration:parts.append(f'<audio id="audio" data-start="0" data-duration="{(duration if narration.startswith("mixed-") else duration-2):.6f}" data-track-index="8" src="{e(narration)}" data-volume="1"></audio>')
    if music:parts.append(f'<audio id="music" data-start="0" data-duration="{duration:.6f}" data-track-index="9" src="{e(music)}" data-volume=".12"></audio>')
    if test:parts.append(f'<div {d("test",0,duration,11)}><div class="testmark">TECHNICAL PREVIEW — NOT FOR PUBLICATION</div></div>')
    html='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=1080,height=1920"><script src="gsap.min.js"></script><style>'+css+'</style></head><body><main id="root" data-start="0" data-composition-id="main" data-width="1080" data-height="1920" data-duration="'+str(duration)+'">'+"".join(parts)+'</main><script>window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});'+"".join(animation)+'window.__timelines.main=tl;</script></body></html>'
    (project/"index.html").write_text(html,encoding="utf-8")
