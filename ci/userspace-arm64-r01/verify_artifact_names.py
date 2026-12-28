#!/usr/bin/env python3
"""Cross-check exact package output identities BEFORE expensive build/acquisition.
Pure static read-only check, not a substitute for signed package/export hash gates.
"""
import argparse,ast,hashlib,json,pathlib,re,shlex
P=pathlib.Path

def req(c,m):
 if not c:raise ValueError('HOLD_ARTIFACT_NAME_CONTRACT: '+m)
def unique(pattern,text,label):
 v=re.findall(pattern,text,re.M);req(len(v)==1,label+' unique declaration');return v[0]
def load(root):
 names=['mobile/PKGBUILD','settings/PKGBUILD','merkuro/PKGBUILD','runner_install_and_build.sh','verify_outputs.py','settings/verify_build.py','settings/test_build_guards.py','mobile/BUILD-MANIFEST.json','settings/BUILD-PROVENANCE.json','build_targets.sh']
 return {n:(root/n).read_text('utf8') for n in names}
def check(files,workflow):
 packages={}
 for d,n in [('mobile','plasma-mobile'),('settings','plasma-settings'),('merkuro','merkuro')]:
  src=files[d+'/PKGBUILD'];fields={k:unique(r'^'+k+r'=([A-Za-z0-9_.+-]+)$',src,d+' '+k) for k in ('pkgname','pkgver','pkgrel')};req(fields['pkgname']==n,'pkgname '+d);packages[n]=fields['pkgver']+'-'+fields['pkgrel']
 artifact={k:f'{k}-{v}-aarch64.pkg.tar.xz' for k,v in packages.items()}
 # Exact 12 inner output filenames; generated package identities are derived from PKGBUILDs.
 inner={'BUILD-RECEIPT.json','KCLOCK-PROTOCOL-RECEIPT.json','MERKURO-ALPM-RECEIPT.json','ROSEMARY-LAB-PACKAGE-PUBLIC.asc','SETTINGS-PACKAGE-RECEIPT.json','kclock','plasma-login-greeter','rosemary-games-arm64.tar.gz',*artifact.values(),artifact['merkuro']+'.sig'}
 outer=inner|{'ALPM-RECEIPT.json','BOOTSTRAP-PACKAGES.names','FIREFOX-UPSTREAM-RECEIPT.json','PUBLIC-ACQUISITION-RECEIPT.json','REMOVED-BOOTSTRAP-EXTRAS.names','SHA256SUMS','SOURCE-RECEIPT.json','installed-build-root.tsv'}
 req(len(inner)==12 and len(outer)==20,'set cardinality')
 def array(pattern,s,expected,label):
  v=shlex.split(unique(pattern,s,label));req(len(v)==len(set(v))==len(expected) and set(v)==expected,label+' exact package/receipt paths')
 array(r'^\s*local -a payload=\(([^\n]+)\)$',files['runner_install_and_build.sh'],inner,'inner runner')
 array(r'^\s*expected=\(([^\n]+)\)$',workflow,outer,'outer workflow')
 # Verify package/version maps embedded in actual receipt validators, not merely file strings.
 def dicts(name):
  return [x for n in ast.walk(ast.parse(files[name])) if isinstance(n,ast.Dict) for x in [n] if all(isinstance(k,ast.Constant) and isinstance(v,ast.Constant) for k,v in zip(n.keys,n.values))]
 output_maps=[ast.literal_eval(n) for n in dicts('verify_outputs.py') if {k.value for k in n.keys}==set(packages)]
 req(output_maps==[packages],'verify_outputs version map')
 settings_maps=[ast.literal_eval(n) for n in dicts('settings/verify_build.py') if {k.value for k in n.keys}=={'pkgname','pkgver','arch'}]
 req(settings_maps==[{'pkgname':'plasma-settings','pkgver':packages['plasma-settings'],'arch':'aarch64'}],'Settings receipt identity')
 req(unique(r"^def fake\([^\n]*?version=b'([^']+)'",files['settings/test_build_guards.py'],'Settings guard fixture version')==packages['plasma-settings'],'Settings test fixture version')
 req(json.loads(files['mobile/BUILD-MANIFEST.json'])['version']==packages['plasma-mobile'],'Mobile BUILD-MANIFEST version')
 req(json.loads(files['settings/BUILD-PROVENANCE.json'])['candidate_package']=='plasma-settings '+packages['plasma-settings']+' aarch64','Settings BUILD-PROVENANCE version')
 req(unique(r'(?m)^.*?= (merkuro-[A-Za-z0-9_.+-]+-aarch64\.pkg\.tar\.xz) \]\]$',files['build_targets.sh'],'Merkuro build target')==artifact['merkuro'],'Merkuro makepkg output name')
 # Keep the exact 20-file check and SHA validation, 21 after FINAL-SHA256SUMS.
 for token in ('sha256sum --strict -c SHA256SUMS','(printf \'%s\\n\' "${expected[@]}" | LC_ALL=C sort) | cmp -s - <(find . -mindepth 1 -maxdepth 1 -printf \'%f\\n\' | LC_ALL=C sort)','sha256sum --strict -c FINAL-SHA256SUMS','test "$(wc -l < FINAL-SHA256SUMS)" = 20'):
  req(token in workflow,'existing outer export guard absent: '+token[:30])
 # No stale candidate package literal in any of the checked recipe declarations.
 for label,s in {**files,'workflow':workflow}.items():
  for name in ('plasma-mobile','plasma-settings'):
   found=re.findall(re.escape(name)+r'-[0-9][A-Za-z0-9.]+-[0-9][A-Za-z0-9.]*-aarch64\.pkg\.tar\.xz',s)
   req(all(x==artifact[name] for x in found),label+' stale artifact literal '+name)
 return inner,outer,artifact

