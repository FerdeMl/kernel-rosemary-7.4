"""Prepare a scoped CLI CMake tree from already signature-verified source and exact patched bytes. No build."""
from pathlib import Path as P
import hashlib,json,sys,re
def h(b):return hashlib.sha256(b).hexdigest()
src=P(sys.argv[1]).resolve();dst=P(sys.argv[2]);members=json.loads(P(sys.argv[3]).read_bytes());top=P(sys.argv[4]).read_bytes();patch=json.loads(P(sys.argv[5]).read_bytes())['changed']
assert set(patch)=={'kcms/colors/plasma-apply-colorscheme.cpp'} and not dst.exists()
cmake=(src/'kcms/colors/CMakeLists.txt').read_bytes()
assert h(cmake)==members['kcms/colors/CMakeLists.txt']
prefix=b'add_definitions(-DTRANSLATION_DOMAIN=\\"kcm_colors\\")'
# The line itself must be exactly the published upstream definition.
line=cmake.splitlines(keepends=True)[0];assert line.rstrip(b'\r\n')==prefix
start=cmake.index(b'qt_add_dbus_adaptor(');stop=cmake.index(b'kcoreaddons_add_plugin(plasma_accentcolor_service')
fragment=cmake[start:stop]
target_names=re.findall(rb'add_executable\(([A-Za-z0-9-]+)',fragment)
assert target_names==[b'plasma-apply-colorscheme']
assert b'target_link_libraries(plasma-apply-colorscheme' in fragment and b'PW::KWorkspace' in fragment and b'X11::X11' in fragment
dst.mkdir()
(dst/'CMakeLists.txt').write_bytes(top)
for p,sha in members.items():
 if p=='kcms/colors/CMakeLists.txt':continue
 base=src/p
 data=base.read_bytes();assert base.is_file() and not base.is_symlink()
 if p in patch:sha=patch[p]['patchedSourceSha256']
 assert h(data)==sha,p
 f=dst/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
(dst/'kcms/colors/CMakeLists.txt').write_bytes(line+b'\n'+fragment)
print('SCOPED_UPSTREAM_CLI_TARGET_EXACT',h(fragment),'support files',len(members)-1)
