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
BASE='8fd16495d2a29bc4c99eb491c5e18042d6b05a2e'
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
ROOT=Path('wipo-11dec-0600-media')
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
COMMENT_BLOCKED=False
def link_comment(slug,key,node,link,label):
 global COMMENT_BLOCKED
 if COMMENT_BLOCKED:
  log('COMMENT_HELD',slug=slug,key=key,node=node,url=link,reason='comment_block_in_this_batch');return
 try:
  listed=graph('GET',node+'/comments',fields='id,message,from',params={'limit':100})
  check(isinstance(listed.get('data'),list) and not (listed.get('paging') or {}).get('next'),'Comment inventory incomplete; no write.')
  msg=label+link
  matches=[v for v in listed['data'] if link in str(v.get('message',''))]
  if matches:
   check(len(matches)==1 and str(matches[0].get('from',{}).get('id'))==PAGE,'Existing matching link; no duplicate.')
   cid=str(matches[0]['id']); mode='existing'
  else:
   cid=str(graph('POST',node+'/comments',params={'message':msg}).get('id','')); mode='new'
  check(re.fullmatch(r'[0-9]{5,24}(?:_[0-9]{5,24}){0,2}',cid),'Comment ID not verified; no retry.')
  print('COMMENT_RECEIPT '+json.dumps(dict(slug=slug,key=key,node=node,id=cid,url=link,mode=mode)),flush=True)
  got=graph('GET',cid,fields='id,from,message')
  check(str(got.get('id'))==cid and str(got.get('from',{}).get('id'))==PAGE and link in str(got.get('message') or ''),'Comment readback not verified; no retry.')
  print('COMMENT_RESULT '+json.dumps(dict(slug=slug,key=key,node=node,id=cid,url=link,status='verified',mode=mode)),flush=True)
 except Abort as e:
  if isinstance(e,GraphError) or 'uncertain' in str(e):COMMENT_BLOCKED=True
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

def log(kind,**row):print(kind+' '+json.dumps(row,ensure_ascii=False),flush=True)
def title_video(a,lang):
 global GRAPH
 old_graph=GRAPH
 GRAPH='https://graph.facebook.com/v26.0/'
 try:return _title_video(a,lang,old_graph)
 finally:GRAPH=old_graph
def _title_video(a,lang,old_graph):
 global REEL,CURRENT_WEB,GRAPH
 s=a['slug']; title=a['title'][lang]
 CURRENT_WEB='https://verti.ch/'+('en/' if lang=='en' else '')+'articles/'+s+'/'
 text=('Verti • English narration' if lang=='en' else 'Verti • Lời bình tiếng Việt')
 d=text+'\n\n'+title+'\n\n'+a['summary'][lang]+'\n\n'+CURRENT_WEB+'\nSynthetic narration / Giọng đọc tổng hợp. 3D ASL keyword illustrations, not a full translation / Minh họa từ khóa ASL, không phải bản dịch đầy đủ.\n'+'Hình ảnh / Visuals: '+a['footage_credit']+'\nSource: '+a['source']['url']
 REEL=ROOT/s/(lang+'.mp4')
 rid=begin_upload('me/video_reels','Reel '+lang)
 log('VIDEO_RECEIPT',slug=s,language=lang,id=rid)
 q=graph('POST','me/video_reels',params={'upload_phase':'finish','video_state':'PUBLISHED','video_id':rid,'title':title,'description':d,'is_ai_generated':'true'})
 check(q.get('success') is True,'Reel finish uncertain; do not replay')
 for _ in range(14):
  try:
   q=graph('GET',rid,fields='id,status,length,description,permalink_url')
  except GraphError as e:
   if (e.code==100 or e.code==33) and e.status in (400,404):time.sleep(3);continue
   raise
  v=q.get('status') or {};p=(v.get('publishing_phase') or {}).get('status')
  if v.get('video_status')=='error' or p=='error':raise Abort('Reel processing error; do not replay')
  if str(q.get('id'))==rid and q.get('description')==d and 20<float(q.get('length',0) or 0)<60 and (p=='complete' or (v.get('video_status')=='ready' and p not in ('not_started','in_progress'))):
   url=Q.urljoin('https://www.facebook.com',q.get('permalink_url') or '')
   check(url.rstrip('/')=='https://www.facebook.com/reel/'+rid,'Meta permalink missing')
   log('VIDEO_PROOF',slug=s,language=lang,id=rid,url=url,native_disclosure_request='submitted_true_unverified_ui')
   GRAPH=old_graph
   link_comment(s,'reel_'+lang+'_verti',rid,CURRENT_WEB,'Read on Verti: ' if lang=='en' else 'Đọc bài trên Verti: ')
   other='vi' if lang=='en' else 'en'
   other_url='https://verti.ch/'+('en/' if other=='en' else '')+'articles/'+s+'/'
   link_comment(s,'reel_'+lang+'_verti_'+other,rid,other_url,'Read on Verti in Vietnamese: ' if lang=='en' else 'Đọc bản tiếng Anh trên Verti: ')
   link_comment(s,'reel_'+lang+'_article',rid,a['native_post'],'Read the full article on Facebook: ' if lang=='en' else 'Đọc bài đầy đủ trên Facebook: ')
   link_comment(s,'reel_'+lang+'_self',rid,url,'Replay this Reel: ' if lang=='en' else 'Xem lại Reel này: ')
   link_comment(s,'long_reel_'+lang,a['post_id'],url,'Reel in English: ' if lang=='en' else 'Reel tiếng Việt: ')
   return rid
  time.sleep(3)
 raise Abort('Reel processing remains unverified')
