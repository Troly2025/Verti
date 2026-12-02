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
BASE='90817cfdc27f05fda5bd0d1c8e1ed12aa8aea773'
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
ROOT=Path('wipo-1dec-subtitles-social')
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
def message(a):
 m=['(English below)','',a['title']['vi'],'',a['summary']['vi']]
 for lang in ('vi','en'):
  if lang=='en':m+=['','ENGLISH','',a['title']['en'],'',a['summary']['en']]
  for s in a['body'][lang]:m+=['',s['heading'],*s['paragraphs']]
 slug=a['slug']
 m+=['','Bài đầy đủ / Full article: https://verti.ch/articles/'+slug+'/','EN: https://verti.ch/en/articles/'+slug+'/','Nguồn / Source: '+a['source']['url']]
 m+=['',a['sync']['credit'],'(Trích nguồn '+a['sync']['source_name']+')']
 return '\n'.join(m)
def confirm_id(id):
 v=str(id)
 check(re.fullmatch(PAGE+r'_[0-9]{5,24}',v),'Unexpected post ID')
 return v
def read_post(slug,id,msg,kind):
 p=graph('GET',id,fields='id,is_published,message,permalink_url,attachments{media_type,type}')
 url=p.get('permalink_url','')
 u=Q.urlsplit(url)
 check(p.get('id')==id and p.get('is_published') is True and p.get('message')==msg and u.scheme=='https' and u.netloc in ('www.facebook.com','facebook.com','m.facebook.com'),'Article copy or link not verified; no retry')
 check(any(x.get('media_type') in ('photo','image') or x.get('type')=='photo' for x in p.get('attachments',{}).get('data',[])),'Article photo not verified; no retry')
 print('WIPO_PROOF '+json.dumps({'slug':slug,'article_id':id,'article':url,'status':kind}),flush=True)
 return url
def video_permalink(loc,id):
 if isinstance(loc,str):
  url=Q.urljoin('https://www.facebook.com',loc)
  p=Q.urlsplit(url)
  if p.scheme=='https' and p.netloc in ('www.facebook.com','facebook.com','m.facebook.com') and id in url and not re.search(r'[\s<>]',url):
   return url
 return 'https://www.facebook.com/reel/'+id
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
def verify_reel(id):
 stage={}
 for _ in range(12):
  try:
   stage=graph('GET',id,fields='id,status,permalink_url,length,description')
  except GraphError as err:
   if err.code in (100,33):time.sleep(5);continue
   raise
  status=stage.get('status',{})
  processing=status.get('processing_phase',{}).get('status')
  publish=status.get('publishing_phase',{}).get('status')
  video=status.get('video_status')
  if processing=='error' or publish=='error' or video=='error':
   raise Abort('Reel status reports processing or publishing error. No retry.')
  if str(stage.get('id'))==id and (publish=='complete' or (video=='ready' and publish not in ('not_started','in_progress'))) and 4<float(stage.get('length',0) or 0)<=60:
   check('Giọng đọc tổng hợp' in (stage.get('description') or '') and CURRENT_WEB in (stage.get('description') or ''),'Stored Reel description did not match. No retry.')
   return video_permalink(stage.get('permalink_url'),id)
  time.sleep(5)
 raise Abort('Reel finish was sent; no confirmed public status yet. Do not repost.')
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
def site_link(slug):return 'https://verti.ch/articles/'+slug+'/'
def site_comment(slug,key,node):return link_comment(slug,key,node,site_link(slug),'Đọc bài trên Verti / Read on Verti: ')
def fold(x):
 v=unicodedata.normalize('NFKD',str(x or '').lower()).replace('đ','d')
 return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in v if not unicodedata.combining(c))))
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


PAIRS=[
 ('sccr49-ba-diem-vuong-hiep-uoc-phat-song','122156415411188514','1639905211219045'),
 ('han-quoc-nguon-euv-tinh-the-25-diem','122156415603188514','2598830240594233'),
 ('iedm-2026-hoi-nghi-linh-kien-ban-dan','122156415927188514','1047237371725464')
]
def run():
 global TOKEN
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 expected=json.loads(Path('.github/releases/wipo-2dec-0630-links.json').read_text())
 check(expected['base']==BASE and expected['script_sha256']==digest(Path(__file__).read_bytes()),'Modified release')
 if sys.argv[1:]==['--check']:return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Wrong Page token')
 m=graph('GET','me',fields='id,name');check(m.get('id')==PAGE and m.get('name')==NAME,'Wrong Page')
 for slug,p,rid in PAIRS:
  post=PAGE+'_'+p; web=site_link(slug)
  try:
   a=graph('GET',post,fields='id,is_published,message')
   check(a.get('id')==post and a.get('is_published') is True and web in a.get('message',''),'Wrong article')
   v=graph('GET',rid,fields='id,description,permalink_url')
   url=Q.urljoin('https://www.facebook.com',v.get('permalink_url') or '')
   check(v.get('id')==rid and 'Verti • Lời bình tiếng Việt' in v.get('description','') and web in v.get('description','') and url.rstrip('/')=='https://www.facebook.com/reel/'+rid,'Wrong Reel')
   cs=graph('GET',post+'/comments',fields='id,message,from',params={'limit':100})
   check(isinstance(cs.get('data'),list) and not (cs.get('paging') or {}).get('next'),'Incomplete inventory')
   check(not any(re.search(r'facebook[.]com/(?:reel/|share/r/)',x.get('message','')) and url not in x.get('message','') for x in cs['data']),'Existing different Reel comment; no write')
   link_comment(slug,'long_post_reel_vi',post,url,'Xem Reel tiếng Việt / Watch the Vietnamese Reel: ')
  except Abort as e: print('BACKLINK_PENDING '+json.dumps({'slug':slug,'error':str(e)}),flush=True)
 slug=PAIRS[-1][0]; rid='2289431148299481'; web='https://verti.ch/en/articles/'+slug+'/'
 try:
  v=graph('GET',rid,fields='id,description,permalink_url,status,length')
  p=(v.get('status',{}).get('publishing_phase',{}) or {}).get('status')
  url=Q.urljoin('https://www.facebook.com',v.get('permalink_url') or '')
  check(v.get('id')==rid and 'Verti • English narration' in v.get('description','') and web in v.get('description','') and url.rstrip('/')=='https://www.facebook.com/reel/'+rid and p=='complete','Video receipt not matched')
  print('LATE_REEL_PROOF '+json.dumps({'slug':slug,'language':'en','id':rid,'url':url}),flush=True)
  link_comment(slug,'reel_en_verti',rid,web,'Read on Verti: ')
 except Abort as e: print('LATE_REEL_PENDING '+json.dumps({'slug':slug,'language':'en','id':rid,'error':str(e)}),flush=True)
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; do not replay without inspecting the receipts',file=sys.stderr);sys.exit(1)
