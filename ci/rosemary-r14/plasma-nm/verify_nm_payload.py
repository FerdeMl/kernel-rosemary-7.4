"""Static post-build guard only. External gpgv and installed runtime validation remain mandatory."""
import sys, json, tarfile, struct, re
from pathlib import Path, PurePosixPath

def require(cond, msg):
    if not cond: raise ValueError(msg)

def elf(b):
    if b[:4] != b'\x7fELF': return None
    require(len(b)>=64 and b[4:6]==b'\x02\x01' and struct.unpack_from('<H',b,18)[0]==183,'not ELF64 AArch64')
    off=struct.unpack_from('<Q',b,40)[0]; ent,n=struct.unpack_from('<HH',b,58)
    require(ent==64 and n>0 and off+n*ent<=len(b),'bad section table')
    sec=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*ent) for i in range(n)]; result={1:[],14:[],15:[],29:[]}
    for s in sec:
        if s[1]!=6: continue
        require(s[6]<len(sec) and s[4]+s[5]<=len(b) and s[5]%16==0,'bad dynamic table')
        strings=sec[s[6]]; require(strings[4]+strings[5]<=len(b),'bad strtab'); ss=b[strings[4]:strings[4]+strings[5]]
        for i in range(s[4],s[4]+s[5],16):
            tag,val=struct.unpack_from('<qQ',b,i)
            if tag in result: require(val<len(ss),'bad dynamic string');result[tag].append(ss[val:ss.index(b'\x00',val)].decode('utf8'))
    return result

def verify(pkg,contract,allow):
    expected=contract['stockFiles'];removed=set(contract['allowedRemovedOnly']);actual={};elfs={}
    require(len(removed)==7 and all('/plasma/network/vpn/plasmanetworkmanagement_openconnect_' in x and x.endswith('.so') for x in removed),'wrong omission set')
    with tarfile.open(pkg,'r:*') as t:
        metadata=t.extractfile('.PKGINFO').read().decode('utf8')
        def field(k):return re.findall(r'^'+re.escape(k)+r' = (.*)$',metadata,re.M)
        require(field('pkgname')==['plasma-nm'] and field('pkgver')==[contract['targetVersion']] and field('arch')==['aarch64'],'wrong package identity')
        require(sorted(field('depend'))==sorted(contract['dependencyNames']),'runtime dependency set changed')
        require(not any('openconnect' in x for x in field('optdepend')),'unavailable provider advertised as optional')
        for m in t:
            a=PurePosixPath(m.name)
            require(not a.is_absolute() and '..' not in a.parts and '\\' not in m.name and '\x00' not in m.name,'unsafe member name')
            if m.isdir(): continue
            if m.name in ('.PKGINFO','.BUILDINFO','.MTREE'):continue
            require(m.name.startswith('usr/') and m.name not in actual and (m.isreg() or m.issym()),'unexpected payload member')
            actual[m.name]={'kind':'file' if m.isreg() else 'symlink','mode':m.mode,'uid':m.uid,'gid':m.gid,'link':m.linkname if m.issym() else None}
            if m.isreg():
                b=t.extractfile(m).read(); d=elf(b)
                if d is not None: elfs[m.name]=d
    require(set(actual)==set(expected)-removed, 'payload paths differ: missing='+str(sorted(set(expected)-removed-set(actual)))+' added='+str(sorted(set(actual)-set(expected))))
    require(all(actual[k]==expected[k] for k in actual),'mode/owner/type/link changed')
    names=set(allow['library_names'])|{PurePosixPath(k).name for k in actual if str(PurePosixPath(k).parent)=='usr/lib'}
    missing={k:sorted(set(d[1])-names) for k,d in elfs.items() if set(d[1])-names}
    require(not missing,'mandatory ELF library filename absent: '+str(missing))
    require(all(not d[15] and not d[29] and 'libopenconnect.so.5' not in d[1] for d in elfs.values()),'unexpected RUNPATH/openconnect dependency')
    return {'status':'STATIC_PAYLOAD_PASS_NO_RUNTIME','files':len(actual),'elfs':len(elfs),'removed_optional':sorted(removed),'namesOnlyNotABI':True}
if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text('utf8')),json.loads(Path(sys.argv[3]).read_text('utf8'))),indent=2))
