from pathlib import Path
import contextlib, importlib.util, io, json, tempfile, unittest
from unittest.mock import patch

B=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('rosemary_verify_build',B/'verify_build.py')
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
files=(B/'STOCK-FILES.txt').read_text().splitlines()
elf=b'\x7fELF\x02\x01'+b'\0'*12+b'\xb7\x00'+b'\0'*40
def fake(index, symlink=False, machine=183, version=b'26.12.0-1.4'):
    def run(tool,*args):
        assert tool=='bsdtar'
        if args[0]=='-tf':
            return ('\n'.join(index)+'\n').encode()
        if args[0]=='-tvf':
            return ('\n'.join(('l' if symlink else '-')+'rw-r--r-- 0 root root 0 Jan 01 2026 '+k for k in index)+'\n').encode()
        if args[-1]=='.PKGINFO':
            return b'pkgname = plasma-settings\npkgver = '+version+b'\narch = aarch64\n'
        if args[-1]==v.EXE:
            return elf[:18]+machine.to_bytes(2,'little')+elf[20:]
        if args[-1]=='.BUILDINFO':
            return b'Synthetic controlled fixture; not a package'
        raise AssertionError(args)
    return run

class Guards(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.p=Path(self.tmp.name)/'synthetic.pkg.tar.zst'
        self.p.write_bytes(b'fixture; tool mocked')
        self.index=sorted(v.META)+files
    def tearDown(self):
        self.tmp.cleanup()
    def execute(self, fn):
        with patch.object(v,'run',fn),contextlib.redirect_stdout(io.StringIO()) as out:
            v.pkg(self.p,B/'STOCK-FILES.txt')
            return json.loads(out.getvalue())
    def test_fixture_exact_admitted(self):
        self.assertEqual(self.execute(fake(self.index))['payload_count'],86)
    def test_fixture_traversal_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index+['usr/../etc/shadow']))
    def test_fixture_duplicate_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index+[self.index[-1]]))
    def test_fixture_symlink_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index,symlink=True))
    def test_fixture_unexpected_stock_path_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index+['usr/bin/unexpected']))
    def test_fixture_wrong_elf_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index,machine=62))
    def test_fixture_wrong_package_version_held(self):
        with self.assertRaises(SystemExit): self.execute(fake(self.index,version=b'26.12.0-1'))
    def test_exact_shared_version_list(self):
        actual=v.versions((B/'INSTALLED-EXPECTED.tsv').read_text())
        self.assertEqual(len(actual),714)
        self.assertEqual(actual['qt6-base'],'6.12.1-2')
        self.assertEqual(actual['qt6-declarative'],'6.12.1-1')

if __name__=='__main__': unittest.main(verbosity=2)

