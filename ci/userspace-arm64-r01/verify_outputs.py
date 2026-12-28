"""Static post-build receipt; old ROM SONAME filename gate, runtime/ABI symbols still HOLD."""
import gettext,hashlib,io,json,pathlib,re,struct,subprocess,sys,tempfile
P=pathlib.Path
out=P(sys.argv[1]);old=json.loads(P(sys.argv[2]).read_text());allowed=set(old['library_names']);abi_issues=[]
assert old['sealed_sha256']=='9c8c801a88cbdfbd214cbc72c94afd0a196495a30d5ba1957f46c23e74444657'
def req(ok,msg):
 if not ok:raise SystemExit('HOLD: '+msg)
def sha(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def run(*a):return subprocess.check_output(a)
def elf_report(data,label,tmp):
 if not data.startswith(b'\x7fELF'):return None
 req(len(data)>=64 and data[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',data,18)[0]==183,'wrong ELF ABI '+label)
 tmp.write_bytes(data);dyn=run('readelf','-d',str(tmp)).decode(); needed=sorted(set(re.findall(r'\(NEEDED\).*?\[(.*?)\]',dyn)));missing=sorted(set(needed)-allowed)
 if missing:abi_issues.append('DT_NEEDED missing in unchanged ROM: '+label+' '+','.join(missing))
 rpath=re.findall(r'\((?:RUNPATH|RPATH)\).*?\[(.*?)\]',dyn)
 if rpath and not all(x in ('$ORIGIN',) for x in rpath):abi_issues.append('unexpected RPATH '+label+' '+str(rpath))
 version=run('readelf','--version-info',str(tmp)).decode();vneeded=re.findall(r'File:\s+(\S+).*?Cnt:\s+\d+',version)
 return {'path':label,'sha256':hashlib.sha256(data).hexdigest(),'needed':needed,'rpath':rpath,'version_need_file_names':vneeded,'version_info_sha256':hashlib.sha256(version.encode()).hexdigest()}
def pkginfo(f,kind):
 s=run('bsdtar','-xOf',str(f),'.PKGINFO').decode()
 fields={line.split(' = ',1)[0]:line.split(' = ',1)[1] for line in s.splitlines() if ' = ' in line and not line.startswith('#')}
 req(fields.get('pkgname')==kind and fields.get('arch')=='aarch64','package identity '+kind)
 req(fields.get('pkgver')=={'plasma-mobile':'6.8.4-1.5','plasma-settings':'26.12.0-1.4','merkuro':'26.12.0-1.2'}[kind],'package version')
 return hashlib.sha256(s.encode()).hexdigest()
meta={'.PKGINFO','.BUILDINFO','.MTREE'};targets=[];packages=[];locale_catalogs=[]
with tempfile.TemporaryDirectory(prefix='rosemary-elf-review-') as td:
 tmp=P(td)/'elf'
 for kind in ('plasma-mobile','plasma-settings','merkuro'):
  files=list(out.glob(kind+'-*.pkg.tar.*'));req(len(files)==1,'package count '+kind);f=files[0];pinfo=pkginfo(f,kind)
  raw=run('bsdtar','-tf',str(f)).decode().splitlines();names=[s.removeprefix('./') for s in raw];req(len(set(names))==len(names),'duplicate archive paths')
  for s in names:
   q=pathlib.PurePosixPath(s);req(not q.is_absolute() and '..' not in q.parts and '\\' not in s and (s in meta or s.startswith('usr/')),'package scope '+s)
  # Confirm actual compiled locale entries, not just PO source text.
  locale_expectations={
   'plasma-mobile':{
    'plasma_org.kde.plasma.private.mobileshell': [('@info:status quick setting is on','On'),('@info:status quick setting is off','Off'),(None,'Still opening…')],
    'plasma_org.kde.plasma.quicksetting.record': [('@action:button','Record Screen'),(None,'Tap to start recording')],
    'plasma_org.kde.plasma.mobileinitialstart': [(None,'Applying theme…'),(None,'Could not apply theme')],
    'plasma_org.kde.plasma.quicksetting.darkmode': [('@info:status','Applying…'),('@info:status','On'),('@info:status','Off')],
    'plasma_org.kde.plasma.quicksetting.battery': [(None,'No battery detected'),(None,'Unavailable')]},
   'plasma-settings':{'mobile.plasmasettings':[(None,'Search…'),('mobile battery status','No battery detected'),('mobile power profiles','Power profiles are unavailable.')]}}
  for domain,keys in locale_expectations.get(kind,{}).items():
   name='usr/share/locale/pt_BR/LC_MESSAGES/'+domain+'.mo';req(name in names,'missing locale '+name);b=run('bsdtar','-xOf',str(f),raw[names.index(name)]);req(0<len(b)<=8*1024**2,'locale bound '+name);tr=gettext.GNUTranslations(io.BytesIO(b))
   for context,key in keys:
    translated=tr.pgettext(context,key) if context else tr.gettext(key);req(translated and translated!=key,'untranslated locale '+domain+' '+key)
    if domain=='mobile.plasmasettings' and key=='Search…':req(translated=='Pesquisar…','incorrect search translation')
   locale_catalogs.append({'path':name,'sha256':hashlib.sha256(b).hexdigest(),'verified_translations':len(keys)})
  regular=[]
  for rawname,name in zip(raw,names,strict=True):
   if name.endswith('/') or name in meta:continue
   if name.startswith('usr/bin/') or (name.startswith('usr/lib/') and (re.search(r'\.so(?:\..+)?$',name) or '/kauth/' in name)):
    b=run('bsdtar','-xOf',str(f),rawname);req(len(b)<=32*1024**2,'ELF extraction bound');r=elf_report(b,name,tmp)
    if r:regular.append(r)
  req(regular,'no native binaries '+kind);targets+=regular;packages.append({'file':f.name,'sha256':sha(f),'pkginfo_sha256':pinfo,'payload_paths':names,'elf_count':len(regular)})
 f=out/'kclock';req(f.is_file() and not f.is_symlink(),'kclock missing');r=elf_report(f.read_bytes(),'/usr/bin/kclock',tmp);req(r is not None,'kclock not ELF');targets.append(r)
 f=out/'plasma-login-greeter';req(f.is_file() and not f.is_symlink(),'greeter missing');r=elf_report(f.read_bytes(),'/usr/lib/plasma-login-greeter',tmp);req(r is not None,'greeter not ELF');targets.append(r)
 f=out/'rosemary-games-arm64.tar.gz';req(f.is_file(),'launcher missing');paths=run('bsdtar','-tf',str(f)).decode().splitlines();req(set(paths)=={'usr/bin/rosemary-games','usr/share/applications/org.rosemary.GameLibrary.desktop','usr/share/icons/hicolor/scalable/apps/org.rosemary.GameLibrary.svg'},'launcher install scope');r=elf_report(run('bsdtar','-xOf',str(f),'usr/bin/rosemary-games'),'/usr/bin/rosemary-games',tmp);req(r is not None,'launcher not ELF');targets.append(r)
 desktop=run('bsdtar','-xOf',str(f),'usr/share/applications/org.rosemary.GameLibrary.desktop').decode();req('[Desktop Entry]' in desktop and re.search(r'^Exec=(?:/usr/bin/)?rosemary-games(?:\s|$)',desktop,re.M) and 'Terminal=false' in desktop,'launcher desktop invalid')
if abi_issues:
 for issue in abi_issues:print('HOLD: '+issue,file=sys.stderr)
 raise SystemExit('HOLD: '+str(len(abi_issues))+' output ELF ABI path/name mismatches; no receipt')
receipt={'status':'NATIVE_BUILD_OUTPUT_STATIC_SONAME_PASS_RUNTIME_ABI_HOLD','old_rom_sha256':old['sealed_sha256'],'packages':packages,'elf_outputs':targets,'locale_catalogs':locale_catalogs,'full_symbol_compatibility_checked':False,'physical_or_rom_update':False,'tests':'Settings makepkg check, launcher CTest/check-ui, Clock signed protocol probe/native build, Merkuro package guards passed before this receipt; runtime and separate ALPM replacement receipt pending'}
(out/'BUILD-RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');fns=sorted(p for p in out.iterdir() if p.is_file());(out/'SHA256SUMS').write_text(''.join(sha(f)+'  '+f.name+'\n' for f in fns));print(receipt['status'])
