#!/usr/bin/env python3
"""Verified public protocol data into one fresh, build-only directory. No ALPM."""
import argparse,hashlib,os,pathlib as p,subprocess as sp,tarfile,tempfile,json
PKG='wayland-protocols-1.50-1-any.pkg.tar.xz'
PKG_SHA='f80768571ee75bb4676d3d28acc4955942c52b891d520a2edb4467cf00d75c70'
SIG_SHA='1b6171302440efa268c82686e0c4ad4147e966a22afdcce81fec33f9877cc1e6'
KEY_SHA='50a08f82ce3cd524a552da4bfa37f3e04b2c9da468e2fce5783474b58a34c518'
FPR='68B3537F39A313B3E574D06777193F152BDBE6A6'
PC='usr/share/pkgconfig/wayland-protocols.pc'
XML='usr/share/wayland-protocols/stable/xdg-shell/xdg-shell.xml'
FILES={PC:('8543c5eb2e9489a77223c702ef0d771d3e36fb68e728703832083bb912bbda70',205),
XML:('8cd3980d0783e1f55d12901ac51533204af71487cc4dc69ee00bb7096647d9de',63847)}
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(f,expected,n=None):
 req(f.is_file() and not f.is_symlink(),f'{f.name}: not a regular file')
 req(n is None or f.stat().st_size==n,f'{f.name}: size mismatch')
 req(sha(f.read_bytes())==expected,f'{f.name}: digest mismatch')
def independent_gpgv(pkg,sig,ring,work):
 pin(pkg,PKG_SHA,140972);pin(sig,SIG_SHA,566);pin(ring,KEY_SHA)
 with tempfile.TemporaryDirectory(dir=work,prefix='protocols-gpg-') as tmp:
  home=p.Path(tmp);home.chmod(0o700)
  sp.run(['gpg','--batch','--no-tty','--homedir',tmp,'--import',str(ring)],check=True,capture_output=True,timeout=60)
  exported=home/'pinned-key.gpg'
  with exported.open('xb') as f:
   sp.run(['gpg','--batch','--no-tty','--homedir',tmp,'--export',FPR],stdout=f,check=True,timeout=60)
  req(exported.stat().st_size>0,'pinned key missing')
  proc=sp.run(['gpgv','--homedir',tmp,'--keyring',str(exported),'--status-fd','1',str(sig),str(pkg)],check=True,capture_output=True,text=True,timeout=60)
  rows=[l.split() for l in proc.stdout.splitlines() if l.startswith('[GNUPG:] ')]
  val=[r for r in rows if r[1]=='VALIDSIG']
  req(len(val)==1 and val[0][2]==FPR and val[0][-1]==FPR,'wrong signer or primary key')
  req(not any(r[1] in ('BADSIG','ERRSIG','EXPSIG','EXPKEYSIG','REVKEYSIG','NO_PUBKEY','KEYEXPIRED','SIGEXPIRED') for r in rows),'expired/revoked/bad signature')
def stage_exact_data(pkg,out):
 # Called only after independent GPGv gate in production CLI. No extraction
 # via archive paths, no links, modes, symlinks or non-selected payload.
 pin(pkg,PKG_SHA,140972)
 req(out.is_absolute() and out.parent.is_dir() and not out.parent.is_symlink() and not out.exists() and not out.is_symlink(),'fresh isolated target required')
 payload={}
 with tarfile.open(pkg,mode='r:xz') as tar:
  for name,(expected,n) in FILES.items():
   entries=[m for m in tar.getmembers() if m.name==name]
   req(len(entries)==1 and entries[0].isreg() and entries[0].size==n,'member must be unique regular pinned size')
   b=tar.extractfile(entries[0]).read()
   req(sha(b)==expected,'member digest mismatch')
   payload[name]=b
 pc=payload[PC];req(pc.count(b'prefix=/usr\n')==1 and b'Version: 1.50\n' in pc,'unexpected pc metadata')
 # Private metadata relocation only. No global PKG_CONFIG_SYSROOT_DIR.
 relocated=pc.replace(b'prefix=/usr\n',b'prefix=${pcfiledir}/../..\n')
 out.mkdir(mode=0o700)
 for name,b in [(PC,relocated),(XML,payload[XML])]:
  f=out/name;f.parent.mkdir(parents=True,exist_ok=True)
  with f.open('xb') as stream:stream.write(b)
 return {'package':PKG,'sha256':PKG_SHA,'sig_sha256':SIG_SHA,'signer':FPR,'member_sha256':{n:sha(v) for n,v in payload.items()},
         'derived_pc_sha256':sha(relocated),'files':2,'ALPM_delta':0,'runtime_overlay_delta':0}
def main():
 a=argparse.ArgumentParser();a.add_argument('--archive',type=p.Path,required=True);a.add_argument('--sig',type=p.Path,required=True);a.add_argument('--pinned-ring',type=p.Path,required=True);a.add_argument('--out',type=p.Path,required=True);x=a.parse_args()
 pkg=x.archive.resolve(strict=True);sig=x.sig.resolve(strict=True);key=x.pinned_ring.resolve(strict=True)
 req(not any(f.is_symlink() for f in [x.archive,x.sig,x.pinned_ring]),'input symlink refused')
 out=x.out.absolute();req(out.parent.resolve()==out.parent and not out.exists(),'destination must be fresh and no symlink ancestor')
 independent_gpgv(pkg,sig,key,out.parent);print(json.dumps(stage_exact_data(pkg,out),indent=2))
if __name__=='__main__':main()
