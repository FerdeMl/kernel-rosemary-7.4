// SPDX-License-Identifier: GPL-2.0-or-later
#include "probe.h"
#include <QFile>
#include <QFileInfo>
#include <QSet>
#include <QtEndian>
#include <zlib.h>
#ifdef Q_OS_UNIX
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
namespace {
using U=quint64;
quint16 u16(const QByteArray &b,qsizetype p){return qFromLittleEndian<quint16>(b.constData()+p);}
quint32 u32(const QByteArray &b,qsizetype p){return qFromLittleEndian<quint32>(b.constData()+p);}
quint64 u64(const QByteArray &b,qsizetype p){return qFromLittleEndian<quint64>(b.constData()+p);}
bool range(U off,U len,U total){return off<=total&&len<=total-off;}
struct Reader{
 QFile file; U total=0,readBytes=0;
 QByteArray get(U offset,U n){
  if(n>4*1024*1024||readBytes+n>8*1024*1024||!range(offset,n,total)||!file.seek(qint64(offset)))return {};
  readBytes+=n;auto b=file.read(qint64(n));return U(b.size())==n?b:QByteArray();
 }
};
QVariantMap reject(const char*code){return {{"ok",false},{"code",code}};}
QVariantMap good(QString route,QString fmt){return {{"ok",true},{"route",route},{"format",fmt},{"level","format-only"},{"runnable",false},{"authenticity","not-verified"}};}
QVariantMap elf(Reader&r,const QByteArray&h){
 if(h.size()<52||uchar(h[5])!=1||uchar(h[6])!=1||u32(h,20)!=1)return reject("elf-header");
 bool x64=h[4]==2;if(!x64&&h[4]!=1)return reject("elf-class");
 if(h.size()<(x64?64:52))return reject("elf-short");U mach=u16(h,18);QString name;
 if(x64&&mach==183)name="arm64";else if(x64&&mach==62)name="amd64";else if(!x64&&mach==3)name="i386";else return reject("elf-arch");
 int type=u16(h,16);if(type!=2&&type!=3)return reject("not-program");
 U start=x64?u64(h,24):u32(h,24),off=x64?u64(h,32):u32(h,28);
 int p=x64?52:40;U eh=u16(h,p),step=u16(h,p+2),count=u16(h,p+4);
 if(eh!=(x64?64:52)||step!=(x64?56:32)||!count||count>1024||off<eh||!start)return reject("elf-table");
 auto ph=r.get(off,step*count);if(U(ph.size())!=step*count)return reject("elf-table");
 bool executable=false,interp=false;
 for(U i=0;i<count;i++){auto z=ph.mid(qsizetype(i*step),qsizetype(step));auto t=u32(z,0);U fo=x64?u64(z,8):u32(z,4),va=x64?u64(z,16):u32(z,8),fs=x64?u64(z,32):u32(z,16),ms=x64?u64(z,40):u32(z,20);
  if(!range(fo,fs,r.total)||(t==1&&fs>ms))return reject("elf-segment");
  if(t==1&&((x64?u32(z,4):u32(z,24))&1)&&start>=va&&start-va<fs)executable=true;
  if(t==3){if(fs<3||fs>4096)return reject("elf-interpreter");auto s=r.get(fo,fs);if(s.size()!=qsizetype(fs)||s[0]!='/'||s.back()!=0||s.indexOf('\0')!=s.size()-1||interp)return reject("elf-interpreter");interp=true;}
 }
 if(!executable||(type==3&&!interp))return reject("not-confirmed-executable");
 return good(name,"ELF");
}
QVariantMap pe(Reader&r,const QByteArray&h){
 if(h.size()<64)return reject("pe-short");U off=u32(h,60);if(off<64||off>16*1024*1024)return reject("pe-offset");
 auto co=r.get(off,24);if(co.size()!=24||co.left(4)!=QByteArray("PE\0\0",4))return reject("pe-header");
 auto m=u16(co,4),sections=u16(co,6),size=u16(co,20),flags=u16(co,22);
 bool x64=m==0x8664;QString route=x64?"win64":m==0x014c?"win32":m==0xaa64?"winarm64":"";
 if(route.isEmpty()||(!((flags&2)!=0))||(flags&(0x2000|0x1000))||!sections||sections>96||size<96||size>2048)return reject("pe-type");
 auto oh=r.get(off+24,size);bool is64=x64||m==0xaa64;
 if(oh.size()!=size||u16(oh,0)!=(is64?0x20b:0x10b)||size<(is64?112:96)||!u32(oh,16)||(u16(oh,68)!=2&&u16(oh,68)!=3))return reject("pe-optional");
 int dir=is64?112:96;U nd=u32(oh,dir-4),entry=u32(oh,16);if(nd>16||!range(dir,nd*8,size))return reject("pe-directory");
 if(nd>14&&(u32(oh,dir+14*8)||u32(oh,dir+14*8+4)))return reject("managed-pe-not-classified");
 auto st=r.get(off+24+size,sections*40);if(st.size()!=sections*40)return reject("pe-sections");bool entryFile=false;
 for(int i=0;i<sections;i++){auto s=st.mid(i*40,40);U va=u32(s,12),raw=u32(s,16),fo=u32(s,20);
  if(raw&&!range(fo,raw,r.total))return reject("pe-sections");
  if((u32(s,36)&0x20000000U)&&entry>=va&&entry-va<raw)entryFile=true;
 }
 if(!entryFile)return reject("pe-entry");return good(route,"PE");
}
// Require the compiled Android binary XML root element "manifest" in its string pool.
// Structure only; no OS app identity, signature, package installation or native ABI is inferred.
bool manifest(const QByteArray &x){
 if(x.size()<8||u16(x,0)!=3||u16(x,2)!=8||u32(x,4)!=U(x.size()))return false;
 QByteArray pool;U count=0,start=0,head=0,stringsEnd=0;bool utf8=false;
 for(U o=8;o<U(x.size());){if(!range(o,8,x.size()))return false;U t=u16(x,o),h=u16(x,o+2),n=u32(x,o+4);
  if(h<8||n<h||!range(o,n,x.size()))return false;
  if(t==1){if(!pool.isEmpty()||h<28)return false;pool=x.mid(o,n);count=u32(pool,8);U styles=u32(pool,12);head=h;start=u32(pool,20);stringsEnd=u32(pool,24);if(!stringsEnd)stringsEnd=n;utf8=(u32(pool,16)&0x100);
   if(count>65536||styles>65536||!range(h,(count+styles)*4,start)||start>stringsEnd||stringsEnd>n)return false;}
  else if(t==0x0102){if(h!=16||n<36||pool.isEmpty())return false;auto idx=u32(x,o+h+4);if(idx>=count||!range(head+idx*4,4,pool.size()))return false;
   U q=start+u32(pool,head+idx*4); if(utf8){return range(q,11,stringsEnd)&&uchar(pool[q])==8&&uchar(pool[q+1])==8&&pool.mid(q+2,9)==QByteArray("manifest\0",9);}
   return range(q,20,stringsEnd)&&u16(pool,q)==8&&pool.mid(q+2,18)==QByteArray("m\0a\0n\0i\0f\0e\0s\0t\0\0\0",18);}
  o+=n;
 }
 return false;
}
QVariantMap apk(Reader&r){
 U endSz=qMin<U>(65557,r.total);auto tail=r.get(r.total-endSz,endSz);
 int e=tail.lastIndexOf(QByteArray("PK\5\6",4));if(e<0||e+22>tail.size()||e+22+u16(tail,e+20)!=tail.size())return reject("zip-end");
 U n=u16(tail,e+10),bytes=u32(tail,e+12),o=u32(tail,e+16);
 if(u16(tail,e+4)||u16(tail,e+6)||n!=u16(tail,e+8)||!n||n>4096||!bytes||bytes>4*1024*1024||!range(o,bytes,r.total-endSz+e)||o+bytes!=r.total-endSz+e)return reject("zip-layout");
 auto c=r.get(o,bytes);if(U(c.size())!=bytes)return reject("zip-central");QSet<QByteArray> seen;QByteArray plain;U at=0;
 for(U i=0;i<n;i++){
  if(!range(at,46,bytes)||u32(c,at)!=0x02014b50)return reject("zip-central");
  U nl=u16(c,at+28),extra=u16(c,at+30),comment=u16(c,at+32);if(!nl||nl>1024||!range(at+46,nl+extra+comment,bytes))return reject("zip-name");
  auto name=c.mid(at+46,nl);if(name.contains('\0')||name.startsWith('/')||name.contains('\\')||name.split('/').contains("..")||seen.contains(name))return reject("zip-name");seen.insert(name);
  if(name=="AndroidManifest.xml"){
   U flags=u16(c,at+8),method=u16(c,at+10),crc=u32(c,at+16),packed=u32(c,at+20),size=u32(c,at+24),lo=u32(c,at+42);
   if(flags&0x2041U||(method!=0&&method!=8)||packed<1||packed>1024*1024||size<8||size>1024*1024)return reject("apk-manifest");
   auto l=r.get(lo,30);if(l.size()!=30||u32(l,0)!=0x04034b50||u16(l,6)!=flags||u16(l,8)!=method||r.get(lo+30,u16(l,26))!=name)return reject("apk-manifest");
   U data=lo+30+u16(l,26)+u16(l,28);if(!range(data,packed,o))return reject("apk-manifest");auto input=r.get(data,packed);if(U(input.size())!=packed)return reject("apk-manifest");
   if(method==0){if(size!=packed)return reject("apk-manifest");plain=input;}else{
    plain.resize(qsizetype(size));z_stream z{};z.next_in=reinterpret_cast<Bytef*>(input.data());z.avail_in=packed;z.next_out=reinterpret_cast<Bytef*>(plain.data());z.avail_out=size;
    if(inflateInit2(&z,-MAX_WBITS)!=Z_OK)return reject("apk-inflate");int rc=inflate(&z,Z_FINISH);inflateEnd(&z);
    if(rc!=Z_STREAM_END||z.total_in!=packed||z.total_out!=size)return reject("apk-inflate");
   }
   if(crc32(0,reinterpret_cast<const Bytef*>(plain.constData()),plain.size())!=crc||!manifest(plain))return reject("apk-manifest");
  }
  at+=46+nl+extra+comment;
 }
 if(at!=bytes||plain.isEmpty())return reject("not-apk");return good("android","APK");
}
}
QVariantMap probe(const QUrl &url){
 if(!url.isLocalFile()||!url.host().isEmpty()||url.hasQuery()||url.hasFragment())return reject("local-only");
 QString path=url.toLocalFile();QFileInfo fi(path);
 if(!fi.isAbsolute()||fi.isSymLink()||!fi.isFile())return reject("regular-file-only");
 Reader r;
#ifdef Q_OS_UNIX
 auto enc=QFile::encodeName(path);int fd=::open(enc.constData(),O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return reject("open");
 struct stat st{};if(fstat(fd,&st)!=0||!S_ISREG(st.st_mode)){::close(fd);return reject("regular-file-only");}
 if(!r.file.open(fd,QIODevice::ReadOnly,QFileDevice::AutoCloseHandle)){::close(fd);return reject("open");}
#else
 r.file.setFileName(path);if(!r.file.open(QIODevice::ReadOnly))return reject("open");
#endif
 auto actual=r.file.size();if(actual<8||U(actual)>8ULL*1024*1024*1024)return reject("file-size");r.total=actual;
 auto h=r.get(0,qMin<U>(64,r.total));QVariantMap out;
 if(h.startsWith("\177ELF"))out=elf(r,h);else if(h.startsWith("MZ"))out=pe(r,h);else if(h.startsWith("PK\3\4"))out=apk(r);else return reject("unsupported");
 if(out.value("ok").toBool()) {out["fileName"]=fi.fileName();out["readBytes"]=qulonglong(r.readBytes);}
 return out;
}