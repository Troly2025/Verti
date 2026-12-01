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
BASE='4bb906a86f3fd98defe629c45ca91583e560ce6d'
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

POST='927870153743820_122156319879188514'
REEL='3246159102382330'
WEB='https://verti.ch/articles/sccr49-thong-qua-chuong-trinh-nghi-su-quyen-tac-gia/'
SHARE='https://www.facebook.com/permalink.php?story_fbid=pfbid036YQkM6DeiFGNq8FkSRtdwvCjGJyVKgiyRQAS2MKL7ggPqRHXyWPUHmGEBQeBjP5Yl&id=61585655446351'
MSG='Đọc bài đầy đủ trên Facebook / Read the full article on Facebook: '+SHARE
def run():
 global TOKEN
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context.')
 e=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(e.get('before')==BASE and e.get('after')==os.environ.get('GITHUB_SHA') and not e.get('forced'),'Wrong action push.')
 cfg=json.loads(Path('.github/releases/wipo-sccr49-article-comment.json').read_text())
 check(cfg['base']==BASE and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==cfg['script_sha256'],'Pinned script changed.')
 if sys.argv[1:]==['--check']:return
 TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',TOKEN),'Page token missing or malformed.')
 me=graph('GET','me',fields='id,name')
 check(me.get('id')==PAGE and me.get('name')==NAME,'Wrong Page, no write.')
 post=graph('GET',POST,fields='id,is_published,message')
 check(post.get('id')==POST and post.get('is_published') is True and WEB in post.get('message',''),'Wrong article, no write.')
 video=graph('GET',REEL,fields='id,description,permalink_url')
 canon=Q.urljoin('https://www.facebook.com',video.get('permalink_url') or '')
 check(str(video.get('id'))==REEL and WEB in video.get('description','') and canon.rstrip('/')=='https://www.facebook.com/reel/'+REEL,'Wrong Reel or unverified Meta permalink, no write.')
 print('META_REEL_PERMALINK '+canon,flush=True)
 inv=graph('GET',REEL+'/comments',fields='id,message,from')
 items=inv.get('data')
 check(isinstance(items,list) and not inv.get('paging',{}).get('next'),'Incomplete comment inventory, no write.')
 match=[v for v in items if Q.parse_qs(Q.urlsplit(SHARE).query)['story_fbid'][0] in (v.get('message') or '') or POST.split('_')[-1] in (v.get('message') or '') or '/share/p/' in (v.get('message') or '')]
 if match:
  check(len(match)==1 and match[0].get('message')==MSG and str(match[0].get('from',{}).get('id'))==PAGE,'Existing Facebook article link; no duplicate.')
  cid=str(match[0]['id']);mode='existing'
 else:
  cid=str(graph('POST',REEL+'/comments',params={'message':MSG}).get('id',''));mode='published'
 check(re.fullmatch(r'[0-9]{5,24}(?:_[0-9]{5,24}){0,2}',cid),'Comment ID not confirmed; do not replay.')
 print('COMMENT_ID '+cid,flush=True)
 checked=graph('GET',cid,fields='id,message,from')
 check(str(checked.get('id'))==cid and checked.get('message')==MSG and str(checked.get('from',{}).get('id'))==PAGE,'Comment readback unverified; do not replay.')
 print('COMMENT_PROOF '+json.dumps(dict(comment_id=cid,status=mode,share=SHARE,reel=canon,post=POST)),flush=True)
if __name__=='__main__':
 try:run()
 except Abort as exc:print(str(exc),file=sys.stderr);sys.exit(1)
 except Exception as exc:print('Internal '+type(exc).__name__+'. No replay without checking writes.',file=sys.stderr);sys.exit(1)
