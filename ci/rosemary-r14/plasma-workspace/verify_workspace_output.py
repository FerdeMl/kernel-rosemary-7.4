"""Read one built archive WITHOUT executing/extracting any member. A pre-signed artifact still needs independent GPG/ALPM checks and ABI/smoke. Refuses the old archive by EVR."""
import hashlib,json,tarfile,sys,gzip
from pathlib import Path as P,PurePosixPath
from collections import Counter
D=P(__file__).resolve().parent; expected=json.loads((D/'workspace-stock.json').read_bytes()); h=lambda b:hashlib.sha256(b).hexdigest()
def req(ok,msg):
 if not ok:raise ValueError(msg)
def verify(archive):
 owners={};meta={}; ex=expected['cli']['path']; src=expected['pkginfo']; target='6.8.4-1.1'; notice=json.loads((D.parent/'LICENSE-NOTICE-OWNER-CONTRACT.json').read_bytes())['plasma-workspace']
 with tarfile.open(archive) as t:
  for m in t:
   n=m.name[2:] if m.name.startswith('./') else m.name
   req(not n.startswith('/') and '..' not in PurePosixPath(n).parts and n not in owners and n not in meta,'unsafe/duplicate path')
   if n in ('.PKGINFO','.BUILDINFO','.MTREE','.INSTALL','.CHANGELOG'):
    req(m.isfile() and m.size<=33554432,'bad ALPM metadata');meta[n]=t.extractfile(m).read();continue
   flags=(m.isfile(),m.isdir(),m.issym(),m.islnk());req(sum(flags)==1,'special file '+n);rec=[('file','dir','link','hardlink')[flags.index(True)],m.mode,m.uid,m.gid,m.size,m.linkname]
   if m.isfile():
    req(m.size<=67108864,'member exceeds source contract');data=t.extractfile(m).read();rec.append(h(data))
    if n==ex:req(data[:6]==b'\x7fELF\x02\x01' and int.from_bytes(data[18:20],'little')==183 and rec[-1]!=expected['cli']['sha256'],'CLI unchanged or non-Linux AArch64')
   owners[n]=rec
 req(set(meta)==set(expected['meta_sha256']),'unexpected/lost ALPM metadata')
 added={notice['added_notice'],*notice['additional_directories']}
 req(added<=set(owners),'notice file or new directory missing')
 v=owners[notice['added_notice']]
 req(v==['file',0o644,0,0,notice['notice_bytes'],'',notice['notice_sha256']],'notice payload or metadata changed')
 for d in notice['additional_directories']:req(owners[d][:4]==['dir',0o755,0,0],'notice directory metadata')
 req(ex in owners and owners[ex][:4]==['file',0o755,0,0] and len(owners)==expected['typed_payload_count']+len(added),'CLI mode or payload cardinality')
 after=h(json.dumps({k:v for k,v in owners.items() if k!=ex and k not in added},sort_keys=True,separators=(',',':')).encode())
 req(after==expected['all_except_cli_canonical_json_sha256'],'unexpected change outside CLI')
 pi={}
 for l in meta['.PKGINFO'].decode().splitlines():
  if ' = ' in l and not l.startswith('#'):
   k,v=l.split(' = ',1);pi.setdefault(k,[]).append(v)
 req(pi['pkgver']==[target],'incorrect EVR')
 for key in src:
  if key=='license':req(Counter(pi.get(key,[]))==Counter(src[key]+['LGPL-2.0-only']),'notice annotation mismatch')
  elif key!='pkgver':req(Counter(pi.get(key,[]))==Counter(src[key]),'stock metadata changed: '+key)
 for n in ('.INSTALL','.CHANGELOG'):
  if n in meta:req(h(meta[n])==expected['meta_sha256'][n],'package script changed')
 print('whole Workspace archive payload contract PASS; signature/SRCINFO/MTREE/xattrs/ABI/runtime still separate')
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: python verify_workspace_output.py <full-new-pkg.tar.xz>')
 verify(P(sys.argv[1]))
