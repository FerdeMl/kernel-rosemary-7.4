import json,sys
from pathlib import Path as P
names=set(json.loads(P(sys.argv[1]).read_bytes()).values())
d=P(sys.argv[2]); extras={'BOOTSTRAP-PACKAGES.names','REMOVED-BOOTSTRAP-EXTRAS.names','installed-build-root.tsv','ALPM-RECEIPT.json','FINAL-SHA256SUMS'}; expected=names|extras
actual={p.name for p in d.iterdir()}
if actual!=expected or any(not p.is_file() or p.is_symlink() for p in d.iterdir()):raise ValueError('artifact inventory mismatch')
print('exact unsigned output inventory')
