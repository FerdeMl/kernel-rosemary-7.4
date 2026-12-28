"""Verify real ALPM root exact name, version, arch after authenticated transaction."""
import pathlib,json,sys,hashlib
p=pathlib.Path
lock=p(sys.argv[1]);j=json.loads(lock.read_text());expected={x['name']:(x['version'],x['arch']) for x in j['packages']};assert len(expected)==714
assert j['status']=='BUILD_ONLY_COHERENT_CURRENT_SNAPSHOT_CANDIDATE_NOT_AUTHORISED_NOT_RESOLVED_NOT_BUILT' and len(j['changes'])==11
rows={};
for line in p(sys.argv[2]).read_text().splitlines():
 n,v=line.split();assert n not in rows;rows[n]=v
assert rows=={n:v for n,(v,a) in expected.items()},'installed package set drift'
seen={}
for f in p('/var/lib/pacman/local').glob('*/desc'):
 d={};k=None
 for line in f.read_text().splitlines():
  if line.startswith('%') and line.endswith('%'):k=line[1:-1];d[k]=[]
  elif line and k:d[k].append(line)
 n=d['NAME'][0];assert n not in seen;seen[n]=(d['VERSION'][0],d['ARCH'][0])
assert seen==expected,'installed architecture/version drift'
print(json.dumps({'status':'EXACT_CURRENT_BUILDONLY_ALPM_ROOT_PASS','count':len(seen),'snapshot_delta_count':11,'lock_sha256':hashlib.sha256(lock.read_bytes()).hexdigest(),'original_rom_update':False},indent=2))
