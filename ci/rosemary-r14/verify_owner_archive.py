"""Read-only generated ALPM output validation. Never executes or extracts payload."""
from pathlib import Path as P,PurePosixPath
import sys,tarfile,json,hashlib,struct,io
root=P(__file__).resolve().parent
owner=sys.argv[1];archive=P(sys.argv[2]);target=json.loads((root/'OWNER-PACKAGE-NAMES.json').read_bytes())[owner]
def req(x,m):
 if not x:raise ValueError(m)
req(archive.name==target,'archive identity filename')
expected=target[len(owner)+1:-len('-aarch64.pkg.tar.xz')]
with tarfile.open(archive,mode='r:xz') as t:
 members={}; elf=0
 for m in t:
  n=m.name[2:] if m.name.startswith('./') else m.name
  req(not n.startswith('/') and '..' not in PurePosixPath(n).parts and n not in members and '\\' not in n and not m.isdev() and not m.isfifo(),'unsafe payload')
  members[n]=m
  if m.isfile():
   with t.extractfile(m) as f: b=f.read(64)
   if b[:4]==b'\x7fELF':
    req(b[:6]==b'\x7fELF\x02\x01' and int.from_bytes(b[18:20],'little')==183,'wrong ELF arch '+n);elf+=1
 fields={}
 for l in t.extractfile(members['.PKGINFO']).read().decode().splitlines():
  if ' = ' in l and not l.startswith('#'):
   k,v=l.split(' = ',1);fields.setdefault(k,[]).append(v)
 req(fields['pkgname']==[owner] and fields['pkgver']==[expected] and fields['arch']==['aarch64'] and all(n in members for n in ('.BUILDINFO','.MTREE')),'package identity or metadata')
 req(elf>0,'native payload missing')
 if owner=='plasma-mobile':
  req(set(('plasma-nm=6.8.4-1.1','plasma-workspace=6.8.4-1.1'))<=set(fields['depend']),'theme/network paired ABI pins absent')
  req(hashlib.sha256(t.extractfile(members['usr/share/plasma/look-and-feel/org.kde.breeze.mobile/contents/defaults']).read()).hexdigest()=='4c3164b95c70b3fb807b935269cfa603feaa40a938f291ed0b28f3f9348188c3','M1 default changed')
 if owner=='plasma-login-manager':req('usr/share/locale/pt_BR/LC_MESSAGES/plasma_login.mo' in members,'greeter locale missing')
 if owner=='rosemary-games':
  files={n for n,m in members.items() if m.isfile() and not n.startswith('.')}
  req(files=={'usr/bin/rosemary-games','usr/share/applications/org.rosemary.GameLibrary.desktop','usr/share/icons/hicolor/scalable/apps/org.rosemary.GameLibrary.svg','usr/share/licenses/rosemary-games/GPL-2.0-or-later.txt'},'games package scope')
  gp='usr/share/licenses/rosemary-games/GPL-2.0-or-later.txt';g=members[gp]
  req((g.mode,g.uid,g.gid)==(0o644,0,0) and hashlib.sha256(t.extractfile(g).read()).hexdigest()=='0ab2493155842099d8774e6445936e5a643a43821e35da2a8dd7fb656887e5fc','games authorized license notice mismatch')
 # Target-only repacks must preserve every other original signed stock payload member.
 if owner in ('kclock','plasma-login-manager'):
  fn='kclock-26.12.0-1-aarch64.pkg.tar.xz' if owner=='kclock' else 'plasma-login-manager-6.8.4-1-aarch64.pkg.tar.xz'
  old=root/owner/fn
  allow={'usr/bin/kclock'} if owner=='kclock' else {'usr/lib/plasma-login-greeter','usr/share/locale/pt_BR/LC_MESSAGES/plasma_login.mo'}
  generated={'.PKGINFO','.BUILDINFO','.MTREE'}
  added=set()
  if owner=='plasma-login-manager':
   notice=json.loads((root/'LICENSE-NOTICE-OWNER-CONTRACT.json').read_bytes())[owner]
   np=notice['added_notice'];added={np,*notice['additional_directories']}
   req(added<=set(members),'greeter license notice or directory missing')
   nm=members[np]
   req(nm.isfile() and (nm.mode,nm.uid,nm.gid)==(0o644,0,0) and hashlib.sha256(t.extractfile(nm).read()).hexdigest()==notice['notice_sha256'],'greeter notice hash/metadata')
   for d in notice['additional_directories']:
    dm=members[d];req(dm.isdir() and (dm.mode,dm.uid,dm.gid)==(0o755,0,0),'greeter notice directory metadata')
   req(set(fields.get('license',[]))=={'GPL-2.0-or-later','LGPL-2.0-or-later'},'greeter scoped license metadata')

  def typed(tar,members):
   out={}
   for n,m in members.items():
    if n in generated or n in allow or n in added:continue
    v=(m.type,m.mode,m.uid,m.gid,m.linkname)
    if m.isfile():v+= (hashlib.sha256(tar.extractfile(m).read()).hexdigest(),)
    out[n]=v
   return out
  with tarfile.open(old,mode='r:xz') as origin:
   om={m.name[2:] if m.name.startswith('./') else m.name:m for m in origin}
   req(not (set(om)&added),'notice path collided in actual original package')
   req(typed(t,members)==typed(origin,om),'unapproved stock owner payload drift')
   for n in allow:
    v=members[n];o=om[n]
    req((v.type,v.mode,v.uid,v.gid)==(o.type,o.mode,o.uid,o.gid),'repacked member metadata changed')
    req(hashlib.sha256(t.extractfile(v).read()).hexdigest()!=hashlib.sha256(origin.extractfile(o).read()).hexdigest(),'required reviewed target unchanged')
 print(json.dumps(dict(owner=owner,version=expected,elfs=elf,payload_entries=len(members),sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),status='STATIC_OUTPUT_PASS_NOT_RELEASE_SIGNED')))
