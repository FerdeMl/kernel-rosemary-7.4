import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path, PurePosixPath

META={'.BUILDINFO','.MTREE','.PKGINFO'}
EXE='usr/bin/plasma-settings'

def run(*args):
    return subprocess.check_output(args)

def fail(cond,msg):
    if not cond:
        raise SystemExit('HOLD: '+msg)

def versions(raw):
    d={}
    for line in raw.splitlines():
        cols=line.split()
        fail(len(cols)>=2,'malformed package-list row')
        fail(cols[0] not in d,'duplicate package '+cols[0])
        d[cols[0]]=cols[1]
    return d

def entrypath(p):
    if p.startswith('./'):
        p=p[2:]
    q=PurePosixPath(p)
    fail(not q.is_absolute() and '..' not in q.parts and '\\' not in p and p==str(q)+( '/' if p.endswith('/') else ''),'unsafe archive entry')
    fail(p in META or p.startswith('usr/'),'archive entry outside scope')
    return p

def pkg(path, expected):
    with path.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    raw=run('bsdtar','-tf',str(path)).decode().splitlines()
    lines=run('bsdtar','-tvf',str(path)).decode().splitlines()
    fail(len(raw)==len(lines),'archive listing count mismatch')
    names=[entrypath(s) for s in raw]
    fail(len(set(names))==len(names),'duplicate archive entries')
    for name,line in zip(names,lines,strict=True):
        fail(bool(line) and line[0] == ('d' if name.endswith('/') else '-'),'nonregular payload entry')
    expected_set=set(expected.read_text().splitlines())
    payload=set(x for x in names if x not in META and not x.endswith('/'))
    fail(payload==expected_set,'stock path drift; add='+','.join(sorted(payload-expected_set))+' missing='+','.join(sorted(expected_set-payload)))
    fail(META.issubset(names),'package metadata absent')
    pinfo=run('bsdtar','-xOf',str(path),raw[names.index('.PKGINFO')]).decode()
    fields=dict(line.split(' = ',1) for line in pinfo.splitlines() if ' = ' in line and not line.startswith('#'))
    for key,value in {'pkgname':'plasma-settings','pkgver':'26.12.0-1.3','arch':'aarch64'}.items():
        fail(fields.get(key)==value,'wrong package '+key)
    fail(not re.search(r'^(backup|conflict|replaces|install) =',pinfo,re.M),'unexpected package side effects')
    binary=run('bsdtar','-xOf',str(path),raw[names.index(EXE)])
    fail(binary[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',binary,18)[0]==183,'ELF not AArch64')
    # Compare the entry point to the known stock SHA only as evidence of change.
    xhash=hashlib.sha256(binary).hexdigest()
    if xhash=='25b32c8f3c2600307e755bf19bbc952220ef4e5616935c5766f3b461b0cb7a2f':
        raise SystemExit('HOLD: package contains unchanged stock ELF')
    binfo=run('bsdtar','-xOf',str(path),raw[names.index('.BUILDINFO')])
    print(json.dumps(dict(status='PACKAGE_STATIC_PASS_RUNTIME_HOLD',package=path.name,size=path.stat().st_size,sha256=digest,payload_count=len(payload),elf_type='ELF64 little-endian AArch64',elf_sha256=xhash,buildinfo_sha256=hashlib.sha256(binfo).hexdigest(),package_install_done=False,guest_visual_done=False),indent=2))

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='env':
        wanted=versions(Path(sys.argv[2]).read_text())
        got=versions(run('pacman','-Q').decode())
        fail(len(wanted)==714,'expected exact 679+35 build ABI')
        fail(got==wanted,'version/set mismatch; missing='+','.join(sorted(wanted.keys()-got.keys()))+' extras='+','.join(sorted(got.keys()-wanted.keys()))+' drift='+','.join(sorted(k for k in got.keys()&wanted.keys() if got[k]!=wanted[k])))
        print('BUILD_ENV_EXACT_714_PASS')
    elif len(sys.argv)==4 and sys.argv[1]=='pkg':
        pkg(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        raise SystemExit('usage: verify_build.py env INSTALLED-EXPECTED.tsv | pkg <artifact> STOCK-FILES.txt')

