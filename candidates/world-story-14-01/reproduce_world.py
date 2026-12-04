"""Rebuild WORLD-STORY-14-01 from the owner's ORIGINAL local game project.

The input project is read only. A01-A04 are located by archive SHA-256, and only
allowlisted source files/members are staged. Earlier guild/meadow candidates are
rebuilt from their text recipes; no embedded-image bundle is a required input.
All generated PNGs, image bundles and HTML remain private owner-local outputs.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, shutil, subprocess, sys, zipfile

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write_json(p, value):
    Path(p).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def safe_relative(value):
    p=PurePosixPath(value)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('Unsafe source member/path: '+value)
    return Path(*p.parts)

parser=argparse.ArgumentParser()
parser.add_argument('--project', type=Path, required=True, help='Original unpacked PRIVATE game project containing local-only/*.zip')
parser.add_argument('--output', type=Path, required=True, help='NEW owner-local workspace; must not already exist')
parser.add_argument('--node', default=os.environ.get('CODEX_PRIMARY_RUNTIME_NODE','node'))
parser.add_argument('--reference-workspace', type=Path, help='Optional existing private world workspace for byte comparison; never modified')
args=parser.parse_args()
repo=Path(__file__).resolve().parent
source=args.project.resolve(); out=args.output.resolve()
if out.exists():
    raise SystemExit('Output must be a new folder; existing files are never overwritten.')
if source==out or source in out.parents or out in source.parents:
    raise SystemExit('Output must be separate from the original game project.')
inputs=json.loads((repo/'INPUTS.json').read_text(encoding='utf-8'))
runtime_files=['runtime.js','quest-bridge.js','index.template.html','build_quest_engine.cjs','test_runtime_node.cjs']
missing=[str(repo/'world_candidate'/f) for f in runtime_files if not (repo/'world_candidate'/f).is_file()]
if missing:
    raise SystemExit('This publication snapshot is not frozen yet; runtime source files are missing: '+','.join(missing))
game_checks=[]
for f in inputs['sourceGameFiles']:
    p=source/safe_relative(f['file'])
    if not p.is_file() or sha(p)!=f['sha256']:
        raise SystemExit('Missing/changed original project source: '+f['file'])
    game_checks.append((p,f['sha256']))
archive_by_hash={}
for p in sorted((source/'local-only').glob('*.zip')):
    archive_by_hash[sha(p)]=p
archives={}
for pack, spec in inputs['sourcePacks'].items():
    p=archive_by_hash.get(spec['sha256'])
    if p is None:
        raise SystemExit('Missing verified original archive '+pack+' / '+spec['sha256'])
    archives[pack]=p

out.mkdir(parents=True)
(out/'project/local-only').mkdir(parents=True)
for f in inputs['sourceGameFiles']:
    rel=safe_relative(f['file']); dst=out/'project'/rel
    dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(source/rel,dst)
for pack,p in archives.items():
    shutil.copy2(p,out/'project/local-only'/f'{pack}.zip')
    base=out/('sources' if pack in ['A01','A03'] else 'building_work')/pack
    with zipfile.ZipFile(p) as z:
        for member in inputs['sourcePacks'][pack]['members']:
            rel=safe_relative(member['file']); data=z.read(rel.as_posix())
            if hashlib.sha256(data).hexdigest()!=member['sha256']:
                raise ValueError('Original ZIP member mismatch: '+pack+'/'+rel.as_posix())
            dst=base/rel; dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(data)

# The previous public text recipes are pinned to their completed candidate
# versions. Only the guild's originally wall-clock timestamp is normalized to
# its recorded original value before exact baseline comparison.
base_root=out/'base_rebuild'; base_root.mkdir()
base_receipts={}
for key,folder in [('guild','candidate'),('meadow','meadow_candidate')]:
    code=repo/'base_recipes'/key; work=base_root/key
    subprocess.run([sys.executable,str(code/'reproduce.py'),'--project',str(source),'--output',str(work)],check=True)
    built=work/folder/'bundle.json'; baseline=inputs['previousCandidates'][key]
    normalized=False
    if key=='guild':
        b=json.loads(built.read_text(encoding='utf-8'))
        b['document']['updatedAt']=baseline['originalUpdatedAt']
        write_json(built,b); normalized=True
    actual=sha(built)
    if actual!=baseline['bundleSha256']:
        raise ValueError(f'{key} rebuilt baseline differs: expected {baseline["bundleSha256"]}, actual {actual}')
    dst=out/folder/'bundle.json'; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(built,dst)
    base_receipts[key]={'byteIdenticalToPinnedBundle':True,'bundleSha256':actual,'timestampNormalizedToOriginalRecordedValue':normalized,'sourceCommit':baseline['sourceCommit']}

(out/'world_research').mkdir()
shutil.copy2(repo/'world_research/quest-region-audit.json',out/'world_research/quest-region-audit.json')
(out/'world_interiors').mkdir()
shutil.copy2(repo/'world_interiors/portal-targets.json',out/'world_interiors/portal-targets.json')
env=dict(os.environ,WORLD_STORY_WORKSPACE=str(out),GUILD_WORLD_WORKSPACE=str(out))
for script in ['world_assets/build_structures.py','world_interiors/build_interiors.py','build_world.py']:
    subprocess.run([sys.executable,str(repo/script)],env=env,check=True)
for f in runtime_files:
    shutil.copy2(repo/'world_candidate'/f,out/'world_candidate'/f)
subprocess.run([args.node,str(out/'world_candidate/build_quest_engine.cjs'),str(out/'project/src/game/questEventEngine.ts')],check=True)

world=out/'world_candidate'
bundle=json.loads((world/'bundle.json').read_text(encoding='utf-8'))
data=json.dumps(bundle,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
html=(world/'index.template.html').read_text(encoding='utf-8')
replacements={
    '/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+data+';',
    '/*__SOURCE_QUEST_ENGINE__*/':(world/'source-quest-engine.js').read_text(encoding='utf-8'),
    '/*__QUEST_BRIDGE__*/':(world/'quest-bridge.js').read_text(encoding='utf-8'),
    '/*__WORLD_RUNTIME__*/':(world/'runtime.js').read_text(encoding='utf-8'),
}
for marker,replacement in replacements.items():
    if html.count(marker)!=1:
        raise ValueError('Expected exactly one HTML template marker: '+marker)
    html=html.replace(marker,replacement)
(world/'World-Story-14-Regions.html').write_text(html,encoding='utf-8')

for p,expected in game_checks:
    if sha(p)!=expected:
        raise ValueError('Original project source changed during reproduction: '+str(p))
for pack,p in archives.items():
    if sha(p)!=inputs['sourcePacks'][pack]['sha256']:
        raise ValueError('Original archive changed during reproduction: '+pack)

relative_outputs=['bundle.json','world-map-index.json','source-provenance.json','source-quest-engine.js','World-Story-14-Regions.html']
relative_outputs += [str(p.relative_to(world)) for p in sorted((world/'maps').rglob('*.json'))]
relative_outputs += [str(p.relative_to(world)) for p in sorted((world/'views').glob('*.png'))]
output_hashes=[{'file':'world_candidate/'+rel,'sha256':sha(world/rel),'bytes':(world/rel).stat().st_size} for rel in relative_outputs]
comparisons=[]
if args.reference_workspace:
    ref=args.reference_workspace.resolve()
    for record in output_hashes:
        original=ref/record['file']
        if original.is_file():
            actual=sha(original); comparisons.append({'file':record['file'],'identical':actual==record['sha256'],'referenceSha256':actual,'reproducedSha256':record['sha256']})
report={'task':'WORLD-STORY-14-01','method':'Owner-local clean workspace; exact original source SHA verification; both previous candidates rebuilt from pinned text recipes; same source pixels; no network or original changes.',
        'inputManifestSha256':sha(repo/'INPUTS.json'),'originalSourceFileCount':len(game_checks),'verifiedOriginalArchives':sorted(archives),
        'previousCandidates':base_receipts,'worldScenes':len(bundle['regions']),'outputs':output_hashes,'referenceComparisons':comparisons,
        'allComparedOutputsByteIdentical':all(c['identical'] for c in comparisons) if comparisons else None,
        'originalInputsPreserved':True,'browserPlayTested':False,'originalGameIntegrationVerified':False,'userApproved':False,
        'privateOutputsOnly':True,'entryFile':'world_candidate/World-Story-14-Regions.html'}
write_json(out/'reproduction-report.json',report)
print(json.dumps({'worldScenes':len(bundle['regions']),'output':str(world),'entry':str(world/'World-Story-14-Regions.html'),'baselineBundlesReproduced':True,'comparedOutputs':len(comparisons),'allComparedOutputsByteIdentical':report['allComparedOutputsByteIdentical'],'report':str(out/'reproduction-report.json')},ensure_ascii=False))
if comparisons and not report['allComparedOutputsByteIdentical']:
    raise SystemExit('Some reference outputs differ. Inspect reproduction-report.json; no equivalence claim is made.')
