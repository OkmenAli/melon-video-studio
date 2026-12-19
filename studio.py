"""Melon studio: private, single-host durable queue; no publishing API."""
import argparse, datetime as dt, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, time, uuid
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from style_profiles import STYLES, EVIDENCE_STYLE, beat_bounds, word_bounds, bounds, outro_seconds

TZ = ZoneInfo('America/Toronto')
CHECKS = ('footage_relevance','license_and_rights','no_watermarks','crop','subtitles','audio_pronunciation','claims_and_sources','branding','no_reused_footage','ai_disclosure')
class Blocked(Exception): pass
class Temporary(Exception): pass

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def day(): return dt.datetime.now(TZ).date().isoformat()
def digest(b): return hashlib.sha256(b).hexdigest()
def hashfile(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name('.'+p.name+'.'+uuid.uuid4().hex+'.tmp')
    t.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); os.replace(t,p)
def safe_text(x,n,field):
    if not isinstance(x,str) or not x.strip() or len(x)>n or any(ord(c)<32 and c not in '\n\t' for c in x): raise Blocked('Invalid '+field)
    return x.strip()
def source_url(u):
    p=urlsplit(u); return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password

def validate(r):
    if not isinstance(r,dict): raise Blocked('Request must be an object')
    for k,n in [('title',100),('topic',160),('caption',1900),('editing_instructions',1200)]: safe_text(r.get(k),n,k)
    if not isinstance(r.get('hashtags'),list) or len(r['hashtags'])>15 or any(not isinstance(t,str) or not re.fullmatch(r'#[\w]{1,60}',t) for t in r['hashtags']): raise Blocked('Invalid hashtags')
    if len(r['caption']+' '+ ' '.join(r['hashtags'])+'\n\nAI-generated narration.')>2200: raise Blocked('Caption exceeds 2200 characters')
    sources=r.get('sources'); ids=set()
    if not isinstance(sources,list) or not 1<=len(sources)<=12: raise Blocked('Provide verified sources')
    for s in sources:
        if not isinstance(s,dict): raise Blocked('Invalid source')
        for k,n in [('id',40),('title',160),('url',500),('supports',500),('accessed',30)]: safe_text(s.get(k),n,'source '+k)
        if s['id'] in ids or not source_url(s['url']): raise Blocked('Duplicate or invalid source URL/id')
        ids.add(s['id'])
        if s.get('verified') is not True: raise Blocked('Source not marked verified by researcher')
    scenes=r.get('scenes')
    lo,hi=beat_bounds(r)
    if not isinstance(scenes,list) or not lo<=len(scenes)<=hi: raise Blocked(f'Use {lo}–{hi} editorial beats')
    for i,s in enumerate(scenes):
        if not isinstance(s,dict): raise Blocked('Invalid scene')
        for k,n in [('visual',200),('headline',70),('editing',300)]: safe_text(s.get(k),n,k)
        if not isinstance(s.get('narration'),str) or len(s['narration'])>240: raise Blocked('Invalid narration')
        if len(s['narration'].split())>25: raise Blocked('Scene narration too long')
        if not isinstance(s.get('source_ids'),list) or not s['source_ids'] or any(x not in ids for x in s['source_ids']): raise Blocked('Scene must reference verified sources')
        if s.get('stat') is not None: safe_text(s['stat'],35,'statistic')
        for k in ('focus_x','focus_y'):
            v=s.get(k,.5)
            if isinstance(v,bool) or not isinstance(v,(float,int)) or not 0<=v<=1: raise Blocked('Invalid crop focus')
    if r.get('narration_script')!=' '.join(s['narration'] for s in scenes if s['narration']): raise Blocked('Narration script must equal scene narration joined with spaces')
    lo,hi=word_bounds(r)
    if not lo<=len(r['narration_script'].split())<=hi: raise Blocked(f'Narration should be {lo}–{hi} words; use natural measured timing')
    if r.get('research_verified') is not True: raise Blocked('Research verification required')
    if r.get('ai_disclosure') is not True: raise Blocked('Synthetic narration disclosure required')
    from hyperframes_render import validate_hf
    return validate_hf(r)

def identity(r):
    # Exact same script/topic is deduplicated irrespective of caption, formatting or supplied ID.
    norm=lambda x:' '.join(re.findall(r'\w+',x.casefold()))
    return digest((norm(r['narration_script'])).encode())[:32]

def run(args,timeout=300):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout)
    if p.returncode: raise Blocked(f'{Path(str(args[0])).name} failed ({p.returncode})')
    return p.stdout

