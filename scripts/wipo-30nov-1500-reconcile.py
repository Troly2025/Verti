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
BASE='18ecfdce9da02bc8ab08a2ae54d83f0f00dbcccf'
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
ROOT=Path('wipo-30nov-1500-meta')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def public_exact(path,expected):
 for i in range(4):
  for tag in ('','?release=wipo-30nov-0600','?release=wipo-30nov-0600-verified'):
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
def video(a,article_id,article):
 global REEL,CURRENT_WEB
 slug=a['slug']; CURRENT_WEB='https://verti.ch/articles/'+slug+'/'
 REEL=ROOT/(slug+'.mp4')
 if not REEL.exists():return
 state={'slug':slug}
 try:
  caption='(English below)\n\n'+a['summary']['vi']+'\n\n'+a['summary']['en']+'\nBài trên Verti: '+CURRENT_WEB+'\nGiọng đọc tổng hợp. Hình minh họa, không phải ảnh tư liệu.\nNguồn / Source: '+a['source']['url']+' · '+a['sync']['source_date']
  rid=begin_upload('me/video_reels','Reel');state['reel_id']=rid
  print('REEL_RECEIPT '+slug+' '+rid,flush=True)
  ack=graph('POST','me/video_reels',params={'upload_phase':'finish','video_state':'PUBLISHED','video_id':rid,'title':a['sync']['reel_title'],'description':caption})
  check(ack.get('success') is True,'Unconfirmed Reel finish; no retry')
  link=verify_reel(rid);state['reel']=link
  try:
   edge=PAGE+'/video_stories';sid=begin_upload(edge,'Story')
   state['story_upload_id']=sid
   ack=graph('POST',edge,params={'upload_phase':'finish','video_id':sid})
   check(ack.get('success') is True or ack.get('post_id'),'Story finish not confirmed')
   state['story']='accepted_unverified'
   if ack.get('post_id'):state['story_id']=number(ack['post_id'])
   for _ in range(3):
    st=graph('GET',PAGE+'/stories')
    match=next((r for r in st.get('data',[]) if str(r.get('media_id'))==sid or (state.get('story_id') and str(r.get('post_id'))==state['story_id'])),None)
    if match:
     state['story']='published_meta' if str(match.get('status','')).lower()=='published' else 'listed_meta'
     u=Q.urlsplit(match.get('url',''))
     if u.scheme=='https' and u.netloc in ('facebook.com','www.facebook.com','m.facebook.com'):state['story_url']=u.geturl()
     break
    time.sleep(2)
  except Abort as e:state['story_error']=str(e)
  site_comment(slug,'reel_verti',rid)
  print('COMMENT_RESULT '+json.dumps(dict(slug=slug,key='reel_facebook_article',node=rid,status='pending_independent_viewer_verification')),flush=True)
  link_comment(slug,'long_post_reel',article_id,link,'Xem video tóm tắt / Watch the video summary: ')

 except Abort as e:state['error']=str(e)
 print('WIPO_VIDEO_PROOF '+json.dumps(state),flush=True)
 return state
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
def matched(row,a):
 m=str(row.get('message') or row.get('description') or '')
 title=str(row.get('title') or '')
 fm=fold(m+' '+title)
 s=a['slug']
 if ('/articles/'+s+'/' in m or fold(a['title']['vi']) in fm or fold(a['title']['en']) in fm):return True
 src=a['source']['url'].split('?')[0].rstrip('/')
 if src in m and tuple(a['sync'].get('anchors',[])) and any(fold(y) in fm for y in a['sync']['anchors']):return True
 return any(all(fold(x) in fm for x in anchor) for anchor in a['sync'].get('anchor_pairs',[]))
def receipt(a,id,msg):
 for _ in range(3):
  try:return read_post(a['slug'],id,msg,'published')
  except Abort as e:last=e;time.sleep(3)
 raise last
