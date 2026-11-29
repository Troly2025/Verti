import hashlib,json,os,re,sys,time,urllib.request as U,urllib.parse as Q,urllib.error as E
from pathlib import Path
VERSION='v24.0'
PAGE='927870153743820'
NAME='Tin tức công nghệ - sở hữu trí tuệ - thương mại thế giới'
SOURCE='https://www.wipo.int/en/web/scp/w/news/2026/patent-law-at-your-fingertips-wipo-launches-a-new-comparative-database'
TITLE='Đã công bố sáng chế, còn tính mới không?'
INTRO='WIPO mở cơ sở dữ liệu đối chiếu luật sáng chế giữa các nước'
REEL=Path('media-trial/wipo-patent-law-reel.mp4')
PHOTOS=[Path('media-trial')/f'wipo-luat-sang-che-{i}.png' for i in (1,2)]
BASE='f22aa4289e11337bd09fe81fbab31d2186bb59a2'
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
  url=GRAPH+edge+('?' + Q.urlencode({'fields':fields}) if fields else '')
  return ask(method,url,'GET '+edge,headers=hdr)
 if body is None:body=Q.urlencode(params or {}).encode()
 hdr['Content-Type']=ctype
 return ask(method,GRAPH+edge,'POST '+edge,body,hdr)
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
def photos():
 out=[]
 for path in PHOTOS:
  b='wipo-verti-editorial-20261124'+str(len(out))
  head=(f'--{b}\r\nContent-Disposition: form-data; name="published"\r\n\r\nfalse\r\n'
   f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="{path.name}"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
  res=graph('POST',PAGE+'/photos',body=head+path.read_bytes()+f'\r\n--{b}--\r\n'.encode(),ctype='multipart/form-data; boundary='+b)
  out.append(number(res.get('id')))
 print('PHOTOS UPLOADED '+','.join(out),flush=True)
 return out
def attached(ids):
 return json.dumps([{'media_fbid':i} for i in ids],separators=(',',':'))
def getpost(id):
 return graph('GET',id,fields='id,from,is_published,message,permalink_url,attachments{media_type,type,target,subattachments{media_type,type,target}}')
def attachments(a):
 kinds=[]
 def get(b):
  if isinstance(b,dict):
   if isinstance(b.get('media_type'),str):kinds.append(b['media_type'])
   elif isinstance(b.get('type'),str):kinds.append(b['type'])
   for k in ('data','attachments','subattachments'):get(b.get(k))
  if isinstance(b,list):
   for i in b:get(i)
 get(a)
 return kinds
def finish_post(proof,id,msg,label):
 url=proof.get('permalink_url')
 p=Q.urlsplit(url or '')
 check(proof.get('id')==id and str(proof.get('from',{}).get('id'))==PAGE and proof.get('is_published') is True and proof.get('message')==msg and p.scheme=='https' and p.netloc in ('www.facebook.com','facebook.com','m.facebook.com'),'Publish attempted but readback did not match. No retry.')
 print('ARTICLE VERIFIED '+label+' '+id+' '+url,flush=True)
import datetime as dt
ROOT=Path('wipo-29nov-0853-fb')
def clean_source(url):
 p=Q.urlsplit(url)
 return (p.netloc.removeprefix('www.'),(p.path.removeprefix('/en').removeprefix('/fr').rstrip('/') + ('?' + p.query if 'serno=' in p.query else '')))
def pack_media(photos):
 return {f'attached_media[{i}]':json.dumps({'media_fbid':x},separators=(',',':')) for i,x in enumerate(photos)}
def make_message(a,reel):
 msg=a['article']
 if not reel: return msg
 return msg.rsplit('\n',1)[0]+'\nXem Reel / Watch the Reel: '+reel+'\n'+msg.rsplit('\n',1)[1]
def backlinks(reel_id,a):
 listed=graph('GET',reel_id+'/comments',fields='id,message,from')
 check(isinstance(listed.get('data'),list) and not listed.get('paging',{}).get('next'),'Reel comment list unverified.')
 link=a['article']
 matches=[v for v in listed['data'] if link in v.get('message','')]
 msg='Đọc bài đầy đủ / Read the full article: '+link
 if matches:
  check(len(matches)==1 and str(matches[0].get('from',{}).get('id'))==PAGE,'Existing Reel backlink found.')
  cid=str(matches[0]['id'])
 else:
  cid=str(graph('POST',reel_id+'/comments',params={'message':msg}).get('id',''))
 check(re.fullmatch(r'[0-9]{5,24}(?:_[0-9]{5,24}){0,2}',cid),'Reel backlink ID not verified.')
 got=graph('GET',cid,fields='id,from,message,parent')
 check(str(got.get('id'))==cid and str(got.get('from',{}).get('id'))==PAGE and link in got.get('message',''),'Reel backlink readback not verified.')
 return cid
def run_batch():
 global TOKEN,REEL,PHOTOS,TITLE,INTRO,SOURCE,CURRENT_WEB
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context.')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong action push.')
 m=json.loads(Path('.github/releases/wipo-29nov-0853-fb.json').read_text())
 for name,sha in m['sha256'].items():check(hashlib.sha256(Path(name).read_bytes()).hexdigest()==sha,'Media/content digest mismatch '+name)
 rows=json.loads((ROOT/'batch.json').read_text())
 check(len(rows)==2 and [a['slug'] for a in rows]==['soi-quang-loi-rong-do-axetilen-ap-suat','phosphate-dien-cuc-dong-nitrate-amoniac'],'Expected exact two reviewed stories.')
 if sys.argv[1:]==['--check']:return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(TOKEN, 'GitHub environment secret FACEBOOK_PAGE_ACCESS_TOKEN is empty.')
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'GitHub environment secret is not a raw Page token.')
 me=graph('GET','me',fields='id,name')
 check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Page, no writes.')
 feed=ask('GET',GRAPH+PAGE+'/published_posts?'+Q.urlencode({'limit':70,'fields':'id,message,permalink_url'}),'dedup Page feed',headers={'Authorization':'Bearer '+TOKEN})
 check(isinstance(feed.get('data'),list),'Cannot preflight Facebook recent publications.')
 seen=feed['data']
 videos=ask('GET',GRAPH+PAGE+'/videos?'+Q.urlencode({'limit':70,'fields':'id,description,permalink_url'}),'dedup Page videos',headers={'Authorization':'Bearer '+TOKEN})
 check(isinstance(videos.get('data'),list),'Cannot preflight recent video publications.')
 seen+=videos['data']
 engagement=False; permission='grant_not_confirmed'
 try:
  roles=graph('GET','me/permissions')
  engagement=any(w.get('permission')=='pages_manage_engagement' and w.get('status')=='granted' for w in roles.get('data',[]))
  permission='grant_confirmed' if engagement else 'grant_not_listed'
 except Abort:
  pass
 print('COMMENT_PRECHECK '+permission,flush=True)
 for a in rows:
  slug=a['slug']; CURRENT_WEB='https://verti.ch/articles/'+slug+'/'; SOURCE=a['source']['url']; TITLE=a['reel_title']; INTRO=a['article_title']
  f=ROOT/slug
  REEL=f/(slug+'.mp4'); PHOTOS=[Path(a['image'].lstrip('/')).relative_to('images')]; PHOTOS=[Path('src/images')/i for i in PHOTOS]
  status={'slug':slug,'comment_permission':permission,'comment':'not_attempted'}
  try:
   def public_read(url):
    for attempt in range(4):
     try:
      with U.urlopen(U.Request(url,headers={'User-Agent':'Verti WIPO verification'}),timeout=12) as resp:
       if resp.status==200:return resp.read()
     except (OSError,ValueError):
      time.sleep(3)
    raise Abort('Web prerequisite timed out. No writes.')
   for prefix in ('','/en'):
    url='https://verti.ch'+prefix+'/articles/'+slug+'/'
    raw=public_read(url).decode()
    check(url in raw and all('/images/'+p.name in raw for p in PHOTOS),'Web prerequisite missing. No writes.')
   for pic in PHOTOS:
    content=public_read('https://verti.ch/images/'+pic.name)
    check(hashlib.sha256(content).digest()==hashlib.sha256(pic.read_bytes()).digest(),'Live image digest mismatch. No writes.')
   token=clean_source(SOURCE)[1]
   if any(token in str(p.get('message','') or p.get('description','')) or INTRO in str(p.get('message','') or p.get('description','')) or CURRENT_WEB in str(p.get('message','') or p.get('description','')) for p in seen):
    raise Abort('Page already has this topic or source. No writes.')
   status['write_started']=True
   rid=begin_upload('me/video_reels','Reel')
   status['reel_id']=rid
   caption=a['reel_caption'] if engagement else a['reel_caption'].replace(' Đọc bài đầy đủ ở bình luận / Full article in the comments.','')
   res=graph('POST','me/video_reels',params={'upload_phase':'finish','video_state':'PUBLISHED','video_id':rid,'title':TITLE,'description':caption})
   check(res.get('success') is True,'Meta did not confirm Reel finish.')
   link=verify_reel(rid)
   status.update(reel_id=rid,reel=link)
   try:
    e=PAGE+'/video_stories'
    sid=begin_upload(e,'Story')
    a_story=graph('POST',e,params={'upload_phase':'finish','video_id':sid})
    if a_story.get('success') is True or a_story.get('post_id'):
     status.update(story_upload_id=sid,story_id=number(a_story.get('post_id')) if a_story.get('post_id') else '',story='accepted_unverified')
     try:
      for _ in range(4):
       found=False
       s=graph('GET',PAGE+'/stories')
       for row in s.get('data',[]):
        if status.get('story_id') and status['story_id']==str(row.get('post_id')) or sid==str(row.get('media_id')):
         url=row.get('url',''); p=Q.urlsplit(url)
         status['story']='published_meta' if str(row.get('status','')).lower()=='published' else 'listed_meta'
         status['meta_story_status']=row.get('status')
         if p.scheme=='https' and p.netloc in ('facebook.com','www.facebook.com','m.facebook.com'): status['story_url']=url
         found=True
         break
       if found:break
       time.sleep(3)
     except Abort:pass
   except Abort as err:
    status['story_error']=str(err)
    if 'uncertain' in str(err) or (isinstance(err,GraphError) and err.code in (4,17,32,613,190)):raise
   ids=photos()
   msg=make_message(a,None if engagement else link)
   post=graph('POST',PAGE+'/feed',params={'message':msg,'published':'true','attached_media':attached(ids)})
   id=postid(post.get('id'))
   status['article_id']=id
   proof=getpost(id)
   kinds=attachments(proof)
   check(sum(k in ('photo','image') for k in kinds)==1,'Article sent, one-image readback not confirmed. No retry.')
   finish_post(proof,id,msg,'PHOTO AND REEL')
   status['article']=proof['permalink_url'];status['image_ids']=ids;seen.append(proof)
   if not engagement:
    status['comment']='blocked_permission_not_verified_inline_link_retained'
   else:
    try:
     listed=graph('GET',id+'/comments',fields='id,message,from')
     check(isinstance(listed.get('data'),list) and not listed.get('paging',{}).get('next'),'Cannot rule out duplicate Reel comment; no comment write.')
     matching=[row for row in listed['data'] if link in row.get('message','')]
     if matching:
      check(len(matching)==1 and str(matching[0].get('from',{}).get('id'))==PAGE,'Existing Reel comment found; no duplicate write.')
      cid=str(matching[0]['id'])
     else:
      msgc='Xem video tóm tắt / Watch the video summary: '+link
      cid=str(graph('POST',id+'/comments',params={'message':msgc}).get('id',''))
     check(re.fullmatch(r'[0-9]{5,24}(?:_[0-9]{5,24}){0,2}',cid),'Comment result not confirmed; no retry.')
     checked=graph('GET',cid,fields='id,from,message,parent')
     check(str(checked.get('id'))==cid and str(checked.get('from',{}).get('id'))==PAGE and link in checked.get('message',''),'Comment readback not confirmed; no retry.')
     status.update(comment='verified_meta',comment_id=cid,comment_url=status['article']+'?comment_id='+cid.rsplit('_',1)[-1])
    except Abort as err:
     status.update(comment='not_verified_no_retry',comment_error=str(err))
    try:
     status['reel_backlink_id']=backlinks(rid,status)
     status['reel_backlink']='verified_meta'
    except Abort as err:
     status.update(reel_backlink='not_verified_no_retry',reel_backlink_error=str(err))

  except Abort as err:
   status['error']=str(err)
   print('WIPO_PROOF '+json.dumps(status,ensure_ascii=True,separators=(',',':')),flush=True)
   if 'uncertain' in str(err) or 'No retry' in str(err) or (isinstance(err,GraphError) and err.code in (4,17,32,613,190)):break
   continue
  print('WIPO_PROOF '+json.dumps(status,ensure_ascii=True,separators=(',',':')),flush=True)
if __name__=='__main__':
 try:run_batch()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception:print('Unexpected batch error. Check previously emitted proofs; do not repeat a write.',file=sys.stderr);sys.exit(1)