def run():
 global TOKEN,REEL
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong job context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 m=json.loads(Path('.github/releases/wipo-11dec-0600-media.json').read_text())
 for f,h in m['files'].items():check(digest(Path(f).read_bytes())==h,'Modified release file')
 rows=json.loads((ROOT/'batch.json').read_text())
 check(len(rows)==2 and {a['slug'] for a in rows}=={'eu-50-trieu-euro-cong-cu-chip-luong-tu', 'laser-trumpf-dong-goi-chip-quang'},'Invalid scope')
 if sys.argv[1:]==['--check']:return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Invalid token format')
 me=graph('GET','me',fields='id,name');check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Facebook Page')
 vids=graph('GET',PAGE+'/videos',fields='id,created_time,description,permalink_url',params={'limit':12}).get('data')
 check(isinstance(vids,list) and bool(vids),'Incomplete recent video check, no write')
 for a in rows:
  s=a['slug']; post=confirm_id(a['post_id'])
  try:
   original=graph('GET',post,fields='id,is_published,message')
   check(str(original.get('id'))==post and original.get('is_published') is True and site_link(s) in original.get('message',''),'Existing Facebook article not matched')
   for path,h in m['website'].items():
    if s in path:public_exact(path,h)
   check(not any('/articles/'+s+'/' in str(x.get('description') or '') for x in vids),'Existing video needs reconciliation')
  except Abort as e:log('VIDEO_PENDING',slug=s,error=str(e));continue
  done={}
  for lang in ('vi','en'):
   if lang not in a['languages']:continue
   try:done[lang]=title_video(a,lang)
   except Abort as e:
    log('VIDEO_PENDING',slug=s,language=lang,error=str(e))
    if any(z in str(e).lower() for z in ('uncertain','unverified','do not replay')) or isinstance(e,GraphError) and e.code in (4,17,32,613,190):return
  site_comment(s,'long_post_verti',post)
  link_comment(s,'long_post_verti_en',post,'https://verti.ch/en/articles/'+s+'/','English on Verti: ')
  link_comment(s,'long_self',post,a['native_post'],'Bài gốc Facebook / Original Facebook post: ')
  if done.get('vi'):
   try:
    REEL=ROOT/s/'vi.mp4';edge=PAGE+'/video_stories';sid=begin_upload(edge,'Story VI');log('STORY_UPLOAD',slug=s,id=sid)
    ans=graph('POST',edge,params={'upload_phase':'finish','video_id':sid})
    check(ans.get('success') is True or ans.get('post_id'),'Story not confirmed; do not replay')
    log('STORY_RECEIPT',slug=s,status='accepted_unverified',id=str(ans.get('post_id') or ''),upload_id=sid)
   except Abort as e:log('STORY_PENDING',slug=s,error=str(e))
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; do not replay without checking the receipts',file=sys.stderr);sys.exit(1)


