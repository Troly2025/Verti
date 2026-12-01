import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
BASE='e0a01ada50a47dea3f206347ca30ec7b4491423f'
PAGE='927870153743820'
ROWS=[
 ('gian-hang-thuy-si-vietwater-2027','927870153743820_122156263833188514','1701364108040038','https://www.facebook.com/122155354473188514/posts/122156263833188514'),
 ('viet-nam-han-quoc-vkist-giai-doan-hai','927870153743820_122156263935188514','1467317388201041','https://www.facebook.com/122155354473188514/posts/122156263935188514')
]
def check(ok,msg):
 if not ok: raise ValueError(msg)
def run():
 check(os.environ.get('GITHUB_REPOSITORY')=='Troly2025/Verti' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','Wrong action context.')
 p=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
 check(p.get('before')==BASE and p.get('after')==os.environ.get('GITHUB_SHA') and not p.get('forced'),'Wrong action push.')
 conf=json.loads(Path('.github/releases/wipo-1dec-0600-links.json').read_text())
 for name,want in conf['sha256'].items():check(hashlib.sha256(Path(name).read_bytes()).hexdigest()==want,'Unexpected pinned file.')
 if sys.argv[1:]==['--check']: return
 check(not sys.argv[1:],'Unsupported arguments.')
 spec=importlib.util.spec_from_file_location('previous_guard','scripts/wipo-1dec-0200-meta.py')
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.TOKEN=os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN','').strip()
 check(re.fullmatch(r'[A-Za-z0-9_.|-]{20,4096}',m.TOKEN),'Page token missing.')
 check(m.graph('GET','me',fields='id').get('id')==PAGE,'Wrong Page.')
 for slug,post,reel,url in ROWS:
  try:
   web='https://verti.ch/articles/'+slug+'/'
   a=m.graph('GET',post,fields='id,is_published,permalink_url,message')
   check(a.get('id')==post and a.get('is_published') is True and a.get('permalink_url','').rstrip('/')==url and web in a.get('message',''),'Article linkage changed.')
   v=m.graph('GET',reel,fields='id,status,description,permalink_url')
   status=v.get('status',{})
   check(str(v.get('id'))==reel and web in v.get('description','') and (status.get('publishing_phase',{}).get('status')=='complete' or status.get('video_status')=='ready'),'Reel linkage changed.')
   m.link_comment(slug,'reel_facebook_article',reel,url,'Đọc bài đầy đủ trên Facebook / Read the full article on Facebook: ')
  except Exception as e: print('COMMENT_RESULT '+json.dumps({'slug':slug,'key':'reel_facebook_article','status':'blocked','error_class':type(e).__name__}),flush=True)
if __name__=='__main__':run()
