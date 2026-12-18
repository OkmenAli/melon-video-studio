"""Melon studio: private, single-host durable queue; no publishing API."""
import argparse, datetime as dt, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, time, uuid, wave
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Toronto')
LICENSE = 'https://pixabay.com/service/license-summary/'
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
    if not isinstance(scenes,list) or not 5<=len(scenes)<=12: raise Blocked('Use 5–12 scenes')
    for i,s in enumerate(scenes):
        if not isinstance(s,dict): raise Blocked('Invalid scene')
        for k,n in [('narration',240),('visual',200),('headline',70),('editing',300)]: safe_text(s.get(k),n,k)
        if len(s['narration'].split())>25: raise Blocked('Scene narration too long')
        q=s.get('query'); owned=s.get('owned_asset')
        if bool(q)==bool(owned): raise Blocked('Choose one of query or owned_asset')
        safe_text(q or owned,100,'asset selector')
        if not isinstance(s.get('source_ids'),list) or not s['source_ids'] or any(x not in ids for x in s['source_ids']): raise Blocked('Scene must reference verified sources')
        if s.get('stat') is not None: safe_text(s['stat'],35,'statistic')
        for k in ('focus_x','focus_y'):
            v=s.get(k,.5)
            if isinstance(v,bool) or not isinstance(v,(float,int)) or not 0<=v<=1: raise Blocked('Invalid crop focus')
        if s.get('transition','fade') not in ('fade','cut'): raise Blocked('Invalid transition')
    if r.get('narration_script')!=' '.join(s['narration'] for s in scenes): raise Blocked('Narration script must equal scene narration joined with spaces')
    if not 65<=len(r['narration_script'].split())<=155: raise Blocked('Narration should be 65–155 words')
    if r.get('research_verified') is not True: raise Blocked('Research verification required')
    if r.get('ai_disclosure') is not True: raise Blocked('Synthetic narration disclosure required')
    if r.get('style') == 'did_you_know_v2':
        if not scenes[0]['narration'].lower().startswith('did you know'):
            raise Blocked('Start with Did you know?!')
        if not 7<=len(scenes)<=12: raise Blocked('Upbeat style requires 7–12 scenes')
        for scene in scenes:
            if scene.get('transition')!='cut': raise Blocked('Upbeat style requires hard cuts')
            if scene.get('query') and not scene.get('required_tags'): raise Blocked('Explicit relevant footage tags required')
            for field in ('required_tags','exclude_tags'):
                tags=scene.get(field,[])
                if not isinstance(tags,list) or len(tags)>16 or any(not isinstance(t,str) or not t.strip() or len(t)>40 for t in tags): raise Blocked('Invalid footage tag constraint')
    return r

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

def words(text):
    # Clause-aware chunks, actual audio measured for each cue.
    chunks=[]
    for sentence in re.split(r'(?<=[.!?;])\s+',text.strip()):
        w=sentence.split()
        while w:
            n=min(8,len(w)); chunks.append(' '.join(w[:n])); w=w[n:]
    return chunks

def timed_cues(tokens, seconds):
    # Kokoro English token timestamps; never estimate timing from word count.
    chunks=[]; words=[]; start=None; end=None
    for token in tokens:
        txt=str(getattr(token,'text',''))
        a=getattr(token,'start_ts',None); b=getattr(token,'end_ts',None)
        if not txt: continue
        if a is None or b is None:
            if txt.strip() and re.search(r'\w',txt): raise Blocked('Narration word alignment unavailable')
            if words: words[-1]+=txt
            continue
        a=max(0,min(seconds,float(a))); b=max(a,min(seconds,float(b)))
        if start is None: start=a
        end=b
        words.append(txt+str(getattr(token,'whitespace','') or ''))
        joined=''.join(words).strip()
        if (len(joined.split())>=4 and getattr(token,'whitespace','')) or re.search(r'[.!?]$',joined):
            if end>start: chunks.append((start,end,joined))
            words=[]; start=None
    if words and start is not None and end>start: chunks.append((start,end,''.join(words).strip()))
    if not chunks or any(e<=a for a,e,_ in chunks): raise Blocked('No accurate narration timestamps')
    return chunks

