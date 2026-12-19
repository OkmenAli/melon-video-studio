"""Evidence-first HyperFrames layouts. All media are caller-curated, never fabricated."""
from html import escape
from style_profiles import FORMATS
from pathlib import Path

def e(value):
    return escape(str(value),quote=True)

def clip(uid,a,b,track,classes=""):
    return f'id="{uid}" class="clip {classes}" data-start="{a:.6f}" data-duration="{b-a:.6f}" data-track-index="{track}"'

# Keep the actual labels, products, faces and actions in the center of the frame.
# The color palette is specified in DESIGN.md.
CSS=r"""
*{box-sizing:border-box;margin:0}body,main,.clip{width:1080px;height:1920px;overflow:hidden}
body,main{position:absolute;inset:0;background:#102717;font-family:Arial,sans-serif;color:white}
.clip{position:absolute;inset:0}
@font-face{font-family:MelonHead;src:url("headline-normal.woff2") format("woff2");font-weight:700;font-style:normal}
.media{object-fit:cover;z-index:0}
.overlay{z-index:3}
.content{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;box-sizing:border-box;padding:150px 100px 655px 75px;gap:28px;text-align:center}
.heading{font:700 84px/1.01 MelonHead,Arial,sans-serif;letter-spacing:-.02em;max-width:905px;overflow-wrap:anywhere;text-wrap:balance}
.video-overlay .content{align-items:flex-start;padding-top:150px}
.video-overlay .heading{font-size:74px;text-align:left;max-width:870px;align-self:flex-start;background:#102717;color:#fff;border-left:10px solid #f8e24b;padding:17px 24px 23px;box-shadow:0 7px 22px #0006}
.hook .heading{font-size:98px;max-width:870px;padding:22px 26px 26px;color:#102717;background:#f8e24b;border-left:10px solid #102717;box-shadow:0 6px 21px #0005}
.evidence{background:#fcfaf0;color:#102717}
.evidence .content{padding-top:128px;gap:24px;justify-content:center}
.evidence img{object-fit:contain;display:block;background:#fff}
.proof{max-width:870px;width:100%;height:810px}
.pair{display:flex;align-items:stretch;justify-content:center;gap:22px;width:905px}
.pair figure{width:438px;display:flex;flex-direction:column;align-items:center;gap:18px;min-width:0}
.pair img{width:100%;height:624px}
.pair figcaption{font:700 56px/1.08 MelonHead,Arial;max-width:425px;text-wrap:balance;overflow-wrap:anywhere}
.data{background:#102717;color:#fff}
.data .content{justify-content:center}
.value{font:700 196px/.99 MelonHead,Arial;color:#f8e24b;font-variant-numeric:tabular-nums;max-width:900px;overflow-wrap:anywhere;text-wrap:balance}
.context{max-width:850px;font:bold 46px/1.16 Arial;text-wrap:balance}
.reveal{background:#fcfaf0;color:#102717}
.reveal .content{justify-content:center}
.reveal .heading{font-size:112px}
.citation-layer{z-index:5;pointer-events:none}.citation{position:absolute;left:80px;right:115px;top:1575px;text-align:center}
.citation span{display:inline-block;background:#102717;color:white;font:bold 28px/1.25 Arial;padding:10px 18px;border-radius:5px;max-width:880px;text-wrap:balance;overflow-wrap:anywhere}
.caption{position:absolute;inset:auto 125px auto 65px;top:1290px;width:auto;height:auto;overflow:visible;z-index:7;display:flex;justify-content:center;align-items:flex-start;pointer-events:none}
.caption span{background:#102717;color:#fff;font:bold 58px/1.15 Arial;letter-spacing:-.03em;max-width:890px;display:inline-block;padding:14px 24px 17px;border-radius:12px;text-align:center;text-wrap:balance;overflow-wrap:anywhere}
.caption strong{color:#f8e24b}
.outro{background:#fcfaf0;color:#102717;z-index:3}
.outro .content{justify-content:center;padding:180px 120px 470px;gap:30px}
.outro img{max-width:810px;max-height:480px;object-fit:contain}
.outro .heading{font-size:80px}
.wipe{z-index:9;pointer-events:none;background:transparent}
.wipe i{display:block;width:100%;height:100%;background:#f8e24b;transform:skewX(-10deg)}
.testmark{position:absolute;z-index:20;top:42px;left:70px;background:#102717;color:white;padding:12px;font:bold 30px Arial}
.side_by_side .evidence .heading,.price_quiz .evidence .heading{font-size:84px}
.price_quiz .hook .heading{background:#102717;color:#f8e24b;border-left-color:#f8e24b;font-size:104px}
.local_story .video-overlay .heading{font-size:66px;background:#102717;color:white;border-left-color:#f8e24b}
.local_story .hook .heading{font-size:82px;background:#fcfaf0;color:#102717}
.physical_demo .video-overlay .heading{font-size:70px}
.documentary .data{background:#071b3b}
"""

