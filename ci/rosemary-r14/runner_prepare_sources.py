"""Verify KDE source tarballs using documented primary plus exact signature issuer."""
import argparse,hashlib,json,os,pathlib,platform,subprocess,urllib.request
P=pathlib.Path
KEYS={
'58743C0A93487794BC44ECE873C3D7758E7A544A':'bbdc56fda4cad8521a5d43f96b66f3d3d80986c08c3eb83f112f533e5abb6542',
'D81C0CB38EB725EF6691C385BB463350D6EF31EF':'58de00d291ba41adf03e4b8d4f1bdb4b218c981b1f6efb10faf8ba010322af2a'}
SRC=[
('plasma-mobile-6.8.4.tar.xz','https://download.kde.org/stable/plasma/6.8.4/',6596556,'80f0b0f0d5d38c26a4898f9df3d2def9b439b7ff98d639ea21dcadd323e41067','a22960800139f8650c546ff902d1b00ec40e470e87482a3826d1df515bd89f9a','FCAB0BE4409158D0DA74C07B9F027EB21F7D0A18','58743C0A93487794BC44ECE873C3D7758E7A544A'),
('plasma-login-manager-6.8.4.tar.xz','https://download.kde.org/stable/plasma/6.8.4/',156928,'992ccbe561d4128250a0ebb6305688c0a8132829a1e7a86da7fd684249da04b3','de8b1c7a4e38fb4f6af58ac8448938f2781770e2f5e7d93ad7c1070f23b13e7d','FCAB0BE4409158D0DA74C07B9F027EB21F7D0A18','58743C0A93487794BC44ECE873C3D7758E7A544A'),
('plasma-settings-26.12.0.tar.xz','https://download.kde.org/stable/release-service/26.12.0/src/',110832,'af36de926caf9e5ac15c24cee9fe90bc02af982620b118db3e549e9adeeb69ed','c3c0de3512728da4c1d8196cb9cf0f7f581a57cf5c414431adaf2f9e316fb043','D81C0CB38EB725EF6691C385BB463350D6EF31EF','D81C0CB38EB725EF6691C385BB463350D6EF31EF'),
('kclock-26.12.0.tar.xz','https://download.kde.org/stable/release-service/26.12.0/src/',749512,'b46fc77a9dda69aa41086ecd79d3a7f25daba110a20d73f124384a66c2084c78','b65e93c2450b46e1e03edb0de3b6dc67e9efb79b7f348960d7bb62ef93e3edd5','D81C0CB38EB725EF6691C385BB463350D6EF31EF','D81C0CB38EB725EF6691C385BB463350D6EF31EF'),
('merkuro-26.12.0.tar.xz','https://download.kde.org/stable/release-service/26.12.0/src/',994256,'f970ecd3221b70de7bfa56cbefcfb21b4987110f0a457de532263310d629d116','44083424b0eb395799c71fe8f975818c427983c89ca29b6ba4e7d51f0356a9ea','D81C0CB38EB725EF6691C385BB463350D6EF31EF','D81C0CB38EB725EF6691C385BB463350D6EF31EF')]
SRC = [item for item in SRC if not item[0].startswith('merkuro-')]
SRC += [
('plasma-nm-6.8.4.tar.xz','https://download.kde.org/stable/plasma/6.8.4/',1716648,'74111ea898fa1fc5f72c895f22a261d1c8c2a4990ba6b4991be7458258570ced','02c3913c7ce90b3a710a503768e49417b1f5288dfa0f0d630e7aabd2f6c6b9d4','FCAB0BE4409158D0DA74C07B9F027EB21F7D0A18','58743C0A93487794BC44ECE873C3D7758E7A544A'),
('plasma-workspace-6.8.4.tar.xz','https://download.kde.org/stable/plasma/6.8.4/',19415740,'3e2038802b7317ffdd11d43282e92447dd8586bb564561b95e3273879d27f918','4391c3e61cacfa95ee1b48e50bf8b1acd65b5100f7f5e15707cca1015a9199e8','FCAB0BE4409158D0DA74C07B9F027EB21F7D0A18','58743C0A93487794BC44ECE873C3D7758E7A544A')]
def req(ok,msg):
 if not ok:raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def valid(text,issuer,primary):
 matches=[]
 bad={'BADSIG','ERRSIG','EXPSIG','EXPKEYSIG','REVKEYSIG','NO_PUBKEY','KEYEXPIRED','SIGEXPIRED','FAILURE','NODATA'}
 for line in text.splitlines():
  if not line.startswith('[GNUPG:] '):continue
  f=line.split()[1:];req(f and f[0] not in bad,'bad GnuPG status')
  if f[0]=='VALIDSIG':
   req(len(f)>=11 and f[1]==issuer and f[-1]==primary,'KDE signature key/subkey mismatch');matches.append(f[1])
 req(matches==[issuer],'valid signature missing/duplicate')
def main():
 a=argparse.ArgumentParser();a.add_argument('--pins',type=P,required=True);a.add_argument('--stage',type=P,required=True);o=a.parse_args()
 req(platform.machine()=='aarch64' and platform.system()=='Linux' and os.environ.get('GITHUB_ACTIONS')=='true','native GH runner only')
 root=o.stage.resolve(); req(root.parent==P(os.environ['RUNNER_TEMP']).resolve() and root.name=='rosemary-userspace-r01' and (root/'ACQUISITION-RECEIPT.json').is_file(),'verified acquisition workspace')
 dest=root/'sources';dest.mkdir(mode=0o700);home=dest/'gnupg';home.mkdir(mode=0o700)
 for f,h in KEYS.items():
  key=o.pins/('kde-'+f+'.asc');req(key.is_file() and not key.is_symlink() and digest(key)==h,'KDE key hash');subprocess.run(['gpg','--homedir',str(home),'--batch','--import',str(key.resolve())],check=True,capture_output=True,timeout=60)
 got=[]
 for name,url,size,h,sigh,issuer,primary in SRC:
  sig=(o.pins/(name+'.sig')).resolve();req(sig.is_file() and digest(sig)==sigh,'KDE signature pin');archive=dest/name
  with urllib.request.urlopen(url+name,timeout=45) as f:
   req(f.geturl().startswith('https://'),'non-TLS source redirect');b=f.read(size+1)
  req(len(b)==size and hashlib.sha256(b).hexdigest()==h,'KDE source hash/size');archive.write_bytes(b)
  keyring=dest/(primary+'.gpg')
  if not keyring.exists():
   with keyring.open('xb') as out:subprocess.run(['gpg','--homedir',str(home),'--batch','--export',primary],stdout=out,check=True,timeout=60)
  q=subprocess.run(['gpgv','--homedir',str(home),'--keyring',str(keyring),'--status-fd','1',str(sig),str(archive)],check=True,capture_output=True,text=True,timeout=60);valid(q.stdout,issuer,primary)
  (dest/(name+'.sig')).write_bytes(sig.read_bytes());got.append({'file':name,'sha256':h,'signature_sha256':sigh,'primary':primary,'issuer':issuer})
 (dest/'SOURCE-RECEIPT.json').write_text(json.dumps({'status':'KDE_SIX_SIGNED_SOURCES_PASS_NO_BUILD','sources':got},indent=2)+'\n');print('KDE_SIX_SIGNED_SOURCES_PASS_NO_BUILD')
if __name__=='__main__':main()