def run():
 global TOKEN
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 m=json.loads(Path('.github/releases/wipo-30nov-1500-reconcile.json').read_text())
 for n,h in m['files'].items():check(digest(Path(n).read_bytes())==h,'Input hash mismatch')
 rows=json.loads((ROOT/'batch.json').read_text())
 check(len(rows)==2 and len({a['slug'] for a in rows})==2 and all(0<len(message(a))<18000 for a in rows),'Bad batch')
 if sys.argv[1:]==['--check']: return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Invalid token format')
 me=graph('GET','me',fields='id,name')
 check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Facebook Page')
 posts,done1=inventory('published_posts','id,created_time,message,permalink_url,attachments{media_type,type}', '2026-11-02')
 videos,done2=inventory('videos','id,created_time,description,title,permalink_url','2026-11-02')
 check(done1 and done2 and posts,'Cannot establish matching publication coverage, no writes')
 print('SYNC_INVENTORY '+json.dumps({'articles_scanned':len(posts),'videos_scanned':len(videos),'since':'2026-11-02'}),flush=True)
 def kind(p):
  a=p.get('attachments') or {}
  return {t.get('media_type') or t.get('type') for t in a.get('data',[])}
 checked=[]
 for a in rows:
  sl=a['slug']
  repost=[x for x in posts if matched(x,a) and not any('video' in str(k).lower() for k in kind(x))]
  clip=[x for x in videos if matched(x,a)]
  print('SYNC_PLAN '+json.dumps({'slug':sl,'article_matches':len(repost),'video_matches':len(clip),'article_example':(repost[0].get('permalink_url') if repost else None),'video_example':(clip[0].get('permalink_url') if clip else None)}),flush=True)
  if len(repost)>1 or len(clip)>1:
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'Ambiguous existing Page matches; no writes'}),flush=True);continue
  if a['sync']['backfill'] and (not repost or clip):
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'No uniquely identifiable article requiring a new Reel; no writes'}),flush=True);continue
  if bool(clip) and not repost:
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'Existing video without an identified article; reconcile before writing'}),flush=True);continue
  today=DT.datetime.now(DT.timezone.utc)
  if sl=='wipo-wto-senior-officials-2027' and today>=DT.datetime.fromisoformat('2026-11-30T22:59:00+00:00'):
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'Archived deadline expired, no publication'}),flush=True)
   continue
  try:
   for path in a['sync']['pages']:public_exact(path,m['website'][path])
  except Abort as e:
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':str(e)}),flush=True)
   continue
  prior='927870153743820_122156180145188514'
  if sl=='co2-tu-khong-khi-dien-phan-1000-gio':
   if len(repost)!=1 or repost[0].get('id')!=prior or clip:
    print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'Existing CO2 receipt or missing Reel not uniquely confirmed; no writes'}),flush=True);continue
   pid=confirm_id(prior)
   url=read_post(sl,pid,message(a),'reconciled_existing')
   checked.append((a,pid,url));continue
  if repost:
   print('SYNC_SKIP '+json.dumps({'slug':sl,'error':'Previously matching article preserved; no replacement'}),flush=True);continue
  checked.append((a,None,None))
 verified=[]
 for a,known_id,known_url in checked:
  if known_id:
   print('BACKFILL_EXISTING_ARTICLE '+json.dumps({'slug':a['slug'],'article_id':known_id,'article':known_url}),flush=True)
   verified.append((a,known_id,known_url))
   site_comment(a['slug'],'long_post_verti',known_id);continue
  sl=a['slug']; msg=message(a); photo=Path(a['sync']['photo'])
  try:
   check(photo.suffix=='.jpg' and photo.stat().st_size<1500000,'Invalid image')
   bound='VertiSync30Nov'+sl[:10]
   head=(f'--{bound}\r\nContent-Disposition: form-data; name="published"\r\n\r\nfalse\r\n--{bound}\r\nContent-Disposition: form-data; name="source"; filename="{photo.name}"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
   pr=graph('POST',PAGE+'/photos',body=head+photo.read_bytes()+f'\r\n--{bound}--\r\n'.encode(),ctype='multipart/form-data; boundary='+bound)
   pid=number(pr.get('id'))
   payload={'message':msg,'published':'true','attached_media':json.dumps([{'media_fbid':pid}])}
   post=confirm_id(graph('POST',PAGE+'/feed',params=payload).get('id'))
   print('WIPO_WRITE_RECEIPT '+sl+' '+post,flush=True)
   url=receipt(a,post,msg)
   verified.append((a,post,url))
   site_comment(sl,'long_post_verti',post)
  except Abort as e:
   print('SYNC_ERROR '+json.dumps({'slug':sl,'error':str(e)}),flush=True)
   if 'No retry' in str(e) or 'uncertain' in str(e) or isinstance(e,GraphError) and e.code in (4,17,32,613,190):break
 for a,post,url in verified:
  state=video(a,post,url) or {}
  if any(x in str(state) for x in ['code 4,','code 17,','code 32,','code 613,','code 190,']):break
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; inspect readback before repeating writes.',file=sys.stderr);sys.exit(1)
