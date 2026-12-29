#!/usr/bin/env python3
"""Deterministic addition-only source staging. No upstream CMake context bytes bundled."""
import hashlib, json, os, pathlib, re, stat, sys, tempfile
CASES={
 'plasma-login-manager':('src/frontend/greeter/CMakeLists.txt',[
    '    rosemarylockstatus.cpp\n    rosemarylockstatus.h\n',
    '    qml/RosemaryLockCover.qml\n    qml/CoverLogic.js\n']),
 'plasma-nm':('libs/editor/CMakeLists.txt',['    PkgConfig::NETWORKMANAGER\n'])}
def require(x,msg):
 if not x: raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def unique_pairs(pairs):
 d={}
 for k,v in pairs:
  require(k not in d,'duplicate JSON field')
  d[k]=v
 return d
def is_sha(s):return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s)
def read_spec(path):
 require(path.is_file() and not path.is_symlink() and path.stat().st_size<=4096,'invalid contract size')
 j=json.loads(path.read_text('utf8'),object_pairs_hook=unique_pairs)
 require(set(j)=={'format','owner','path','pre_sha256','post_sha256','pre_size','post_size','insertions'} and j['format']=='rosemary-cmake-additions-only-v1','invalid contract schema')
 require(j['owner'] in CASES,'unexpected owner')
 name, additions=CASES[j['owner']]
 require(j['path']==name and is_sha(j['pre_sha256']) and is_sha(j['post_sha256']) and j['pre_sha256']!=j['post_sha256'],'path/hashes')
 require(type(j['pre_size']) is int and type(j['post_size']) is int and 0<j['pre_size']<j['post_size']<=65536,'size')
 require(type(j['insertions']) is list and len(j['insertions'])==len(additions),'insertions length')
 offsets=[];delta=0
 for item,expected in zip(j['insertions'],additions):
  require(type(item) is dict and set(item)=={'offset','insert_utf8'} and item['insert_utf8']==expected,'only reviewed additions')
  n=item['offset']
  require(type(n) is int and 0<=n<=j['pre_size'],'offset')
  offsets.append(n);delta+=len(expected.encode('utf8'))
 require(offsets==sorted(set(offsets)) and j['post_size']==j['pre_size']+delta,'order/size')
 return j
def transform(data,j,direction):
 require(direction in ('apply','reverse'),'direction')
 pre,post=(('pre','post') if direction=='apply' else ('post','pre'))
 require(len(data)==j[pre+'_size'] and digest(data)==j[pre+'_sha256'],'unexpected source preimage')
 ops=[];delta=0
 for x in j['insertions']:
  s=x['insert_utf8'].encode('utf8'); i=x['offset']+(delta if direction=='reverse' else 0)
  ops.append((i,s));delta+=len(s)
 for i,s in reversed(ops):
  if direction=='apply':
   require(i==0 or data[i-1:i]==b'\n','insertion not at line break')
   data=data[:i]+s+data[i:]
  else:
   require(data[i:i+len(s)]==s,'inserted bytes differ')
   data=data[:i]+data[i+len(s):]
 require(len(data)==j[post+'_size'] and digest(data)==j[post+'_sha256'],'unexpected source postimage')
 return data
def safe_path(root,rel):
 st=root.lstat();require(root.is_dir() and not root.is_symlink() and not(getattr(st,'st_file_attributes',0)&1024),'root not regular directory')
 root=root.resolve()
 f=root.joinpath(*pathlib.PurePosixPath(rel).parts)
 for x in (f,*f.parents):
  if x==root:break
  st=x.lstat()
  require(not x.is_symlink() and not(getattr(st,'st_file_attributes',0)&1024),'symlink/reparse source')
 require(f.resolve().is_relative_to(root),'path outside staging root')
 st=f.lstat()
 require(stat.S_ISREG(st.st_mode) and 0<st.st_size<=65536,'not bounded regular source')
 return f,st
def main(argv):
 require(len(argv)==4,'usage: reviewer ROOT SPEC apply|reverse')
 root=pathlib.Path(argv[1]);j=read_spec(pathlib.Path(argv[2]));f,st=safe_path(root,j['path'])
 data=f.read_bytes();out=transform(data,j,argv[3])
 # Verify all bytes before writing; replace only exact approved file inside disposable source tree.
 n=None
 try:
  with tempfile.NamedTemporaryFile('wb',dir=f.parent,prefix='.rosemary-insert-',delete=False) as z:
   n=pathlib.Path(z.name);z.write(out);z.flush()
  os.chmod(n,stat.S_IMODE(st.st_mode))
  require(f.read_bytes()==data,'source changed during staging')
  os.replace(n,f);n=None
 finally:
  if n is not None:n.unlink(missing_ok=True)
 require(digest(f.read_bytes())==digest(out),'readback')
 print('CMAKE_ADDITIONS_ONLY_'+argv[3].upper()+'_PASS',j['owner'],digest(out))
if __name__=='__main__':
 try:main(sys.argv)
 except (OSError,ValueError,TypeError,KeyError) as e:
  print('REJECTED: '+str(e),file=sys.stderr);sys.exit(2)
