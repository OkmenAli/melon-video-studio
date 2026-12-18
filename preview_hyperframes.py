"""Non-publishable visual composition test. No user footage, no factual claims."""
from pathlib import Path
import argparse
from hyperframes_render import author,hf
def main():
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--render",action="store_true")
    args=p.parse_args()
    project=args.output.resolve()
    scenes=[
      dict(kind="hook",start=0,end=1.8,kicker="MELON STYLE TEST",headline="Food stories, not filler.",source_label="Technical preview — no factual claim"),
      dict(kind="paper",start=1.8,end=4.5,kicker="RESEARCH",headline="SHOW THE EVIDENCE",source_label="Actual source excerpt required on production"),
      dict(kind="stat",start=4.5,end=7.4,kicker="DATA VISUAL",headline="A NUMBER WITH CONTEXT",stat="7 / 10",stat_context="Illustrative value only",ratio=.7,source_label="Illustrative graphic — not a research finding"),
      dict(kind="compare",start=7.4,end=10,kicker="SIDE BY SIDE",headline="COMPARE THE LABELS",items=[dict(label="PRODUCT A"),dict(label="PRODUCT B")],source_label="Actual product photos required on production"),
    ]
    captions=[dict(start=0,end=1.8,text="Did you know?!"),dict(start=2,end=4.4,text="Show the research."),dict(start=4.6,end=7.3,text="Make statistics clear."),dict(start=7.6,end=9.9,text="Show real products.")]
    author(project,scenes,captions,12,test=True)
    if args.render:
        print(hf(["lint","."],project))
        print(hf(["validate","."],project,600))
        print(hf(["inspect",".","--samples","10"],project,600))
        print(hf(["render",".","--output",project/"preview.mp4","--fps","30","--quality","draft","--strict","--no-best-effort"],project,1200))
if __name__=="__main__": main()
