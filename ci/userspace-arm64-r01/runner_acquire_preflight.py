"""Runner-only ALARM acquisition preflight; no package install or build.

Verify exact pinned archive and cryptographic signer. Refuse missing bytes; never
update a version, disable signature checks, accept redirect to another host, or
run on the local user PC. Requires explicit owner-reviewed CI dispatch.
"""
from __future__ import annotations
import argparse,base64,hashlib,io,json,os,pathlib,platform,re,shutil,subprocess,tarfile,urllib.request,urllib.error
P=pathlib.Path
FPR='68B3537F39A313B3E574D06777193F152BDBE6A6'
BASE='https://ca.us.mirror.archlinuxarm.org/aarch64/'
BOOT='https://ca.us.mirror.archlinuxarm.org/os/ArchLinuxARM-aarch64-latest.tar.gz'
KEY_SHA='50a08f82ce3cd524a552da4bfa37f3e04b2c9da468e2fce5783474b58a34c518'
SIG_SHA='0157d8cd6261c85205931c766b754d6d56112b28800666fb64add1de192ebE11'.lower()
HEX=re.compile('[a-f0-9]{64}')
NAME=re.compile(r'[A-Za-z0-9_.+@:-]+')

def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def regular(p):return p.is_file() and not p.is_symlink()
def lockdata(path,expected,current_buildonly=False):
 req(HEX.fullmatch(expected) and regular(path) and fsha(path)==expected,'lock hash')
 j=json.loads(path.read_text()); rows=j['packages'];req(len(rows)==714,'714 package count')
 seen=set(); fn=set()
 for r in rows:
  n=r['name'];f=r['filename'];repo=r['repo'];req(NAME.fullmatch(n) and NAME.fullmatch(f) and f.endswith(('.pkg.tar.xz','.pkg.tar.zst')),'archive name')
  req(n not in seen and f not in fn and repo in ('core','extra','alarm') and r['arch'] in ('aarch64','any'),'row shape')
  req(r['url']==BASE+repo+'/'+f and HEX.fullmatch(r['sha256']) and 0<r['compressed_bytes']<=512*1024**2 and r['installed_bytes']>=0,'archive pin')
  req(r['pgp_declared_fingerprint'].upper()==FPR and len(base64.b64decode(r['pgp_signature_base64'],validate=True))<=8192,'sig metadata')
  seen.add(n);fn.add(f)
 totals=(862014040,4171715708) if current_buildonly else (861369784,4170724602)
 req((sum(r['compressed_bytes'] for r in rows),sum(r['installed_bytes'] for r in rows))==totals,'metadata totals')
 if current_buildonly: req(j.get('status')=='BUILD_ONLY_COHERENT_CURRENT_SNAPSHOT_CANDIDATE_NOT_AUTHORISED_NOT_RESOLVED_NOT_BUILT' and len(j.get('changes',[]))==11 and j.get('name_dependency_missing')==[],'explicit build-only snapshot')
 else: req(j.get('status')=='PUBLIC_SNAPSHOT_METADATA_PIN_AND_CLOSURE_INPUT_PASS_PACKAGE_BYTES_NOT_VERIFIED','original snapshot identity')
 return rows

def desc(text):
 d={};k=None
 for l in text.decode('utf-8').splitlines():
  if l.startswith('%') and l.endswith('%'):k=l[1:-1];d[k]=[]
  elif l and k:d[k].append(l)
 return d

def fetch_bytes(url,bound):
 with urllib.request.urlopen(url,timeout=45) as f:
  req(f.geturl()==url,'redirect refused')
  data=f.read(bound+1);req(len(data)<=bound,'metadata bound');return data