class Voice:
    def __init__(self,cfg):
        # No credit-based voice services. Local weights must already be cached.
        os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
        try:
            from kokoro import KPipeline
            import soundfile, numpy
            self.pipe=KPipeline(lang_code='a'); self.sf=soundfile; self.np=numpy
        except Exception: raise Blocked('Local Kokoro voice/model unavailable; install and cache locally first')
        self.cfg=cfg; self.voice=cfg.get('voice','af_heart'); self.speed=float(cfg.get('speed',1.08))
    def synth_timed(self,text,path,hook=False):
        # Whole-scene synthesis for continuous prosody; free local cached voice.
        try:
            speed=float(self.cfg.get('energetic_speed',1.16))
            voice=self.cfg.get('energetic_voice',self.voice)
            results=list(self.pipe(text,voice=voice,speed=max(1.0,min(1.3,speed+(.04 if hook else 0)))))
            if len(results)!=1 or results[0].audio is None or not results[0].tokens:
                raise Blocked('Continuous narration with timestamps unavailable')
            result=results[0]; samples=self.np.asarray(result.audio)
            if samples.size==0: raise Blocked('Empty narration')
            self.sf.write(str(path),samples,24000)
            seconds=len(samples)/24000
            cues=timed_cues(result.tokens,seconds)
            norm=lambda t: ''.join(re.findall(r'\w+',t.casefold()))
            if norm(' '.join(t for _,_,t in cues))!=norm(text):
                raise Blocked('Narration alignment text mismatch; spell out numerals and abbreviations')
            return seconds,cues
        except Blocked: raise
        except Exception: raise Blocked('Energetic local narration or timestamp extraction failed')
    def synth(self,text,path):
        try:
            a=[x.audio for x in self.pipe(text,voice=self.voice,speed=self.speed) if x.audio is not None]
            if not a: raise ValueError()
            self.sf.write(str(path),self.np.concatenate([self.np.asarray(x) for x in a]),24000)
        except Exception: raise Blocked('Local narration failed')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): raise Blocked('Unexpected redirect from media provider')

def web_bytes(url,limit):
    try:
        with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'MelonStudio/1.0'}),timeout=30) as f:
            b=f.read(limit+1)
            if len(b)>limit: raise Blocked('Provider response too large')
            return b
    except Blocked: raise
    except Exception: raise Temporary('Pixabay request failed; check credentials/network/rate limit')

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
        for p in sorted(list((self.shared/'Requests').glob('*.json'))+list((self.shared/'Requests'/'V2').glob('*.json'))):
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
    def asset(self,s,j,seconds,work,n):
        if s.get('owned_asset'):
            entry=self.cfg.get('owned_assets',{}).get(s['owned_asset'])
            if not entry or not entry.get('rights') or not entry.get('source') or entry.get('genuine') is not True: raise Blocked('Owned footage rights/provenance missing')
            p=inroot(self.private,entry['file']); sha=hashfile(p)
            if duration(p)<seconds or not self.reserve_footage('owned:'+s['owned_asset'],sha,j): raise Blocked('Owned footage too short or previously used')
            return p,dict(id='owned:'+s['owned_asset'],sha256=sha,source=entry['source'],rights=entry['rights'])
        key=os.environ.get('PIXABAY_API_KEY'); q=s['query']
        if not key: raise Blocked('PIXABAY_API_KEY missing')
        cache=self.private/'cache'/(digest(q.encode())+'.json')
        if cache.exists() and time.time()-cache.stat().st_mtime<86400: data=read(cache)
        else:
            data=json.loads(web_bytes('https://pixabay.com/api/videos/?'+urlencode({'key':key,'q':q,'video_type':'film','safesearch':'true','per_page':20}),2_000_000)); atomic(cache,data)
        terms=set(re.findall(r'\w+',q.lower()))-{'and','the','a','of','in','on','with','video'}
        for h in data.get('hits',[]):
            raw_tags=h.get('tags','').lower()
            tags=set(re.findall(r'\w+',raw_tags))
            tag_match=lambda t: bool(re.search(r'(?<!\w)'+re.escape(t.lower())+r'(?!\w)',raw_tags))
            if s.get('required_tags') and not any(tag_match(t) for t in s['required_tags']): continue
            if any(tag_match(t) for t in s.get('exclude_tags',[])): continue
            if any(tag_match(t) for t in ('3d','animation','animated','cartoon','illustration','ai generated','ai-generated')): continue
            aid='pixabay:'+str(h['id'])
            if h.get('type')!='film' or not terms.intersection(tags) or float(h.get('duration',0))<seconds or self.db.execute('SELECT 1 FROM footage WHERE asset_id=?',(aid,)).fetchone(): continue
            v=h.get('videos',{}); choices=[v.get(x,{}) for x in ['large','medium','small']]
            for c in choices:
                u=c.get('url',''); parsed=urlsplit(u)
                if parsed.scheme!='https' or parsed.hostname!='cdn.pixabay.com' or parsed.username or parsed.password or not 0<int(c.get('size',0))<=120_000_000 or min(c.get('width',0),c.get('height',0))<720: continue
                p=work/f'clip-{n}.mp4'; p.write_bytes(web_bytes(u,120_000_000)); sha=hashfile(p)
                if duration(p)>=seconds and self.reserve_footage(aid,sha,j):
                    return p,dict(id=aid,sha256=sha,source=h.get('pageURL'),creator=h.get('user'),rights=LICENSE,tags=h.get('tags'))
        raise Blocked('No unique relevant licensed footage candidate for: '+q)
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