def author_evidence(project,scenes,captions,duration,narration=None,music=None,logo=None,test=False,format=None):
    if format not in FORMATS: raise ValueError("Unsupported evidence-first format")
    parts=[]; anim=[]
    for i,s in enumerate(scenes):
        a,b=s["start"],s["end"]; span=b-a; k=s["kind"]; uid=f"scene{i}"
        headline=f'<div class="heading">{e(s["headline"])}</div>'
        src=s.get("source_label","")
        klass="video-overlay"
        inner=headline
        if k in {"hook","footage"}:
            if s.get("media"):
                pos=f'{float(s.get("focus_x",.5))*100:.1f}% {float(s.get("focus_y",.5))*100:.1f}%'
                parts.append(f'<video {clip("shot"+str(i),a,b,0,"media")} data-media-start="{float(s.get("media_start",0)):.4f}" style="object-position:{pos}" preload="auto" muted playsinline src="{e(s["media"])}"></video>')
            elif test:
                inner+= '<div class="context">TECHNICAL PLACEHOLDER</div>'
            else: raise ValueError("A genuine video is required")
            if k=="hook": klass+=" hook"
        elif k in {"product","paper","diagram","compare"}:
            klass="evidence"
            if k=="compare":
                items=[]
                for x in s["items"]:
                    photo=f'<img src="{e(x["media"])}" alt="Curated comparison item">' if x.get("media") else '<div>TEST PHOTO</div>'
                    items.append(f'<figure>{photo}<figcaption>{e(x["label"])}</figcaption></figure>')
                inner+='<div class="pair">'+''.join(items)+'</div>'
            else:
                inner+=f'<img class="proof" src="{e(s["media"])}" alt="Curated physical evidence">' if s.get("media") else '<div>TEST PROOF</div>'
        elif k=="stat":
            klass="data"; inner+=f'<div class="value">{e(s["stat"])}</div><div class="context">{e(s["stat_context"])}</div>'
        elif k=="reveal":
            klass="reveal"
        else: raise ValueError("Unsupported evidence scene")
        parts.append(f'<section {clip(uid,a,b,3,"overlay "+klass)}><div class="content">{inner}</div></section>')
        # Cite claims on actual evidence cards, unobtrusive in the opening and footage.
        if src and k not in {"hook","footage"}:
            parts.append(f'<div {clip("cite"+str(i),a,b,5,"citation-layer")}><div class="citation"><span>{e(src[:120])}</span></div></div>')
        t=a+min(.10,span*.12)
        # The hook is intentionally legible on frame 0; entrance adds emphasis,
        # not a blank title reveal. Other layouts enter with very short movement.
        if i==0:
            anim.append(f'tl.fromTo("#{uid} .heading",{{scale:.97}},{{scale:1,duration:.16,ease:"power3.out"}},{t:.4f});')
        else:
            anim.append(f'tl.from("#{uid} .heading",{{y:16,opacity:.92,duration:.15,ease:"power2.out"}},{t:.4f});')
        if k in {"product","paper","diagram","compare"}:
            anim.append(f'tl.from("#{uid} img",{{scale:.97,opacity:.85,duration:.19,stagger:.035,ease:"power3.out"}},{t:.4f});')
            if k=="compare":
                anim.append(f'tl.from("#{uid} figcaption",{{y:12,duration:.16,stagger:.05,ease:"sine.out"}},{t+.05:.4f});')
        if k=="stat":
            anim.append(f'tl.from("#{uid} .value",{{scale:.92,duration:.18,ease:"back.out(1.35)"}},{t:.4f});')
            anim.append(f'tl.from("#{uid} .context",{{y:12,opacity:.8,duration:.16,ease:"sine.out"}},{t+.04:.4f});')
        if i:
            # A deliberately brief cover transition, tuned to pace.
            w=.15 if format!="local_story" else .22; st=a-w/2
            parts.append(f'<div {clip("wipe"+str(i),st,st+w,6,"wipe")} data-layout-ignore><i></i></div>')
            anim.append(f'tl.fromTo("#wipe{i} i",{{xPercent:-130}},{{xPercent:130,duration:{w},ease:"power2.inOut"}},{st:.4f});')
    for i,c in enumerate(captions):
        a,b=c["start"],c["end"]; uid=f"cap{i}"
        # Highlight only numeric tokens, preserving the exact spoken text.
        import re
        text=' '.join(f'<strong>{e(w)}</strong>' if re.search(r"\d",w) else e(w) for w in c["text"].split())
        parts.append(f'<div {clip(uid,a,b,7,"caption")}><span>{text}</span></div>')
        anim.append(f'tl.from("#{uid} span",{{y:8,scale:.98,duration:{min(.11,(b-a)*.45):.3f},ease:"power2.out"}},{a:.4f});')
        # Timed clip ends guarantee no overlap, without dropping words.
    end=duration-1.2
    brand=f'<img src="{e(logo)}" alt="Official Melon logo">' if logo else '<div class="heading">STYLE TEST</div>'
    parts.append(f'<div {clip("outro",end,duration,3,"outro")}><div class="content">{brand}<div class="heading">{"NOT FOR PUBLICATION" if test else "Know your food."}</div></div></div>')
    anim.append(f'tl.from("#outro .content",{{scale:.97,duration:.21,ease:"power3.out"}},{end:.4f});')
    st=end-.08
    parts.append(f'<div {clip("outrowipe",st,st+.16,6,"wipe")} data-layout-ignore><i></i></div>')
    anim.append(f'tl.fromTo("#outrowipe i",{{xPercent:-130}},{{xPercent:130,duration:.16,ease:"power2.inOut"}},{st:.4f});')
    if narration:
        length=duration if narration.startswith("mixed-") else end
        parts.append(f'<audio id="audio" data-start="0" data-duration="{length:.6f}" data-track-index="8" src="{e(narration)}" data-volume="1"></audio>')
    if music: parts.append(f'<audio id="music" data-start="0" data-duration="{duration:.6f}" data-track-index="9" src="{e(music)}" data-volume=".10"></audio>')
    if test: parts.append(f'<div {clip("test",0,duration,11)}><div class="testmark">TECHNICAL PREVIEW — NOT FOR PUBLICATION</div></div>')
    out='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=1080,height=1920"><script src="gsap.min.js"></script><style>'+CSS+'</style></head><body><main id="root" class="'+e(format)+'" data-start="0" data-composition-id="main" data-width="1080" data-height="1920" data-duration="'+str(duration)+'">'+''.join(parts)+'</main><script>window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});'+''.join(anim)+'window.__timelines.main=tl;</script></body></html>'
    (Path(project)/"index.html").write_text(out,encoding="utf-8")