def available(rows):
 expected={r['name']:r for r in rows}; live={}
 for repo in ('core','extra','alarm'):
  raw=fetch_bytes(BASE+repo+'/'+repo+'.db',16*1024**2)
  with tarfile.open(fileobj=io.BytesIO(raw),mode='r:*') as tf:
   for m in tf:
    if m.isfile() and m.name.endswith('/desc'):
     d=desc(tf.extractfile(m).read());n=d['NAME'][0]
     if n in expected:
      req(n not in live,'duplicate live package')
      live[n]=(d['FILENAME'][0],d['SHA256SUM'][0])
 missing=[]
 for n,r in expected.items():
  if live.get(n)==(r['filename'],r['sha256']):continue
  try:
   with urllib.request.urlopen(urllib.request.Request(r['url'],method='HEAD'),timeout=20) as f:
    if f.geturl()!=r['url'] or int(f.headers.get('Content-Length','-1'))!=r['compressed_bytes']:missing.append(n)
  except OSError:missing.append(n)
 return missing

def status_valid(text):
 # Trust only exact full fingerprint and no error/expiry/revocation statuses.
 vals=[]
 bad={'BADSIG','ERRSIG','EXPSIG','EXPKEYSIG','REVKEYSIG','NO_PUBKEY','KEYEXPIRED','SIGEXPIRED','FAILURE','NODATA'}
 for line in text.splitlines():
  if not line.startswith('[GNUPG:] '):continue
  fields=line.split()[1:];req(fields and fields[0] not in bad,'bad GnuPG status')
  if fields[0]=='VALIDSIG':
   req(len(fields)>=2 and fields[1]==FPR,'wrong signer');vals.append(fields[1])
 req(vals==[FPR],'missing/duplicate valid signature')

def verify_sig(keyring,sig,file,home):
 q=subprocess.run(['gpgv','--homedir',str(home),'--keyring',str(keyring),'--status-fd','1',str(sig),str(file)],check=True,capture_output=True,text=True,timeout=60)
 status_valid(q.stdout)

def download(url,target,size,expected_sha=None):
 req(not target.exists() and not target.is_symlink(),'stage file collision')
 h=hashlib.sha256();seen=0
 with urllib.request.urlopen(url,timeout=90) as f,target.open('xb') as o:
  req(f.geturl()==url,'redirect refused')
  req(int(f.headers.get('Content-Length','-1'))==size,'download length mismatch')
  while chunk:=f.read(1024*1024):
   seen+=len(chunk);req(seen<=size,'download overflow');h.update(chunk);o.write(chunk)
 req(seen==size and (expected_sha is None or h.hexdigest()==expected_sha),'archive digest mismatch')
 return h.hexdigest()

# Only the exact official MIT archive that aged out during R05. No general
# trust of repo files, no alternative versions, no cache discovery or host paths.
CACHE_FILENAME='libngtcp2-1.27.0-1-aarch64.pkg.tar.xz'
CACHE_SHA='95be3a83fb3bb2577b030f3cbfc634a94646f5d00ebd4f59e7422060b11343a7'
CACHE_SIG_SHA='a55c9c8145ad501c927a23f7999f3da26893003578134095521e074d58e6aca9'
CACHE_SIZE=190328

def exact_cache(row,recipe):
 if row['name']!='libngtcp2':return None
 req(row['filename']==CACHE_FILENAME and row['version']=='1.27.0-1' and row['arch']=='aarch64' and row['sha256']==CACHE_SHA and row['compressed_bytes']==CACHE_SIZE,'cache row exact identity')
 directory=recipe/'public-archive-cache';req(directory.is_dir() and not directory.is_symlink(),'cache directory')
 f=directory/CACHE_FILENAME;sig=directory/(CACHE_FILENAME+'.sig')
 req(regular(f) and regular(sig) and f.stat().st_size==CACHE_SIZE and sig.stat().st_size==566,'cache file shape')
 req(fsha(f)==CACHE_SHA and fsha(sig)==CACHE_SIG_SHA and sig.read_bytes()==base64.b64decode(row['pgp_signature_base64'],validate=True),'cache pin/signature mismatch')
 return f

