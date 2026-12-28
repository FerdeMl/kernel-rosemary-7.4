"""Synthetic headers only; never executable, installed or copied from any game."""
import io, pathlib, struct, sys, zipfile
out=pathlib.Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
def elf(name,arch):
    wide=arch!=3; eh=64 if wide else 52; ph=56 if wide else 32
    b=bytearray(256);b[:7]=bytes([127,69,76,70,2 if wide else 1,1,1])
    struct.pack_into('<HHI',b,16,2,arch,1)
    if wide:
        struct.pack_into('<QQQ',b,24,0x1000+192,eh,0)
        struct.pack_into('<HHH',b,52,eh,ph,1)
        struct.pack_into('<IIQQQQQQ',b,eh,1,5,0,0x1000,0,256,256,4096)
    else:
        struct.pack_into('<III',b,24,0x1000+192,eh,0)
        struct.pack_into('<HHH',b,40,eh,ph,1)
        struct.pack_into('<IIIIIIII',b,eh,1,0,0x1000,0,256,256,5,4096)
    (out/name).write_bytes(b)
def pe(name,machine):
    wide=machine!=0x14c;size=112 if wide else 96;b=bytearray(512);b[:2]=b'MZ';struct.pack_into('<I',b,60,64)
    b[64:68]=b'PE\0\0';struct.pack_into('<HH',b,68,machine,1);struct.pack_into('<HH',b,84,size,2)
    o=88;struct.pack_into('<H',b,o,0x20b if wide else 0x10b);struct.pack_into('<I',b,o+16,0x1000);struct.pack_into('<H',b,o+68,2)
    s=o+size;struct.pack_into('<IIII',b,s+8,64,0x1000,64,400);struct.pack_into('<I',b,s+36,0x60000020)
    (out/name).write_bytes(b)
for n,m in [('native.dat',183),('x86',3),('x64.exe',62)]:elf(n,m)
for n,m in [('win32.bin',0x14c),('win64.bin',0x8664),('winarm.apk',0xaa64)]:pe(n,m)
pool=struct.pack('<HHIIIIII',1,28,44,1,0,0x100,32,0)+struct.pack('<I',0)+b'\x08\x08manifest\x00\x00'
start=struct.pack('<HHIII',0x102,16,36,1,0xffffffff)+struct.pack('<IIHHHHHH',0xffffffff,0,20,20,0,0,0,0)
end=struct.pack('<HHIIIII',0x103,16,24,1,0xffffffff,0xffffffff,0)
axml=struct.pack('<HHI',3,8,8+len(pool)+len(start)+len(end))+pool+start+end
for name,alg,contents in [('android.dat',zipfile.ZIP_DEFLATED,axml),('android-store.zip',zipfile.ZIP_STORED,axml),('not-android.apk',zipfile.ZIP_STORED,b'only text')]:
    with zipfile.ZipFile(out/name,'w',alg) as z:z.writestr('AndroidManifest.xml',contents)
(out/'wrong.exe').write_bytes(b'text with no executable header');(out/'short').write_bytes(b'ELF')