def ff(*args,timeout=300): return run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],timeout)
def probe(p): return json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p]))
def duration(p): return float(probe(p)['format']['duration'])
def inroot(root,name):
    # Requests may select IDs, never arbitrary file paths; only trusted config paths resolved here.
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file(): raise Blocked('Private asset missing or outside asset root')
    return p

class Studio:
    def __init__(self,shared,private):
        self.shared=Path(shared).resolve(); self.private=Path(private).resolve()
        if self.private.is_relative_to(self.shared) or self.shared.is_relative_to(self.private): raise Blocked('Private runtime and synced folders must be separate')
        for d in ('Requests','Actions','Review','Completed','Failed','Receipts'): (self.shared/d).mkdir(parents=True,exist_ok=True)
        self.private.mkdir(parents=True,exist_ok=True); (self.private/'work').mkdir(exist_ok=True); (self.private/'cache').mkdir(exist_ok=True)
        cfg=self.private/'config.local.json'; self.cfg=read(cfg) if cfg.exists() else {}
        self.db=sqlite3.connect(self.private/'queue.sqlite',timeout=20)
        self.db.row_factory=sqlite3.Row
        self.db.executescript('''CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, request TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL DEFAULT 0, started_day TEXT, metadata TEXT, claim TEXT, confirmation TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS footage(asset_id TEXT PRIMARY KEY, sha TEXT UNIQUE NOT NULL, job_id TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(at TEXT NOT NULL, job_id TEXT, event TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS actions(action_id TEXT PRIMARY KEY, result TEXT NOT NULL);'''); self.db.commit()
        (self.shared/'Requests'/'HyperFrames').mkdir(exist_ok=True)
        # Preserve history and receipts; block all previously queued/reviewed legacy
        # variants without altering already scheduled/reserved publication records.
        with self.db:
            for row in self.db.execute("SELECT id,request,state FROM jobs WHERE state IN ('queued','review','ready','rendering')").fetchall():
                if read_json(row['request']).get('style') not in STYLES:
                    self.db.execute("UPDATE jobs SET state='failed',error='Legacy renderer disabled by founder' WHERE id=?",(row['id'],))
                    self.log(row['id'],'legacy renderer disabled')
    def log(self,j,msg): self.db.execute('INSERT INTO events VALUES(?,?,?)',(now(),j,msg))
    def submit(self,r):
        validate(r)
        if r.get("test_only"): raise Blocked("Technical fixture cannot enter production queue")
        j=identity(r)
        with self.db:
            c=self.db.execute('INSERT OR IGNORE INTO jobs(id,request,state) VALUES(?,?,?)',(j,canon(r),'queued'))
            if c.rowcount: self.log(j,'queued')
        return j
    def ingest(self):
        for p in sorted((self.shared/'Requests'/'HyperFrames').glob('*.json')):
            # Stable result keyed by file content; never delete cloud files.
            if p.stat().st_size>100_000: continue
            b=p.read_bytes(); k=digest(b); receipt=self.shared/'Receipts'/('request-'+k+'.json')
            if receipt.exists(): continue
            try: j=self.submit(json.loads(b)); result={'status':'accepted','job_id':j}
            except (Blocked,ValueError,TypeError,KeyError) as e: result={'status':'rejected','error':str(e)[:200]}
            atomic(receipt,result)
    def reserve_footage(self,aid,sha,j):
        try:
            with self.db: self.db.execute('INSERT INTO footage VALUES(?,?,?)',(aid,sha,j))
            return True
        except sqlite3.IntegrityError: return False
    def next_job(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            # Only one worker, local durable database. A stranded run blocks until explicit recovery.
            if self.db.execute("SELECT 1 FROM jobs WHERE state='rendering'").fetchone(): self.db.commit(); return None
            count=self.db.execute('SELECT count(*) FROM jobs WHERE started_day=?',(day(),)).fetchone()[0]
            if count>=min(10,int(self.cfg.get('max_daily',10))): self.db.commit(); return None
            row=self.db.execute("SELECT * FROM jobs WHERE state='queued' AND next_at<=? ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
            if row: self.db.execute("UPDATE jobs SET state='rendering',attempts=attempts+1,started_day=? WHERE id=?",(day(),row['id'])); self.log(row['id'],'rendering')
            self.db.commit(); return row
        except: self.db.rollback(); raise
    def work_once(self):
        self.ingest(); self.actions(); row=self.next_job()
        if row is None: return None
        j=row['id']; work=self.private/'work'/j; work.mkdir(exist_ok=True)
        try:
            meta=render(self,read_json(row['request']),j,work,fixture=False)
            with self.db:
                self.db.execute("UPDATE jobs SET state='review',metadata=? WHERE id=?",(canon(meta),j)); self.log(j,'rendered awaiting review')
            self.export(j,'Review',meta,work/'video.mp4')
        except Exception as e:
            # No exception traceback, provider URL/key or private path in public receipt.
            err=str(e)[:240] if isinstance(e,(Blocked,Temporary)) else 'Unexpected '+type(e).__name__
            retry=isinstance(e,Temporary) and row['attempts']<2
            state='queued' if retry else 'failed'
            with self.db:
                self.db.execute('UPDATE jobs SET state=?,error=?,next_at=? WHERE id=?',(state,err,time.time()+60*2**row['attempts'],j)); self.log(j,state+': '+err)
                # Failed work was never released; release reservations for retry only.
                if retry: self.db.execute('DELETE FROM footage WHERE job_id=?',(j,))
            atomic(self.shared/'Failed'/f'{j}.json',{'job_id':j,'status':state,'error':err})
        return j
    def export(self,j,folder,meta,video):
        d=self.shared/folder/j; d.mkdir(parents=True,exist_ok=True)
        target=d/'video.mp4'; tmp=d/('.video.'+uuid.uuid4().hex+'.tmp'); shutil.copyfile(video,tmp); os.replace(tmp,target)
        atomic(d/'metadata.json',meta) # commit marker written last; consumer verifies hash
    def actions(self):
        for p in sorted((self.shared/'Actions').glob('*.json')):
            if p.stat().st_size>20_000: continue
            try:
                a=read(p); k=digest(canon(a).encode()); receipt=self.shared/'Receipts'/('action-'+k+'.json')
                if receipt.exists(): continue
                result=self.action(a,k); atomic(receipt,result)
            except (Blocked,ValueError,KeyError,TypeError):
                atomic(self.shared/'Receipts'/('invalid-'+digest(p.read_bytes())+'.json'),{'status':'rejected','error':'Invalid action; check fields and state'})
    def action(self,a,k=None):
        k=k or digest(canon(a).encode()); j=a.get('job_id'); kind=a.get('action')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT result FROM actions WHERE action_id=?',(k,)).fetchone()
            if old: return read_json(old[0])
            row=self.db.execute('SELECT * FROM jobs WHERE id=?',(j,)).fetchone()
            if not row: raise Blocked('Unknown job')
            meta=read_json(row['metadata']) if row['metadata'] else None
            if kind in ('approve','reserve') and (not meta or meta.get('engine')!='hyperframes' or meta.get('style') not in STYLES or meta.get('style')!=read_json(row['request']).get('style')):
                raise Blocked('Only verified HyperFrames renders may be approved or reserved')
            if kind=='approve' and row['state']=='review':
                if not isinstance(a.get('checks'),dict) or any(a['checks'].get(c) is not True for c in CHECKS) or a.get('sha256')!=meta['sha256'] or not a.get('reviewer'): raise Blocked('All review checks and matching hash required')
                if hashfile(self.shared/'Review'/j/'video.mp4')!=meta['sha256']: raise Blocked('Review video hash mismatch')
                meta.update(status='ready',publishable=True,review={'reviewer':str(a['reviewer'])[:80],'at':now(),'checks':a['checks']}); self.export(j,'Completed',meta,self.shared/'Review'/j/'video.mp4')
                self.db.execute("UPDATE jobs SET state='ready',metadata=? WHERE id=?",(canon(meta),j)); result={'status':'ready','job_id':j}
            elif kind=='reserve' and row['state']=='ready':
                if a.get('sha256')!=meta['sha256'] or hashfile(self.shared/'Completed'/j/'video.mp4')!=meta['sha256']: raise Blocked('Hash mismatch')
                claim=uuid.uuid4().hex; self.db.execute("UPDATE jobs SET state='reserved',claim=? WHERE id=?",(claim,j)); result={'status':'reserved','job_id':j,'claim':claim}
            elif kind=='confirm' and row['state']=='reserved':
                if a.get('claim')!=row['claim'] or not a.get('metricool_id') or not isinstance(a.get('metricool_id'),str): raise Blocked('Matching claim and confirmed Metricool ID required')
                confirmation={'metricool_id':a['metricool_id'],'url':a.get('url'),'confirmed_at':now()}; self.db.execute("UPDATE jobs SET state='scheduled',confirmation=? WHERE id=?",(canon(confirmation),j)); result={'status':'scheduled','job_id':j,**confirmation}
            elif kind=='reject' and row['state']=='review':
                self.db.execute("UPDATE jobs SET state='failed',error='Rejected by reviewer' WHERE id=?",(j,)); result={'status':'rejected','job_id':j}
            else: raise Blocked('Action not allowed for current state; check Metricool before attempting again')
            self.log(j,kind); self.db.execute('INSERT INTO actions VALUES(?,?)',(k,canon(result)))
        return result

def read_json(s): return json.loads(s)

def check_video(p, min_duration=30, max_duration=80, expected_duration=None):
    info=probe(p); streams=info['streams']; v=next((s for s in streams if s['codec_type']=='video'),{}); a=next((s for s in streams if s['codec_type']=='audio'),{})
    d=float(info['format']['duration'])
    from fractions import Fraction
    if (v.get('width'),v.get('height'),v.get('codec_name'),v.get('pix_fmt'))!=(1080,1920,'h264','yuv420p') or Fraction(v.get('avg_frame_rate','0/1'))!=30 or a.get('codec_name')!='aac' or not min_duration-.04<=d<=max_duration+.04 or (expected_duration is not None and abs(d-expected_duration)>.15): raise Blocked('Video format/duration failed QC')
    run(['ffmpeg','-v','error','-xerror','-i',p,'-f','null','-'],timeout=300)
    pcm=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vn','-f','s16le','-ac','1','-ar','16000','-'],capture_output=True,timeout=300,check=True).stdout
    import array, math
    samples=array.array('h',pcm)
    if not samples: raise Blocked('No decoded audio')
    rms=math.sqrt(sum(s*s for s in samples)/len(samples))/32768
    peak=max(abs(s) for s in samples)/32768
    if rms<.008 or peak>=.999: raise Blocked('Audio silent or clipped')
    return {'width':1080,'height':1920,'fps':30,'video_codec':'h264','audio_codec':'aac','duration':round(d,3),'decode_ok':True,'audio_rms_dbfs':round(20*math.log10(rms),2),'audio_peak_dbfs':round(20*math.log10(peak),2)}

def render(studio,r,j,work,fixture=False):
    if fixture:
        raise Blocked("Legacy fixture disabled; use preview_hyperframes.py")
    validate(r)
    from hyperframes_render import render as render_hyperframes
    return render_hyperframes(studio,r,j,work.resolve())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shared',required=True); parser.add_argument('--private',required=True)
    sub=parser.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('submit'); s.add_argument('file')
    sub.add_parser('once'); w=sub.add_parser('worker'); w.add_argument('--poll',type=int,default=15)
    sub.add_parser('status')
    a=sub.add_parser('action'); a.add_argument('file')
    f=sub.add_parser('fixture'); f.add_argument('file')
    rec=sub.add_parser('recover'); rec.add_argument('job_id'); rec.add_argument('--worker-stopped',action='store_true',required=True)
    args=parser.parse_args(); st=Studio(args.shared,args.private)
    if args.cmd=='submit': print(st.submit(read(Path(args.file))))
    elif args.cmd=='once': print(st.work_once())
    elif args.cmd=='worker':
        while True:
            if st.work_once() is None: time.sleep(max(5,args.poll))
    elif args.cmd=='status':
        print(json.dumps([dict(r) for r in st.db.execute('SELECT id,state,attempts,started_day,error,confirmation FROM jobs ORDER BY rowid')],indent=2))
    elif args.cmd=='action': print(json.dumps(st.action(read(Path(args.file))),indent=2))
    elif args.cmd=='fixture':
        r=read(Path(args.file)); j='fixture-'+uuid.uuid4().hex[:12]; work=st.private/'work'/j
        m=render(st,r,j,work,True); atomic(work/'metadata.json',m); print(json.dumps(m,indent=2))
    elif args.cmd=='recover':
        with st.db:
            row=st.db.execute('SELECT state FROM jobs WHERE id=?',(args.job_id,)).fetchone()
            if not row or row['state']!='rendering': raise Blocked('Only stranded rendering jobs can be recovered')
            st.db.execute("UPDATE jobs SET state='queued', next_at=0 WHERE id=?",(args.job_id,)); st.db.execute('DELETE FROM footage WHERE job_id=?',(args.job_id,)); st.log(args.job_id,'manually recovered after worker stopped')

if __name__=='__main__':
    try: main()
    except Blocked as e: print('BLOCKED: '+str(e),file=sys.stderr); sys.exit(2)

