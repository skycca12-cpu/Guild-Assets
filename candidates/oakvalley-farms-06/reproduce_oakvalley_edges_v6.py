"""Rebuild the private V6 candidate from licensed, owner-supplied inputs.

This public recipe contains text only. Provide the frozen V5 bundle (or the
owner's V5 private ZIP), original A04 ZIP and original A02 ZIP. Selected files
are extracted into a new private work directory; source inputs stay unchanged.
The timber-only two-prop adaptation is selected. No stone recolor variant.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import zipfile

SOURCE=Path(__file__).resolve().parent

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def file_digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def relative(name):
    p=PurePosixPath(name)
    if '\\' in name or p.is_absolute() or not p.parts or any(x in ('','.','..') for x in name.split('/')):
        raise ValueError('Unsafe relative path: '+name)
    if ':' in p.parts[0]:
        raise ValueError('Drive-qualified paths are not allowed.')
    return p

def member(archive,name,expected,limit):
    matches=[x for x in archive.infolist() if x.filename==name]
    if len(matches)!=1:
        raise ValueError('Expected exactly one original archive member: '+name)
    z=matches[0];relative(z.filename)
    if z.is_dir() or stat.S_ISLNK(z.external_attr>>16) or z.file_size>limit:
        raise ValueError('Unsafe archive member type or size: '+name)
    raw=archive.read(z)
    if digest(raw)!=expected:
        raise AssertionError('Original member SHA mismatch: '+name)
    return raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    base=p.add_mutually_exclusive_group(required=True)
    base.add_argument('--base-v5-bundle',type=Path)
    base.add_argument('--base-v5-private-zip',type=Path)
    p.add_argument('--a04-archive',type=Path,required=True)
    p.add_argument('--a02-archive',type=Path,required=True)
    p.add_argument('--work-root',type=Path,required=True,
                   help='New private directory outside this public source tree.')
    p.add_argument('--expected-output-manifest',type=Path,
                   help='Explicit output SHA list; defaults to the supplied expected-builder-outputs.json.')
    args=p.parse_args()
    work=args.work_root.resolve()
    if work.exists():
        raise FileExistsError('Use a new work-root. Existing projects/candidates will not be overwritten.')
    if work==SOURCE or SOURCE in work.parents:
        raise ValueError('Keep private generated files outside the public recipe tree.')
    contract=json.loads((SOURCE/'private-input-contract.json').read_text(encoding='utf8'))
    expected_path=args.expected_output_manifest or SOURCE/'expected-builder-outputs.json'
    expected=json.loads(expected_path.read_text(encoding='utf8'))['files']
    paths=[r['path'] for r in expected]
    if len(paths)!=len(set(paths)):
        raise AssertionError('Duplicate expected output paths.')
    for path in paths:relative(path)

    base_path=(args.base_v5_bundle or args.base_v5_private_zip).resolve(strict=True)
    archives={'A04':args.a04_archive.resolve(strict=True),'A02':args.a02_archive.resolve(strict=True)}
    inputs={str(q):file_digest(q) for q in [base_path,*archives.values()]}
    if args.base_v5_bundle:
        bundle=base_path.read_bytes()
        if digest(bundle)!=contract['baseV5BundleSha256']:
            raise AssertionError('V5 bundle differs from the frozen input.')
    else:
        with zipfile.ZipFile(base_path) as z:
            bundle=member(z,contract['baseV5PrivateZipMember'],contract['baseV5BundleSha256'],96*1024*1024)
    extracted={}
    for pack,path in archives.items():
        spec=contract['archives'][pack]
        if inputs[str(path)]!=spec['sha256']:
            raise AssertionError(pack+' is not the unchanged supplied source archive.')
        with zipfile.ZipFile(path) as z:
            for row in spec['files']:
                dest=relative(row['destination'])
                extracted[dest]=member(z,row['member'],row['sha256'],4*1024*1024)
    code={}
    for name,expected_hash in contract['baselineCode'].items():
        raw=(SOURCE/'inputs/v5-code'/relative(name)).read_bytes()
        if digest(raw)!=expected_hash:
            raise AssertionError('Frozen V5 text source differs: '+name)
        code[name]=raw
    for name in ('build_v6_props_palette.py','build_oakvalley_edges_v6.py','build_v6_terrain_edges.py'):
        if not(SOURCE/name).is_file():
            raise FileNotFoundError('Missing public builder: '+name)

    work.mkdir(parents=True,exist_ok=False)
    baseline=work/'oakvalley_v5';baseline.mkdir()
    (baseline/'bundle.json').write_bytes(bundle)
    for name,raw in code.items():(baseline/name).write_bytes(raw)
    for name,raw in extracted.items():
        dest=work/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    # -B keeps imported helper bytecode out of this public text staging tree.
    subprocess.run([sys.executable,'-B',str(SOURCE/'build_v6_props_palette.py'),
        '--root',str(work),'--output','selected-props'],cwd=work,check=True)
    subprocess.run([sys.executable,'-B',str(SOURCE/'build_oakvalley_edges_v6.py'),
        '--root',str(work),'--props-registry',str(work/'selected-props/selected-props-registry.json')],
        cwd=work,check=True)
    comparisons=[]
    for row in expected:
        dest=work/relative(row['path'])
        actual=file_digest(dest) if dest.is_file() else None
        comparisons.append({'path':row['path'],'expectedSha256':row['sha256'],
                            'actualSha256':actual,'matched':actual==row['sha256']})
    inputs_preserved=all(file_digest(Path(name))==h for name,h in inputs.items())
    copies_preserved=file_digest(baseline/'bundle.json')==contract['baseV5BundleSha256']
    copies_preserved &= all(file_digest(baseline/name)==h for name,h in contract['baselineCode'].items())
    copies_preserved &= all(file_digest(work/name)==digest(raw) for name,raw in extracted.items())
    report={'candidateId':'WORLD-OAKVALLEY-FARMS-06',
        'passed':inputs_preserved and copies_preserved and all(r['matched'] for r in comparisons),
        'scope':'Private-input deterministic build reproduction. Does not execute browser or official-editor play tests.',
        'baseV5BundleSha256':contract['baseV5BundleSha256'],
        'privateInputKind':'v5_bundle' if args.base_v5_bundle else 'v5_private_zip_member',
        'sourceArchiveHashes':{k:v['sha256'] for k,v in contract['archives'].items()},
        'privateInputsUnchanged':inputs_preserved,'copiedInputsUnchanged':bool(copies_preserved),
        'selectedOriginalFilesExtracted':[str(n) for n in extracted],
        'builderHashes':{n:file_digest(SOURCE/n) for n in ['build_oakvalley_edges_v6.py','build_v6_terrain_edges.py','build_v6_props_palette.py']},
        'expectedOutputCount':len(comparisons),'matchedOutputs':sum(r['matched'] for r in comparisons),
        'comparedPngCount':sum(r['path'].endswith('.png') for r in comparisons),
        'files':comparisons,'browserVerified':False,'officialEditorVerified':False,
        'productionIntegration':False,'userApproval':'pending','newOriginalArtCount':0,'adaptedExistingPropCount':2}
    qa=work/'oakvalley_v6/qa';qa.mkdir(exist_ok=True)
    (qa/'reproduction-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ['passed','privateInputKind','privateInputsUnchanged',
        'copiedInputsUnchanged','expectedOutputCount','matchedOutputs','comparedPngCount']},ensure_ascii=False))
    if not report['passed']:
        raise AssertionError('Reproduction failed; see the private local reproduction report.')

if __name__=='__main__':
    main()
