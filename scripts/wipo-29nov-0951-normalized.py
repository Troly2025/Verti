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
BASE='77040566669cb3136fae4599eb6d879a03fc7e0b'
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
ROOT=Path('wipo-29nov-0951-full')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def public_exact(path,expected):
 for i in range(4):
  for tag in ('','?release=wipo-29nov-0951','?release=wipo-29nov-0951-verified'):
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
 m+=['','Ảnh AI minh họa, không phải ảnh tư liệu. / AI-generated illustration, not a documentary image.']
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
def video(a,article_id,article):
 global REEL,CURRENT_WEB
 slug=a['slug']; CURRENT_WEB='https://verti.ch/articles/'+slug+'/'
 REEL=ROOT/(slug+'.mp4')
 if not REEL.exists():return
 state={'slug':slug}
 try:
  vs=ask('GET',GRAPH+PAGE+'/videos?'+Q.urlencode({'limit':100,'fields':'id,description,permalink_url'}),'duplicate clip preflight',headers={'Authorization':'Bearer '+TOKEN}).get('data')
  check(isinstance(vs,list),'Cannot verify existing video list')
  check(not any(CURRENT_WEB in str(x.get('description','')) or a['source']['url'] in str(x.get('description','')) for x in vs),'Matching clip already exists; no video writes')
  is_o=slug.startswith('innow')
  caption=a['summary']['vi']+'\nBài trên Verti: '+CURRENT_WEB+'\nBài dài Facebook: '+article+'\nGiọng đọc tổng hợp. Hình minh họa AI, không phải ảnh tư liệu.\nNguồn / Source: '+a['source']['url']+' · '+('1/10/2026' if is_o else '24/11/2026')
  rid=begin_upload('me/video_reels','Reel');state['reel_id']=rid
  print('REEL_RECEIPT '+slug+' '+rid,flush=True)
  ack=graph('POST','me/video_reels',params={'upload_phase':'finish','video_state':'PUBLISHED','video_id':rid,'title':('Hạn nộp khảo sát thị trường Việt Nam' if is_o else 'SpaceX ở Arizona: đất và điện'),'description':caption})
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
  engagement=False
  try:
   engagement=any(x.get('permission')=='pages_manage_engagement' and x.get('status')=='granted' for x in graph('GET','me/permissions').get('data',[]))
  except Abort:pass
  if engagement:
   for key,node,target in [('reel_comment',rid,article),('article_comment',article_id,link)]:
    try:state[key+'_id']=backlinks(node,{'article':target});state[key]='verified'
    except Abort as e:state[key]='unverified';state[key+'_error']=str(e)
  else:state['comment']='blocked_permission_not_verified_links_in_caption'
 except Abort as e:state['error']=str(e)
 print('WIPO_VIDEO_PROOF '+json.dumps(state),flush=True)
def run():
 global TOKEN
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 m=json.loads(Path('.github/releases/wipo-29nov-0951-normalized.json').read_text())
 for n,h in m['files'].items():check(digest(Path(n).read_bytes())==h,'Input hash mismatch')
 rows=json.loads((ROOT/'batch.json').read_text())[::-1]
 check(len(rows)==2 and all(0<len(message(a))<18000 for a in rows),'Bad batch')
 for path,h in m['website'].items(): public_exact(path,h)
 if sys.argv[1:]==['--check']: return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Invalid token format')
 me=graph('GET','me',fields='id,name')
 check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Facebook Page')
 f='id,message,permalink_url'
 posts=ask('GET',GRAPH+PAGE+'/published_posts?'+Q.urlencode({'limit':100,'fields':f}),'Facebook duplicate check',headers={'Authorization':'Bearer '+TOKEN})
 existing=posts.get('data')
 check(isinstance(existing,list) and len(existing)>0,'Cannot preflight Page feed')
 verified=[]
 for a in rows:
  slug=a['slug']; msg=message(a)
  matches=[x for x in existing if any(t in str(x.get('message') or '') for t in ('https://verti.ch/articles/'+slug+'/',a['title']['vi'],a['source']['url']))]
  if matches:
   if len(matches)==1 and matches[0].get('message')==msg:
    id=confirm_id(matches[0]['id']);verified.append((a,id,read_post(slug,id,msg,'existing_verified')))
   else:print('WIPO_DUPLICATE_GUARD '+slug,flush=True)
   continue
  photo=Path('src'+a['images'][0]['src'])
  check(photo.suffix=='.jpg' and photo.stat().st_size<2000000,'Invalid image')
  boundary='VertiProof29Nov'+slug[:10]
  head=(f'--{boundary}\r\nContent-Disposition: form-data; name="published"\r\n\r\nfalse\r\n--{boundary}\r\nContent-Disposition: form-data; name="source"; filename="{photo.name}"\r\nContent-Type: image/jpeg\r\n\r\n').encode()
  up=graph('POST',PAGE+'/photos',body=head+photo.read_bytes()+f'\r\n--{boundary}--\r\n'.encode(),ctype='multipart/form-data; boundary='+boundary)
  photo_id=number(up.get('id'))
  params={'message':msg,'published':'true','attached_media':json.dumps([{'media_fbid':photo_id}])}
  id=confirm_id(graph('POST',PAGE+'/feed',params=params).get('id'))
  print('WIPO_WRITE_RECEIPT '+slug+' '+id,flush=True)
  for i in range(3):
   try:verified.append((a,id,read_post(slug,id,msg,'published')));break
   except Abort:
    if i==2:raise
    time.sleep(4)
 for a,id,url in verified:video(a,id,url)
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; check proof before any retry.',file=sys.stderr);sys.exit(1)
