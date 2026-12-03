import base64,datetime as DT,unicodedata,hashlib,json,os,re,sys,time,urllib.request as U,urllib.parse as Q,urllib.error as E
from pathlib import Path
VERSION='v24.0'
PAGE='927870153743820'
NAME='Tin tức công nghệ - sở hữu trí tuệ - thương mại thế giới'
BASE='104fc8df18df4dd16ea5c0a18902cba451576af1'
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
ROOT=Path('wipo-3dec-changsha-correction-social')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def public_exact(path,expected):
 for i in range(4):
  for tag in ('','?release=wipo-2dec-manual','?release=wipo-2dec-manual-verified'):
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
 if slug=='utm-city2city-tu-van-thanh-pho-9-12':
  m+=['','Đăng ký Zoom / Zoom registration:','16:00 VN / 10:00 Geneva: '+a['sources_extra'][0],'23:00 VN / 17:00 Geneva: '+a['sources_extra'][1]]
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
 root=Path('.github/releases')
 m=json.loads((root/'wipo-3dec-changsha-correction-social.json').read_text())
 patch=root/'wipo-3dec-changsha-correction-text.json'
 check(digest(patch.read_bytes())==m['text_sha256'],'Correction input differs')
 c=json.loads(patch.read_text()); check('Trường Sa' in c['old'] and 'Changsha, tỉnh Hồ Nam' in c['new'] and 'Trường Sa' not in c['new'],'Wrong correction text')
 if sys.argv[1:]==['--check']: return
 for path,h in m['website'].items(): public_exact(path,h)
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Invalid token format')
 me=graph('GET','me',fields='id,name'); check(me.get('id')==PAGE and bool(me.get('name')),'Wrong Facebook Page')
 target='927870153743820_122156600355188514'; fields='id,is_published,message,permalink_url,attachments{media_type,type,url}'
 x=graph('GET',target,fields=fields)
 check(x.get('id')==target and x.get('is_published') is True and x.get('message') in (c['old'],c['new']),'Unexpected published post content; do not overwrite')
 if x['message']!=c['new']:
  rr=graph('POST',target,params={'message':c['new']})
  check(rr.get('success') is True,'Edit receipt uncertain; verify before retrying')
 y=graph('GET',target,fields=fields)
 check(y.get('id')==target and y.get('is_published') is True and y.get('message')==c['new'],'Edited post content not verified')
 check(x.get('attachments')==y.get('attachments'),'Attachments changed; do not apply a second write')
 print('CHANGSHA_EDIT_PROOF '+json.dumps(dict(id=target,url=y['permalink_url'],status='edited_verified',attachments_preserved=True)),flush=True)
 cid='122156600355188514_1867332851124592'
 original='Đọc bài trên Verti / Read on Verti: https://verti.ch/articles/wipo-truong-sa-doi-moi-xep-hang-41/'
 edited=original.replace('wipo-truong-sa-doi-moi-xep-hang-41','wipo-changsha-ho-nam-doi-moi-xep-hang-41')
 try:
  prior=graph('GET',cid,fields='id,message,from')
  check(prior.get('id')==cid and str(prior.get('from',{}).get('id'))==PAGE and prior.get('message') in (original,edited),'Comment matched neither expected version; no write')
  if prior['message']!=edited:
   cr=graph('POST',cid,params={'message':edited})
   check(cr.get('success') is True,'Comment edit uncertain')
  confirm=graph('GET',cid,fields='message,from')
  check(confirm.get('message')==edited and str(confirm.get('from',{}).get('id'))==PAGE,'Comment edit not read back')
  print('CHANGSHA_COMMENT_PROOF '+cid,flush=True)
 except Abort as exc:
  print('CHANGSHA_COMMENT_PENDING '+str(exc),flush=True)
if __name__=='__main__':
 try:run()
 except Abort as e:print(str(e),file=sys.stderr);sys.exit(1)
 except Exception as e:print('Internal '+type(e).__name__+'; check receipts before retrying',file=sys.stderr);sys.exit(1)