def stamp(t):
    cs=round(t*100); return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'
def ass_text(t):
    # Prevent override tag injection and hard line breaking from request text.
    return str(t).replace('\\','／').replace('{','(').replace('}',')').replace('\n',' ').replace('\r',' ')
def dialogue(style,start,end,text):
    return f'Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{text}\n'
def subtitle_file(path,scene,cues,seconds,source,fixture=False):
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Head,DejaVu Sans,75,&H00FFFFFF,&H00FFFFFF,&H00111111,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,8,95,180,225,1
Style: Caption,DejaVu Sans,58,&H00FFFFFF,&H00FFFFFF,&H00111111,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,85,180,430,1
Style: Source,DejaVu Sans,34,&H00FFFFFF,&H00FFFFFF,&H00111111,&H90000000,0,0,0,0,100,100,0,0,1,3,1,2,85,180,285,1
Style: Stat,DejaVu Sans,110,&H0091F06C,&H00FFFFFF,&H00111111,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,5,95,180,0,1
Style: Test,DejaVu Sans,45,&H00FFFFFF,&H00FFFFFF,&H00111111,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,8,85,180,110,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    upbeat=scene.get('_upbeat',False)
    head_effect=r'{\fscx85\fscy85\t(0,170,\fscx100\fscy100)}' if upbeat else r'{\fad(100,90)}'
    out=header+dialogue('Head',0,min(seconds,2.8) if upbeat else seconds,head_effect+ass_text(scene['headline']))
    if scene.get('stat'): out+=dialogue('Stat',0.25,seconds,r'{\fad(200,90)\fscx85\fscy85\t(0,250,\fscx100\fscy100)}'+ass_text(scene['stat']))
    for start,end,txt in cues: out+=dialogue('Caption',start,end,ass_text(txt))
    out+=dialogue('Source',0,seconds,ass_text(source[:110]))
    if fixture: out+=dialogue('Test',0,seconds,'TECHNICAL TEST • DO NOT PUBLISH')
    path.write_text(out,encoding='utf-8')

def concat_wave(paths,dest):
    # Normalize each phrase to a consistent PCM format; preserve measured durations.
    offset=0; cues=[]
    with wave.open(str(dest),'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000)
        for raw,txt in paths:
            normalized=raw.with_suffix('.pcm.wav')
            ff('-i',raw,'-ac','1','-ar','24000','-c:a','pcm_s16le',normalized)
            with wave.open(str(normalized),'rb') as f:
                pcm=f.readframes(f.getnframes()); t=f.getnframes()/24000
                if t<0.15: raise Blocked('Narration cue too short')
                out.writeframes(pcm); cues.append((offset,offset+t,txt)); offset+=t
            # Short inter-phrase gap. Keep subtitle track blank during gap.
            out.writeframes(b'\0'*2880); offset+=.06
        out.writeframes(b'\0'*4800); offset+=.1
    return offset,cues

def ff_local(work,*args):
    p=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],cwd=work,capture_output=True,text=True,timeout=300)
    if p.returncode: raise Blocked('FFmpeg render failed: '+p.stderr[-400:].replace(str(work),'[work]'))

