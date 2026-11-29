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
BASE='c33b8fd4ecdb1493e6b9697f6c0464a54ceb918f'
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
ROOT=Path('wipo-29nov-0951-fb')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def public_exact(path,expected):
 req=U.Request('https://verti.ch/'+path,headers={'User-Agent':'Verti editorial verification'})
 with U.urlopen(req,timeout=18) as r:
  check(r.geturl()==req.full_url and digest(r.read(4000000))==expected,'Live Verti proof mismatched: '+path)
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
def run():
 global TOKEN
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context')
 push=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(push.get('before')==BASE and push.get('after')==os.environ['GITHUB_SHA'] and not push.get('forced'),'Wrong push')
 m=json.loads(Path('.github/releases/wipo-29nov-0951-fb.json').read_text())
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
 for a in rows:
  slug=a['slug']; msg=message(a)
  matches=[x for x in existing if any(t in str(x.get('message') or '') for t in ('https://verti.ch/articles/'+slug+'/',a['title']['vi'],a['source']['url']))]
  if matches:
   if len(matches)==1 and matches[0].get('message')==msg:read_post(slug,confirm_id(matches[0]['id']),msg,'existing_verified')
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
   try:read_post(slug,id,msg,'published');break
   except Abort:
    if i==2:raise
    time.sleep(4)
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; check proof before any retry.',file=sys.stderr);sys.exit(1)