def copy_cache(row,recipe,target):
 source=exact_cache(row,recipe);req(source is not None and not target.exists() and not target.is_symlink(),'cache unavailable or target collision')
 data=source.read_bytes();req(len(data)==CACHE_SIZE and sha(data)==CACHE_SHA,'cache bytes changed')
 with target.open('xb') as o:o.write(data)
 return CACHE_SHA

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--lock',type=P,required=True);ap.add_argument('--lock-sha',required=True);ap.add_argument('--keyring',type=P,required=True);ap.add_argument('--bootstrap-sig',type=P,required=True);ap.add_argument('--stage',type=P,required=True);ap.add_argument('--allow-runner-acquisition',action='store_true');ap.add_argument('--allow-current-buildonly-snapshot',action='store_true');a=ap.parse_args()
 req(platform.system()=='Linux' and platform.machine()=='aarch64' and os.environ.get('GITHUB_ACTIONS')=='true','native GH ARM64 runner only')
 req(a.allow_runner_acquisition,'explicit dispatch acquisition gate')
 req(regular(a.keyring) and fsha(a.keyring)==KEY_SHA and regular(a.bootstrap_sig) and fsha(a.bootstrap_sig)==SIG_SHA,'key/signature pin')
 rows=lockdata(a.lock,a.lock_sha,a.allow_current_buildonly_snapshot)
 temp=P(os.environ['RUNNER_TEMP']).resolve();stage=a.stage.resolve();req(stage.parent==temp and not stage.exists() and stage.name=='rosemary-userspace-r01','isolated staging')
 req(shutil.disk_usage(temp).free>=9*1024**3,'runner disk <9GiB free')
 recipe=P(__file__).resolve().parent
 missing=available(rows)
 byname={r['name']:r for r in rows}
 unresolved=[name for name in missing if exact_cache(byname[name],recipe) is None]
 if unresolved:raise SystemExit('HOLD exact archives unavailable: '+','.join(unresolved))
 if missing:print('EXACT_PUBLIC_ARCHIVE_CACHE_CANDIDATE: '+','.join(missing))
 stage.mkdir(mode=0o700);home=stage/'gnupg';home.mkdir(mode=0o700); pkg=stage/'packages';pkg.mkdir(mode=0o700)
 # Convert admitted public keyring and export only exact documented build key in disposable GPG home.
 subprocess.run(['gpg','--homedir',str(home),'--batch','--import',str(a.keyring.resolve())],check=True,capture_output=True,timeout=60)
 keyring=(stage/'alarm-build-key.gpg').resolve()
 with keyring.open('xb') as o:subprocess.run(['gpg','--homedir',str(home),'--batch','--export',FPR],check=True,stdout=o,timeout=60)
 req(keyring.stat().st_size>0,'key export')
 # Verify bootstrap tar against the independently pinned detached signature, not MD5.
 bootstrap=stage/'bootstrap.tar.gz';bh=download(BOOT,bootstrap,829367415);verify_sig(keyring,a.bootstrap_sig.resolve(),bootstrap,home)
 got=[]
 for r in rows:
  f=pkg/r['filename'];s=pkg/(r['filename']+'.sig');s.write_bytes(base64.b64decode(r['pgp_signature_base64'],validate=True))
  provider='official_mirror'
  if r['name'] in missing:
   digest=copy_cache(r,recipe,f);provider='exact_official_public_cache'
  else:
   try:digest=download(r['url'],f,r['compressed_bytes'],r['sha256'])
   except urllib.error.HTTPError as e:
    if e.code not in (404,410) or r['name']!='libngtcp2':raise
    digest=copy_cache(r,recipe,f);provider='exact_official_public_cache'
  verify_sig(keyring,s,f,home)
  got.append({'filename':f.name,'sha256':digest,'bytes':r['compressed_bytes'],'signer':FPR,'provider':provider})
 receipt={'status':'PUBLIC_BOOTSTRAP_AND_714_PACKAGES_AUTHENTICATED_NO_INSTALL_NO_BUILD','lock_sha256':a.lock_sha,'build_only_snapshot_changed':a.allow_current_buildonly_snapshot,'physical_or_rom_update':False,'bootstrap_sha256':bh,'packages':got,'disk_free_after':shutil.disk_usage(stage).free}
 (stage/'ACQUISITION-RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(receipt['status'])
if __name__=='__main__':main()