def check_video(p):
    info=probe(p); streams=info['streams']; v=next((s for s in streams if s['codec_type']=='video'),{}); a=next((s for s in streams if s['codec_type']=='audio'),{})
    d=float(info['format']['duration'])
    from fractions import Fraction
    if (v.get('width'),v.get('height'),v.get('codec_name'),v.get('pix_fmt'))!=(1080,1920,'h264','yuv420p') or Fraction(v.get('avg_frame_rate','0/1'))!=30 or a.get('codec_name')!='aac' or not 30<=d<=80: raise Blocked('Video format/duration failed QC')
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
    validate(r); work=work.resolve(); work.mkdir(parents=True,exist_ok=True)
    if not fixture:
        logo=inroot(studio.private,studio.cfg.get('brand_logo','logo.png'))
        voice=Voice(studio.cfg)
    sources={s['id']:s for s in r['sources']}
    segments=[]; assets=[]; total=0
    for i,scene in enumerate(r['scenes']):
        upbeat=r.get('style')=='did_you_know_v2'
        scene=dict(scene,_upbeat=upbeat)
        narration=work/f'narration-{i}.wav'
        if upbeat and not fixture:
            seconds,cues=voice.synth_timed(scene['narration'],narration,hook=i==0)
        else:
            inputs=[]
            for q,txt in enumerate(words(scene['narration'])):
                out=work/f'voice-{i}-{q}.wav'
                if fixture:
                    ff('-f','lavfi','-i',f'sine=frequency={360+i*30}:sample_rate=24000','-t',str(max(1.0,len(txt.split())*.4)),'-af','volume=0.6',out)
                else: voice.synth(txt,out)
                inputs.append((out,txt))
            seconds,cues=concat_wave(inputs,narration)
        # Frame-align duration to avoid cumulative concat drift.
        seconds=round((int(seconds*30)+1)/30,6)
        if seconds<1.5 or seconds>12: raise Blocked('Scene narration duration outside 1.5–12 seconds')
        total+=seconds
        if fixture:
            inp=['-f','lavfi','-i',f'testsrc2=size=540x960:rate=30:duration={seconds+0.1}']; prov={'id':f'fixture:{i}','rights':'Synthetic test pattern only, not licensed footage'}
        else:
            src,prov=studio.asset(scene,j,seconds,work,i); inp=['-i',str(src)]
        assets.append(prov)
        ass=work/f'scene-{i}.ass'
        subtitle_file(ass,scene,cues,seconds,'Source: '+sources[scene['source_ids'][0]]['title'],fixture)
        seg=work/f'segment-{i}.mp4'
        x=float(scene.get('focus_x',.5)); y=float(scene.get('focus_y',.5))
        filters=f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-ow)*{x}:(ih-oh)*{y},setsar=1,fps=30,eq=brightness=-0.12:contrast=1.05,subtitles={ass.name}'
        if scene.get('transition','fade')=='fade': filters+=',fade=t=in:st=0:d=0.10'
        ff_local(work,*inp,'-i',narration,'-vf',filters,'-map','0:v:0','-map','1:a:0','-af','apad,alimiter=limit=0.90','-t',str(seconds),'-c:v','libx264','-preset','ultrafast' if fixture else 'fast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','1','-b:a','128k',seg)
        segments.append(seg)
    if not 28<=total<=78: raise Blocked(f'Narration total {total:.1f}s outside 28–78 seconds before outro')
    outro=work/'outro.mp4'; outro_ass=work/'outro.ass'
    subtitle_file(outro_ass,{'headline':'TECHNICAL TEST' if fixture else 'KNOW YOUR FOOD.'},[],2,'Not for publication' if fixture else 'Follow @themelon.app',fixture)
    bg=['-f','lavfi','-i','color=c=0x10281b:s=1080x1920:r=30:d=2']
    aud=['-f','lavfi','-i','anullsrc=r=48000:cl=mono']
    if fixture:
        ff_local(work,*bg,*aud,'-vf',f'subtitles={outro_ass.name}','-map','0:v','-map','1:a','-t','2','-c:v','libx264','-preset','ultrafast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','1',outro)
    else:
        ff_local(work,*bg,'-loop','1','-i',logo,*aud,'-filter_complex',f'[1:v]scale=460:460:force_original_aspect_ratio=decrease[logo];[0:v][logo]overlay=(W-w)/2:(H-h)/2,subtitles={outro_ass.name}[v]','-map','[v]','-map','2:a','-t','2','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','1',outro)
    segments.append(outro)
    manifest=work/'concat.txt'; manifest.write_text(''.join(f"file '{s.name}'\n" for s in segments),encoding='utf-8')
    video=work/'video.mp4'
    ff_local(work,'-f','concat','-safe','1','-i',manifest,'-c:v','copy','-af','loudnorm=I=-16:TP=-2:LRA=7','-c:a','aac','-ar','48000','-ac','1','-b:a','128k','-movflags','+faststart',video)
    qc=check_video(video)
    return {'job_id':j,'title':r['title'],'topic':r['topic'],'status':'fixture_not_publishable' if fixture else 'review','publishable':False,'sha256':hashfile(video),'duration':qc['duration'],'caption':r['caption']+'\n\n'+' '.join(r['hashtags'])+('' if fixture else '\n\nAI-generated narration.'),'hashtags':r['hashtags'],'sources':r['sources'],'assets':assets,'qc':qc,'created_at':now(),'ai_disclosure':'Synthetic narration; disclose when appropriate' if not fixture else 'Synthetic test pattern/audio only','editing_instructions':r['editing_instructions'],'style':r.get('style','classic')}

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
