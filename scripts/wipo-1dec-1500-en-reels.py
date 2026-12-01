import datetime as DT,unicodedata,hashlib,json,os,re,sys,time,urllib.request as U,urllib.parse as Q,urllib.error as E
from pathlib import Path
VERSION='v24.0'
PAGE='927870153743820'
NAME='Tin tức công nghệ - sở hữu trí tuệ - thương mại thế giới'
SOURCE='https://www.wipo.int/en/web/scp/w/news/2026/patent-law-at-your-fingertips-wipo-launches-a-new-comparative-database'
TITLE='Đã công bố sáng chế, còn tính mới không?'
INTRO='WIPO mở cơ sở dữ liệu đối chiếu luật sáng chế giữa các nước'
REEL=Path('media-trial/wipo-patent-law-reel.mp4')
PHOTOS=[Path('media-trial')/f'wipo-luat-sang-che-{i}.png' for i in (1,2)]
BASE='b9585e396d03a83c4692151a9dde9262bfed0613'
GRAPH='https://graph.facebook.com/'+VERSION+'/'
TOKEN=''
class Abort(Exception): pass
class GraphError(Abort):
 def __init__(self,label,status,code,sub):
  self.code=code
  self.status=status
  super().__init__(f'{label}: HTTP {status}, code {code}, subcode {sub}')
class NoRedirect(U.HTTPRedirectHandler):
 def redirect_request(self,*a,**k): return None
opener=U.build_opener(NoRedirect())
def check(b,s):
 if not b: raise Abort(s)
def number(x):
 x=str(x)
 check(re.fullmatch(r'[0-9]{5,24}',x),'Unexpected ID format')
 return x
def postid(x):
 x=str(x)
 check(re.fullmatch(r'[0-9]{5,24}_[0-9]{5,24}',x),'Unexpected Page post ID format')
 return x
def ask(method,url,label,data=None,headers=None):
 try:
  with opener.open(U.Request(url,method=method,data=data,headers=headers or {}),timeout=25) as r:
   got=json.loads(r.read(2000000))
 except E.HTTPError as e:
  try:o=json.loads(e.read(100000)).get('error',{})
  except Exception:o={}
  o=o if isinstance(o,dict) else {}
  safe=lambda x:x if isinstance(x,int) else 0
  raise GraphError(label,e.code,safe(o.get('code')),safe(o.get('error_subcode'))) from None
 except (E.URLError,OSError,ValueError):
  raise Abort(f'{label}: response uncertain. Do not repeat a write; inspect the Page first.') from None
 check(isinstance(got,dict) and 'error' not in got,f'{label}: unexpected response')
 return got
def graph(method,edge,fields=None,params=None,body=None,ctype='application/x-www-form-urlencoded'):
 hdr={'Authorization':'Bearer '+TOKEN,'Accept':'application/json'}
 if method=='GET':
  query=dict(params or {}); query.update({'fields':fields} if fields else {})
  url=GRAPH+edge+('?' + Q.urlencode(query) if query else '')
  return ask(method,url,'GET '+edge,headers=hdr)
 if body is None:body=Q.urlencode(params or {}).encode()
 hdr['Content-Type']=ctype
 return ask(method,GRAPH+edge,'POST '+edge,body,hdr)
ROOT=Path('wipo-1dec-1500-en-reels')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def public_exact(path,expected):
 for i in range(4):
  for tag in ('','?release=wipo-1dec-0600','?release=wipo-1dec-0600-verified'):
   req=U.Request('https://verti.ch/'+path+tag,headers={'User-Agent':'curl/8.5.0','Accept-Encoding':'identity'})
   try:
    with U.urlopen(req,timeout=14) as r:
     u=Q.urlsplit(r.geturl())
     if not (u.scheme=='https' and u.netloc=='verti.ch' and u.path=='/'+path):continue
     raw=r.read(4000000)
     if digest(raw)==expected:return
     if path.endswith('/') and r.headers.get_content_type()=='text/html':
      # Permit only the exact insertion shape of the site's Cloudflare analytics beacon.
      # Compare the full remaining bytes, not just the headlines or links.
      raw,n_removed=re.subn(rb'<script type="module" src="https://static[.]cloudflareinsights[.]com/beacon[.]min[.]js/v[a-f0-9]+" integrity="sha512-[A-Za-z0-9+/<=>]+" data-cf-beacon=\x27[^<>\r\n]{1,250}\x27 crossorigin="anonymous"></script>\n(?=</body></html>\n?$)',b'',raw,count=1)
      if n_removed==1 and digest(raw)==expected:return
   except (OSError,ValueError):pass
  time.sleep(4)
 raise Abort('Live Verti proof mismatched: '+path)
