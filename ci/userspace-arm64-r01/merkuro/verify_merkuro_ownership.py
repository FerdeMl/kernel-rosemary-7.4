"""Verify exact package ownership delta and actual disposable ALPM installation; no host/production operations."""
import argparse,hashlib,json,pathlib,re,tarfile,os
P=pathlib.Path
MAIL={"usr/bin/merkuro-mail","usr/share/applications/org.kde.merkuro.mail.desktop","usr/share/config.kcfg/merkuro-mail.kcfg","usr/share/knotifications6/merkuro.mail.notifyrc","usr/share/metainfo/org.kde.merkuro.mail.metainfo.xml"}|{f"usr/share/icons/hicolor/{n}x{n}/apps/org.kde.merkuro.mail.png" for n in (16,24,32,48,128,256)}
STOCK_SHA="2217a3ab534aca7d19023e6ed02e3c68cc6a4e8a995952bfa043acea8ffe9264"
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
 with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def archive(path,version):
 req(path.is_file() and not path.is_symlink(),"package path")
 files={};info={}
 with tarfile.open(path,"r:xz") as t:
  for m in t:
   name=m.name.removeprefix("./").rstrip("/")
   req(name not in ("","..") and not name.startswith("/") and "\\" not in name and not any(x in ("",".","..") for x in name.split("/")),"unsafe member")
   if name==".PKGINFO":
    req(m.isfile() and m.size<1024*1024,"package metadata")
    for line in t.extractfile(m).read().decode().splitlines():
     if " = " in line and not line.startswith("#"):
      k,v=line.split(" = ",1);info.setdefault(k,[]).append(v)
    continue
   if name in (".BUILDINFO",".MTREE"):continue
   req(name=="usr" or name.startswith("usr/"),"scope "+name)
   if m.isdir():continue
   req(name not in files,"duplicate path")
   if m.issym():files[name]={"type":"symlink","target":m.linkname}
   elif m.isfile():files[name]={"type":"file","sha256":sha(t.extractfile(m).read()),"mode":m.mode}
   else:raise ValueError("unexpected file type "+name)
 req(info.get("pkgname")==["merkuro"] and info.get("pkgver")==[version] and info.get("arch")==["aarch64"],"package identity")
 return info,files
def check_presence(files,absent):
 for name,x in files.items():
  p=P("/")/name
  if x["type"]=="symlink":req(p.is_symlink() and os.readlink(p)==x["target"],"installed symlink "+name)
  else:req(p.is_file() and not p.is_symlink() and digest(p)==x["sha256"] and (p.stat().st_mode&0o7777)==x["mode"],"installed regular "+name)
 for name in absent:
  p=P("/")/name;req(not p.exists() and not p.is_symlink(),"removed item still present "+name)
def main():
 a=argparse.ArgumentParser();a.add_argument("mode",choices=("package","replacement","rollback"));a.add_argument("stock",type=P);a.add_argument("candidate",type=P);x=a.parse_args()
 req(P("/.dockerenv").is_file() and os.environ.get("ROSEMARY_ISOLATED_BUILD")=="1" and os.uname().machine=="aarch64" and os.geteuid()==0,"disposable native container only")
 req(digest(x.stock)==STOCK_SHA,"stock archive pin")
 i,old=archive(x.stock,"26.12.0-1");j,new=archive(x.candidate,"26.12.0-1.2")
 req(set(old)-set(new)==MAIL and not set(new)-set(old),"ownership diff mismatch: removed="+str(sorted(set(old)-set(new)))+" new="+str(sorted(set(new)-set(old))))
 req(all(old[k]["type"]==new[k]["type"] and (old[k]["type"]!="symlink" or old[k]["target"]==new[k]["target"]) for k in new),"retained types/symlinks changed")
 req(sorted(i.get("depend",[]))==sorted(j.get("depend",[])),"dependency set changed")
 req({"usr/bin/merkuro-calendar","usr/bin/merkuro-contact","usr/share/applications/org.kde.merkuro.calendar.desktop","usr/share/applications/org.kde.merkuro.contact.desktop","usr/share/metainfo/org.kde.merkuro.metainfo.xml","usr/lib/libmerkuro_contact.so.26.12.0"}<=set(new),"required retained paths")
 if x.mode=="replacement":check_presence(new,MAIL)
 elif x.mode=="rollback":check_presence(old,set())
 print(json.dumps({"mode":x.mode,"stock_sha256":digest(x.stock),"derivative_sha256":digest(x.candidate),"removed_mail_paths":sorted(MAIL),"old_non_directory_owned_paths":len(old),"new_non_directory_owned_paths":len(new),"dependencies_unchanged":True,"retained_types_symlinks_match":True,"full_runtime_smoke":False}))
if __name__=="__main__":main()
