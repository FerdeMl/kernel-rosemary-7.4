"""Offline freeze and later explicit release admission. Missing required evidence = failure."""
from pathlib import Path as P
import hashlib,json,sys,re
root=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
def verify_manifest():
    rows={}
    for line in (root/'RECIPE-SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1);p=root/name
        if not re.fullmatch('[0-9a-f]{64}',digest) or not p.resolve().is_relative_to(root) or name in rows or p.is_symlink():raise ValueError('bad recipe manifest')
        if H(p.read_bytes())!=digest:raise ValueError('recipe bytes changed '+name)
        rows[name]=digest
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.name not in ('RECIPE-SHA256SUMS','current-buildonly-lock.json')}
    if actual!=set(rows):raise ValueError('recipe set differs')
    return H((root/'RECIPE-SHA256SUMS').read_bytes())
if __name__=='__main__':
    digest=verify_manifest()
    if len(sys.argv)==2 and sys.argv[1]=='static':
        print('REVIEW RECIPE FREEZE MATCH',digest);raise SystemExit(0)
    if len(sys.argv)!=2:raise ValueError('explicit admission path required')
    f=P(sys.argv[1]);a=json.loads(f.read_bytes())
    # Operator must verify these external approvals/receipts against authoritative source before creating this file.
    # File never grants itself release authorization; the caller/workflow input and platform still govern.
    expected=['user_compile_authorization','source_and_license_clearance','standalone_transformation_tool_publication_authority','workspace_configure_dependency_plan_frozen','full_back_candidate','firefox_source_recipe_and_touch_candidate','runtime_catalog_scope_and_integration','private_assets_and_store_route','print_runtime_local_policy','capacity_and_output_signer_plan']
    if set(a['gate_evidence_sha256'])!=set(expected) or not all(re.fullmatch('[a-f0-9]{64}',h) for h in a['gate_evidence_sha256'].values()) or a['recipe_manifest_sha256']!=digest or a['status']!='OPERATOR_VERIFIED_EXACT_CANDIDATE':raise ValueError('HOLD release admission')
    print('OPERATOR ADMISSION CONTRACT MATCHED; new signatures and runtime still checked independently')