def selftest(files,workflow,result):
 inner,outer,artifact=result;n=artifact['plasma-mobile'];m=artifact['plasma-settings'];baseline=[('outer stale Mobile',files,workflow.replace(n,n.replace('-aarch64','9-aarch64'))),('outer stale Settings',files,workflow.replace(m,m.replace('-aarch64','9-aarch64'))),('outer duplicate',files,workflow.replace(n,m)),('outer missing',files,workflow.replace(' '+n,'')),('outer extra',files,workflow.replace(n,n+' bogus.bin')),('outer missing final hash guard',files,workflow.replace('sha256sum --strict -c FINAL-SHA256SUMS','true'))]
 for label,key,old,new in [('runner stale','runner_install_and_build.sh',n,n.replace('-aarch64','9-aarch64')),('output validator stale','verify_outputs.py',artifact['plasma-mobile'].removeprefix('plasma-mobile-').removesuffix('-aarch64.pkg.tar.xz'), '0.0.0-0'),('Settings manifest stale','settings/BUILD-PROVENANCE.json',artifact['plasma-settings'].removeprefix('plasma-settings-').removesuffix('-aarch64.pkg.tar.xz'),'0.0.0-0'),('Mobile manifest stale','mobile/BUILD-MANIFEST.json',artifact['plasma-mobile'].removeprefix('plasma-mobile-').removesuffix('-aarch64.pkg.tar.xz'),'0.0.0-0'),('PKGBUILD drift','mobile/PKGBUILD','pkgrel='+artifact['plasma-mobile'].rsplit('-',3)[2],'pkgrel=99')]:
  bad=dict(files);req(old in bad[key],'selftest anchor '+label);bad[key]=bad[key].replace(old,new,1);baseline.append((label,bad,workflow))
 for label,f,w in baseline:
  try:check(f,w)
  except ValueError:continue
  raise ValueError('selftest accepted negative '+label)
 return len(baseline)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--recipe',type=P,required=True);ap.add_argument('--workflow',type=P,required=True);args=ap.parse_args();files=load(args.recipe);workflow=args.workflow.read_text('utf8');r=check(files,workflow);negative=selftest(files,workflow,r);print(f'ARTIFACT_NAME_PREFLIGHT_PASS inner={len(r[0])} outer={len(r[1])} final={len(r[1])+1} negatives={negative}')
if __name__=='__main__':main()