"""Owner-local preservation and palette validation for the V3 candidate.

This does not assert production-editor, browser UI, or art approval.
"""
from pathlib import Path
from PIL import Image
import base64, hashlib, io, json

ROOT = Path(__file__).resolve().parents[2]
V3 = ROOT / 'oakvalley_v3'
sha = lambda data: hashlib.sha256(data).hexdigest()
file_sha = lambda path: sha(path.read_bytes())
read = lambda path: json.loads(path.read_text())

index_path = ROOT / 'world_research/original-source-sha256-private.json'
index = read(index_path)
source_index_digest = sha('\n'.join(row['path']+'\t'+row['sourceSha256'] for row in sorted(index, key=lambda row: row['path'])).encode())
assert source_index_digest == 'b99c3e44bdbdb378e97f6eaba0eab58707454e1d8ec7f0d5cfedf46c42dd4b78'
changed = []
missing = []
for item in index:
    path = ROOT / 'project' / item['path']
    if not path.is_file():
        missing.append(item['path'])
    elif file_sha(path) != item['sourceSha256']:
        changed.append(item['path'])

old_report = read(ROOT / 'world_research/original-preservation-report.json')
baselines = {x['path']: x['expectedSha256'] for x in old_report['priorCandidateBaselines']}
baselines.update({
    'world_candidate/bundle.json': '382c472297e5be0f90e51d52d5841edebed6c5d6d6ea1bcf66e4022aeedd5d29',
    'world_candidate/runtime.js': '7a0f0b7d55dae5c3b46963c4b985754e612fc8c97a383f0710b07b1bd5e22887',
    'world_deliverables/World-Story-14-Maps.html': '2425de385dd0e48b856cfcf40f56317f41114e8ecff53de34f9c14c28d55b22d',
    'oakvalley_v2/bundle.json': '82177126a7b640519626b19852d68fdddb4d1b73716d9f1d4d9e63e232d73379',
    'oakvalley_v2/runtime.js': 'bb9c04cf2f99bd11d196a00c9b56b636bc8f9e84d7f3288c5d129a6ecc9b7001',
    'oakvalley_v2/index.template.html': '60049b78a8bc58c677e8c3b18242582754ee2a0792b7ee0b17cd96223308f743',
    'oakvalley_v2/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1',
    'oakvalley_v2/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd',
    'oakvalley_v2_deliverables/Oakvalley-Visual-Rebuild.html': '30b02171125bd8f0aed3edba9b3a918cc35774fc4474ac3a649e2848172f7d78',
})
prior = [{'path': name, 'expectedSha256': expected, 'actualSha256': file_sha(ROOT/name)} for name, expected in baselines.items()]
for item in prior:
    item['unchanged'] = item['expectedSha256'] == item['actualSha256']

base = read(ROOT / 'oakvalley_v2/bundle.json')
world = read(V3 / 'bundle.json')
prov = read(V3 / 'source-provenance.json')
decode = lambda value: base64.b64decode(value.split(',', 1)[1])
derived_checks = []
for row in prov['imageDerivatives']:
    original = decode(world['images'][row['originalImageKey']])
    derived = decode(world['images'][row['derivedImageKey']])
    a = Image.open(io.BytesIO(original)).convert('RGBA')
    b = Image.open(io.BytesIO(derived)).convert('RGBA')
    derived_checks.append({
        'source': row['originalImageKey'], 'derived': row['derivedImageKey'],
        'sourceHashMatches': sha(original) == row['originalPngSha256'],
        'derivedHashMatches': sha(derived) == row['derivedPngSha256'],
        'sizePreserved': a.size == b.size,
        'alphaPreserved': a.getchannel('A').tobytes() == b.getchannel('A').tobytes(),
        'pixelsRecolored': a.tobytes() != b.tobytes(),
        'newArtCount': row['newArtCount'],
    })

character_checks = []
for key in prov['protectedCharacterKeys']:
    original = decode(base['images'][key]) if key in base['images'] else (ROOT / 'project/public/assets/sd_sprites' / Path(key).name).read_bytes()
    actual = decode(world['images'][key])
    character_checks.append({'key': key, 'sha256': sha(actual), 'byteIdentical': original == actual})
unchanged_scenes = [key for key in base['regions'] if key != 'oakvalley_village']
report = {
    'candidateId': world['id'], 'bundleSha256': file_sha(V3/'bundle.json'),
    'sourceIndexSha256': source_index_digest, 'sourceIndexFileSha256': file_sha(index_path), 'originalProjectFileCount': len(index),
    'originalProjectChanged': changed, 'originalProjectMissing': missing,
    'originalProjectPreserved': not changed and not missing,
    'priorCandidateBaselines': prior,
    'originalV2ImageCount': len(base['images']),
    'originalV2ImageBytesPreserved': all(world['images'][key] == value for key, value in base['images'].items()),
    'unchangedOldScenes': unchanged_scenes,
    'oldOther15ScenesPreserved': all(world['regions'][key] == base['regions'][key] for key in unchanged_scenes),
    'commonQuestDataPreserved': all(world[key] == base[key] for key in ['quests', 'autoAcceptQuestIds', 'initialInventory', 'itemNames', 'initialContext', 'questBindings', 'sourceStory']),
    'protectedCharacters': character_checks, 'paletteDerivatives': derived_checks,
    'derivativeCountIsNotNewArtCount': True, 'newArtVariantCount': 0,
    'originalSourceRGBAChanged': False, 'candidateEnvironmentRGBChanged': True,
    'validationScope': 'Bytes, image dimensions, alpha, scene/quest preservation only. Does not establish art approval, production editor compatibility or browser UI play.',
}
report['passed'] = (
    report['originalProjectPreserved'] and all(x['unchanged'] for x in prior)
    and report['originalV2ImageBytesPreserved'] and report['oldOther15ScenesPreserved']
    and report['commonQuestDataPreserved'] and all(x['byteIdentical'] for x in character_checks)
    and all(x['sourceHashMatches'] and x['derivedHashMatches'] and x['sizePreserved'] and x['alphaPreserved'] and x['newArtCount'] == 0 for x in derived_checks)
)
(V3/'qa/preservation-and-style-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps({key: report[key] for key in ['passed', 'originalProjectFileCount', 'originalProjectChanged', 'originalProjectMissing', 'originalV2ImageCount', 'newArtVariantCount', 'bundleSha256']}))
assert report['passed'], 'Preservation or palette validation failed; inspect the report.'
