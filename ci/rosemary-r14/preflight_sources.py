"""Cumulative signed-source checksum, patch and PO preflight, no compilation. Run only on isolated native builder."""
from pathlib import Path as P
import sys,json,tempfile,tarfile,hashlib,subprocess,shutil
root=P(sys.argv[1]);receipt=json.loads(P(sys.argv[2]).read_bytes());assert receipt['status']=='KDE_SIX_SIGNED_SOURCES_PASS_NO_BUILD'
def h(b):return hashlib.sha256(b).hexdigest()
plan=json.loads((root/'OWNER-SOURCE-PLAN.json').read_bytes())
r={x['file']:x for x in receipt['sources']}
for own,data in plan.items():
 d=root/own; m=json.loads((d/'PATCHED-SOURCE-MANIFEST.json').read_bytes())['changed'];a=d/data['tar']
 expected=data.get('archive_receipt')
 if expected:
  assert r[data['tar']]==expected and h(a.read_bytes())==expected['sha256'] and h((d/(a.name+'.sig')).read_bytes())==expected['signature_sha256']
 else:assert own=='rosemary-games' and h(a.read_bytes())==data['archive_sha256']
 with tempfile.TemporaryDirectory() as t:
  w=P(t)
  with tarfile.open(a) as z:
   top=z.getmembers()[0].name.split('/')[0]
   for f,v in m.items():
    assert not f.startswith('/') and '..' not in P(f).parts
    try:e=z.getmember(top+'/'+f)
    except KeyError:assert v['preimage'] is None;continue
    assert e.isfile();b=z.extractfile(e).read();assert h(b)==v['preimage'];p=w/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for patch,sha in data['patches']:
   q=d/patch;assert h(q.read_bytes())==sha
   for dry in (['--dry-run'],[]):
    subprocess.run(['patch','--batch','--forward','--fuzz=0','--no-backup-if-mismatch','-p1',*dry,'-i',str(q)],cwd=w,check=True)
   ins=data.get('context_free_insertion')
   if ins:
    assert {'plasma-login-manager':'0001-review.patch','plasma-nm':'0003-review.patch'}.get(own)==ins['after_patch']
    if patch==ins['after_patch']:
     spec=d/'CMAKE-INSERTIONS.json';tool=root/'apply_cmake_insertions.py'
     assert ins['contract']==spec.name and h(spec.read_bytes())==ins['contract_sha256'] and h(tool.read_bytes())==ins['tool_sha256']
     subprocess.run([sys.executable,str(tool),str(w),str(spec),'apply'],check=True)

  for f,v in m.items():
   p=w/f
   if v['patchedSourceSha256'] is None:assert not p.exists()
   else:
    assert p.is_file() and h(p.read_bytes())==v['patchedSourceSha256']
    if f.endswith('.po'):subprocess.run(['msgfmt','--check','--check-format','-o','/dev/null',str(p)],check=True)
 print('CUMULATIVE_SOURCE_AND_PO_PASS',own)
