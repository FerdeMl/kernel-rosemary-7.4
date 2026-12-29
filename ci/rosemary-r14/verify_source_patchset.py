"""Verify exact signed-source patch preimages/postimages in a local disposable builder."""
import hashlib,json,pathlib,sys

def verify(root,manifest,phase):
    if phase not in ("before","after") or not root.is_dir() or root.is_symlink():
        raise ValueError("source patchset phase/root")
    root=root.resolve()
    records=json.loads(manifest.read_text("utf8"))["changed"]
    if not records:
        raise ValueError("empty source patchset")
    key="preimage" if phase=="before" else "patchedSourceSha256"
    for name,record in sorted(records.items()):
        rel=pathlib.PurePosixPath(name)
        if rel.is_absolute() or not rel.parts or ".." in rel.parts or "\\" in name or ":" in name:
            raise ValueError("nonrelative source path")
        f=root.joinpath(*rel.parts)
        for p in [f,*f.parents]:
            if p==root: break
            if p.is_symlink(): raise ValueError("symlink source path: "+name)
        if not f.resolve().is_relative_to(root):
            raise ValueError("source path outside workspace")
        expected=record[key]
        if expected is None:
            if f.exists() or f.is_symlink(): raise ValueError("unexpected source file: "+name)
        else:
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=expected:
                raise ValueError("source SHA mismatch: "+name)
    print("PATCHSET_"+phase.upper()+"_PASS",len(records))
if __name__=="__main__":
    verify(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),sys.argv[3])
