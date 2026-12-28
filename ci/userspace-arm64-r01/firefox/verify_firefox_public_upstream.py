"""Public-only upstream verification candidate. Does not access or need the sealed ROM.
No upload, no installation, no package execution; not dispatched.
"""
import argparse,json,pathlib,re,tempfile,urllib.request,urllib.parse,hashlib,shutil

import tarfile
P=pathlib.Path
import subprocess
D=P(__file__).resolve().parent
KEY="50a08f82ce3cd524a552da4bfa37f3e04b2c9da468e2fce5783474b58a34c518"
FPR="68B3537F39A313B3E574D06777193F152BDBE6A6"
def require(cond,msg):
    if not cond: raise RuntimeError("HOLD: "+msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read_lock(name,digest,count):
    p=D/name;require(sha(p)==digest,"manifest digest");rows=json.loads(p.read_text(encoding="utf-8-sig"));require(len(rows)==count,"manifest count");return rows
def prepare_keyring(key,home):
    # The admitted keyring is ASCII-armored, despite the .gpg suffix.
    # Mirror the proven runner acquisition: import into the private disposable
    # home and export only the exact, pinned public build key in binary format.
    require(key.is_file() and sha(key)==KEY,"public keyring mismatch")
    result=subprocess.run(["gpg","--homedir",str(home),"--batch","--import",str(key)],capture_output=True,timeout=60)
    require(result.returncode==0,"pinned public key import failed (exit "+str(result.returncode)+")")
    exported=home/"alarm-build-key.gpg"
    with exported.open("xb") as out:
        result=subprocess.run(["gpg","--homedir",str(home),"--batch","--export",FPR],stdout=out,stderr=subprocess.PIPE,timeout=60)
    require(result.returncode==0 and exported.stat().st_size>0,"pinned signer binary export failed")
    return exported.resolve()
def signature(pkg,sig,key,home):
    result=subprocess.run(["gpgv","--homedir",str(home),"--keyring",str(key),"--status-fd","1",str(sig),str(pkg)],capture_output=True,text=True,timeout=60)
    parsed=[x.split()[1:] for x in result.stdout.splitlines() if x.startswith("[GNUPG:] ")]
    bad={"BADSIG","ERRSIG","NO_PUBKEY","EXPSIG","EXPKEYSIG","REVKEYSIG","KEYREVOKED","KEYEXPIRED","SIGEXPIRED","FAILURE","NODATA"}
    observed=sorted({x[0] for x in parsed if x and x[0] in bad})
    require(result.returncode==0 and not observed and all(parsed),"GPG verification failed "+pkg.name+" (exit "+str(result.returncode)+", statuses "+(",".join(observed) or "none")+")")
    require([x[1:] for x in parsed if x[0]=="VALIDSIG"] and all(len(x)>=2 for x in parsed if x[0]=="VALIDSIG"),"missing/malformed signature status "+pkg.name)
    require([x[1] for x in parsed if x[0]=="VALIDSIG"]==[FPR],"unexpected signer "+pkg.name)
def package_fields(data):
    out={}
    for line in data.decode().splitlines():
        if " = " in line and not line.startswith("#"):
            k,v=line.split(" = ",1);out.setdefault(k,[]).append(v)
    return out
MIRROR="https://ca.us.mirror.archlinuxarm.org/aarch64/extra/"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise RuntimeError("HOLD: redirect refused")
def get(url,dest,size,digest):
    opener=urllib.request.build_opener(NoRedirect())
    total=0;h=hashlib.sha256()
    with opener.open(url,timeout=60) as res,dest.open("xb") as f:
        require(res.geturl()==url and res.status==200,"nonexact upstream URL")
        while chunk:=res.read(1024*1024):
            total+=len(chunk);require(total<=size,"download exceeded bound")
            h.update(chunk);f.write(chunk)
    require(h.hexdigest()==digest,"upstream digest mismatch")
    return total
def main():
    p=argparse.ArgumentParser();p.add_argument("--keyring",type=P,required=True);p.add_argument("--receipt",type=P,required=True);a=p.parse_args()
    require(not a.receipt.exists(),"fresh receipt path required")
    key=a.keyring.resolve(strict=True);require(sha(key)==KEY,"public keyring mismatch")
    rows=read_lock("firefox-16.json","ae636a2e28f96d791ec61da3413965da9f3c17f1993cf680a0a3f3b77884715f",16)
    results=[]
    with tempfile.TemporaryDirectory(prefix="firefox-public-upstream-") as d:
        t=P(d);home=t/"gpg";home.mkdir(mode=0o700)
        binary_key=prepare_keyring(key,home)
        for r in rows:
            name=r["filename"];require(re.fullmatch(r"[A-Za-z0-9_.+@:-]+\.pkg\.tar\.xz",name),"unsafe filename")
            url=MIRROR+name;require(r["url"]==url,"unexpected upstream URL")
            pkg=t/name;sig=t/(name+".sig")
            require(get(url,pkg,r["bytes"],r["sha256"])==r["bytes"],"wrong archive size")
            get(url+".sig",sig,65536,r["sig_sha256"])
            signature(pkg,sig,binary_key,home)
            with tarfile.open(pkg,"r:xz") as tf:
                infos=[m for m in tf if m.name.removeprefix("./")==".PKGINFO"]
                require(len(infos)==1 and infos[0].isfile() and infos[0].size<1024*1024,"package metadata malformed")
                f=package_fields(tf.extractfile(infos[0]).read())
            require(f.get("pkgname")==[r["name"]] and f.get("pkgver")==[r["version"]] and f.get("arch")==[r["arch"]],"signed package identity mismatch")
            results.append({**r,"verified_signer":FPR,"declared_dependencies":f.get("depend",[]),"declared_provides":f.get("provides",[])})
        a.receipt.write_text(json.dumps({"status":"UPSTREAM_16_SIGNATURE_AND_IDENTITY_PASS_ONLY","keyring_sha256":KEY,"results":results,"ALPM_real_solver":False,"ABI_accepted":False,"runtime_tested":False},indent=2)+"\n")
if __name__=="__main__": main()