def begin_upload(edge,label):
 res=graph('POST',edge,params={'upload_phase':'start'})
 id=number(res.get('video_id'))
 upload=res.get('upload_url')
 p=Q.urlsplit(upload or '')
 check(p.scheme=='https' and p.netloc=='rupload.facebook.com' and p.path.endswith('/'+id) and not p.query and not p.fragment,'Unexpected upload URL')
 raw=REEL.read_bytes()
 ans=ask('POST',upload,label+' binary upload',raw,{
  'Authorization':'OAuth '+TOKEN,'offset':'0','file_size':str(len(raw)),'Content-Type':'application/octet-stream'})
 check(ans.get('success') is True,label+' upload was not accepted.')
 print(label+' upload accepted, video '+id,flush=True)
 return id
def link_comment(slug,key,node,link,label):
 try:
  listed=graph('GET',node+'/comments',fields='id,message,from',params={'limit':100})
  check(isinstance(listed.get('data'),list) and not (listed.get('paging') or {}).get('next'),'Comment inventory incomplete; no write.')
  msg=label+link
  matches=[v for v in listed['data'] if link in str(v.get('message',''))]
  if matches:
   check(len(matches)==1 and matches[0].get('message')==msg and str(matches[0].get('from',{}).get('id'))==PAGE,'Existing matching link; no duplicate.')
   cid=str(matches[0]['id']); mode='existing'
  else:
   cid=str(graph('POST',node+'/comments',params={'message':msg}).get('id','')); mode='new'
  check(re.fullmatch(r'[0-9]{5,24}(?:_[0-9]{5,24}){0,2}',cid),'Comment ID not verified; no retry.')
  print('COMMENT_RECEIPT '+json.dumps(dict(slug=slug,key=key,node=node,id=cid,url=link,mode=mode)),flush=True)
  got=graph('GET',cid,fields='id,from,message')
  check(str(got.get('id'))==cid and str(got.get('from',{}).get('id'))==PAGE and got.get('message')==msg,'Comment readback not verified; no retry.')
  print('COMMENT_RESULT '+json.dumps(dict(slug=slug,key=key,node=node,id=cid,url=link,status='verified',mode=mode)),flush=True)
 except Abort as e:
  print('COMMENT_RESULT '+json.dumps(dict(slug=slug,key=key,node=node,url=link,status='unverified_or_blocked',error=str(e))),flush=True)
def inventory(edge,fields,span):
 result=[];after=None;floor=DT.datetime.fromisoformat(span).date(); old=False
 for n in range(10):
  pr={'limit':60,'fields':fields}
  if after:pr['after']=after
  page=ask('GET',GRAPH+PAGE+'/'+edge+'?'+Q.urlencode(pr),'inventory '+edge,headers={'Authorization':'Bearer '+TOKEN})
  group=page.get('data');check(isinstance(group,list),'Cannot read '+edge)
  result+=group
  for item in group:
   d=str(item.get('created_time',''))[:10]
   if re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',d) and DT.date.fromisoformat(d)<floor:old=True
  pg=page.get('paging') or {}
  if not pg.get('next') or old:return result,True
  cur=(pg.get('cursors') or {}).get('after')
  check(isinstance(cur,str) and cur and cur!=after,'Pagination could not be verified')
  after=cur
 return result,False

MARK='Verti • English narration'
def public_reel(rid,cap):
 for _ in range(13):
  try:r=graph('GET',rid,fields='id,status,permalink_url,description,length')
  except GraphError as e:
   if e.code in (33,100):time.sleep(4);continue
   raise
  st=r.get('status') or {}
  pub=(st.get('publishing_phase') or {}).get('status')
  if pub=='error' or st.get('video_status')=='error':raise Abort('Reel failed processing; do not replay.')
  if r.get('id')==rid and r.get('description')==cap and 20<float(r.get('length',0))<60 and (pub=='complete' or (st.get('video_status')=='ready' and pub not in ('not_started','in_progress'))):
   url=Q.urljoin('https://www.facebook.com',r.get('permalink_url') or '')
   check(url.rstrip('/')=='https://www.facebook.com/reel/'+rid,'Not a Meta-returned Reel permalink.')
   return url
  time.sleep(4)
 raise Abort('Reel pending after submission; do not replay.')
def log(kind,s,**extra):print(kind+' '+json.dumps(dict(slug=s,**extra)),flush=True)
def run():
 global TOKEN,REEL
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 m=json.loads(Path('.github/releases/wipo-1dec-1500-en-reels.json').read_text())
 for fn,h in m['files'].items():check(digest(Path(fn).read_bytes())==h,'Input hash mismatch')
 rows=json.loads((ROOT/'batch.json').read_text())
 check(len(rows)==6 and len({r['slug'] for r in rows})==6,'Bad batch size')
 check(all(re.fullmatch(r'https://www\.facebook\.com/permalink[.]php[?]story_fbid=pfbid[A-Za-z0-9]+&id=61585655446351',r['facebook']) for r in rows),'Article links not verified in batch')
 if sys.argv[1:]==['--check']:return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Invalid token format')
 me=graph('GET','me',fields='id,name')
 check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Page')
 videos,done=inventory('videos','id,created_time,description,permalink_url','2026-12-01')
 check(done and videos,'Cannot establish publication coverage, no writes')
 for a in rows:
  s=a['slug'];rid=None
  try:
   p=a['path'];public_exact(p,a['sha256'])
   web='https://verti.ch/'+p
   vi='https://verti.ch/articles/'+s+'/'
   post=graph('GET',a['article_id'],fields='id,is_published,message')
   check(post.get('id')==a['article_id'] and post.get('is_published') is True and web in post.get('message',''),'Bilingual article not matched, no write')
   src=graph('GET',a['reel_vi'],fields='id,description')
   check(src.get('id')==a['reel_vi'] and vi in src.get('description',''),'Vietnamese Reel not matched, no write')
   cap=MARK+'\n\n'+a['title']+'\n\n'+a['summary']+'\n\nFull article: '+web+'\nSynthetic narration; archival or illustrative images.\n'+a['credit']+'\nSource: '+a['source']+(' · '+a['date'] if a['date'] else '')
   existing=[r for r in videos if web in (r.get('description') or '') and (MARK in (r.get('description') or '') or 'English narration' in (r.get('description') or ''))]
   check(len(existing)<=1,'Multiple matches, do not write')
   if existing:rid=number(existing[0].get('id'));mode='reconciled'
   else:
    REEL=ROOT/(s+'.mp4')
    rid=begin_upload('me/video_reels','EN Reel')
    log('EN_REEL_RECEIPT',s,reel_id=rid)
    ack=graph('POST','me/video_reels',params={'upload_phase':'finish','video_state':'PUBLISHED','video_id':rid,'title':a['title']+' | English narration','description':cap})
    check(ack.get('success') is True,'Finish uncertain; do not replay')
    mode='published'
   vlink=public_reel(rid,cap)
   log('EN_REEL_PROOF',s,reel_id=rid,reel=vlink,mode=mode)
   link_comment(s,'en_reel_verti',rid,web,'Read on Verti: ')
   link_comment(s,'en_reel_article',rid,a['facebook'],'Read the full Facebook article (English below Vietnamese): ')
  except Abort as exc:log('EN_REEL_BLOCKED',s,reel_id=rid,error=str(exc))
if __name__=='__main__':
 try:run()
 except Abort as exc:print(str(exc),file=sys.stderr);sys.exit(1)
 except Exception as exc:print('Internal '+type(exc).__name__+'; no replay without reading receipts',file=sys.stderr);sys.exit(1)
