"""Reproduce the private V4 candidate from three hash-bound owner inputs.

No assets are downloaded. Existing output directories are refused. This file
does not publish generated images or confer gameplay, visual or user approval.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile

from PIL import Image

RECIPE = Path(__file__).resolve().parent


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def child(root, rel):
    path = PurePosixPath(rel)
    if path.is_absolute() or not path.parts or any(part in ('', '.', '..') for part in path.parts):
        raise ValueError('Unsafe recipe destination: ' + rel)
    target = root.joinpath(*path.parts)
    target.resolve().relative_to(root.resolve())
    return target


def require_hash(path, expected):
    if not path.is_file():
        raise FileNotFoundError('Required owner input or frozen code is missing: ' + str(path))
    actual = sha(path)
    if actual != expected:
        raise ValueError(f'SHA-256 mismatch for {path}: expected {expected}, found {actual}')


def image_bytes(bundle, key):
    encoded = bundle['images'][key]
    if not encoded.startswith('data:image/png;base64,'):
        raise ValueError('Expected embedded PNG at ' + key)
    return base64.b64decode(encoded.split(',', 1)[1], validate=True)


def archive_member(archive, row):
    info = archive.getinfo(row['member'])
    if info.file_size != row['bytes']:
        raise ValueError('Original ZIP member size mismatch: ' + row['member'])
    raw = archive.read(info)
    if hashlib.sha256(raw).hexdigest() != row['sha256']:
        raise ValueError('Original ZIP member hash mismatch: ' + row['member'])
    return raw


def write_new(root, rel, raw):
    target = child(root, rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError('Duplicate recipe destination: ' + rel)
    target.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-v2-bundle', required=True, type=Path)
    parser.add_argument('--base-v3-bundle', required=True, type=Path)
    parser.add_argument('--source-game-zip', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, help='A new private workspace; existing directories are refused.')
    args = parser.parse_args()
    contract = json.loads((RECIPE / 'recipe-inputs.json').read_text(encoding='utf-8'))
    if contract.get('status') != 'frozen':
        raise RuntimeError('Preparation recipe: the final source/data freeze has not been recorded.')
    if not contract.get('expectedOutputsSha256') or not contract.get('a04ExtractedMembers'):
        raise RuntimeError('Frozen output or exact original-member comparison set is absent.')
    base2, base3, game, out = (args.base_v2_bundle.resolve(), args.base_v3_bundle.resolve(),
                              args.source_game_zip.resolve(), args.output.resolve())
    inputs = [(base2, contract['baseV2Bundle']), (base3, contract['baseV3Bundle']), (game, contract['sourceGameZip'])]
    for path, entry in inputs:
        require_hash(path, entry['sha256'])
    if out.exists():
        raise FileExistsError('Output must be new; previous maps, sources and candidates are preserved.')
    for rel, expected in contract['codeSha256'].items():
        require_hash(child(RECIPE, rel), expected)
    if any(rel not in contract['codeSha256'] for rel in contract['workingCode']):
        raise AssertionError('Every copied code/input-contract file must have a frozen SHA.')

    members = []
    with zipfile.ZipFile(game) as archive:
        for row in contract['gameZipMembers']:
            members.append((row, archive_member(archive, row)))
    # Exact archived member names never become output paths. Both inputs and
    # independently whitelisted destinations must satisfy the frozen contract.
    out.mkdir(parents=True, exist_ok=False)
    for rel in contract['workingCode']:
        write_new(out, rel, child(RECIPE, rel).read_bytes())
    write_new(out, 'oakvalley_v2/bundle.json', base2.read_bytes())
    write_new(out, 'oakvalley_v3/bundle.json', base3.read_bytes())
    for row, raw in members:
        write_new(out, row['workspacePath'], raw)
    original2 = json.loads(base2.read_text(encoding='utf-8'))
    original3 = json.loads(base3.read_text(encoding='utf-8'))
    for row in contract['embeddedV2Inputs']:
        raw = image_bytes(original2, row['imageKey'])
        if hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise AssertionError('V2 embedded private input hash mismatch: ' + row['imageKey'])
        write_new(out, row['workspacePath'], raw)
    with zipfile.ZipFile(child(out, 'project/local-only/A04.zip')) as archive:
        for row in contract['a04ExtractedMembers']:
            write_new(out, row['workspacePath'], archive_member(archive, row))

    source = child(out, 'project/src/game/sdCharacters.ts').read_text(encoding='utf-8')
    village = child(out, 'project/src/game/exteriorWorldEngine.ts').read_text(encoding='utf-8')
    for npc, sheet in contract['existingNpcMappings'].items():
        if f"{npc}: '{sheet}'" not in source or f"id: '{npc}'" not in village:
            raise AssertionError('Original resident mapping not found: ' + npc)
    env = os.environ.copy()
    env['OAKVALLEY_V4_WORKSPACE'] = str(out)
    env['PYTHONHASHSEED'] = '0'
    logs = []
    scripts = ['oakvalley_v4_assets/build_coherent_buildings.py',
               'oakvalley_v4_assets/verify_source_pixels.py',
               'oakvalley_v4_assets/verify_alpha_and_doors.py',
               'oakvalley_v4_interiors/build_oakvalley_interiors_v4.py',
               'build_oakvalley_coherence_v4.py']
    for rel in scripts:
        run = subprocess.run([sys.executable, str(child(out, rel))], cwd=out, env=env,
                             check=True, capture_output=True, text=True)
        # Keep build receipts portable and do not disclose private input paths.
        logs.append({'script': rel, 'stdout': run.stdout.strip().replace(str(out), '<new-private-workspace>'),
                     'stderr': run.stderr.strip().replace(str(out), '<new-private-workspace>')})

    revised = json.loads(child(out, 'oakvalley_v4/bundle.json').read_text(encoding='utf-8'))
    expected_rooms = set(contract['newInteriorIds'])
    if set(revised['regions']) != set(original3['regions']) or not expected_rooms.issubset(revised['regions']):
        raise AssertionError('The V4 scene set differs from the existing five-interior scene contract.')
    allowed_changes = {'oakvalley_village'} | expected_rooms
    changed = [rid for rid in original3['regions'] if revised['regions'][rid] != original3['regions'][rid]]
    if set(changed) - allowed_changes:
        raise AssertionError('An unrelated scene changed: ' + ', '.join(set(changed) - allowed_changes))
    unchanged_old = [rid for rid in original2['regions'] if rid != 'oakvalley_village']
    if any(revised['regions'][rid] != original2['regions'][rid] for rid in unchanged_old):
        raise AssertionError('An unrelated original V2 scene changed.')
    for key, value in original3.items():
        if key not in ('regions', 'images', 'id', 'revision', 'startRegion') and revised.get(key) != value:
            raise AssertionError('Unrelated world data changed: ' + key)
    for key, value in original3['images'].items():
        if revised['images'].get(key) != value:
            raise AssertionError('An existing V3 image changed: ' + key)

    for rel in ['oakvalley_v4_assets/source-pixel-validation.json',
                'oakvalley_v4_assets/building-alpha-and-door-check.json',
                'oakvalley_v4_interiors/source-pixel-validation.json']:
        report = json.loads(child(out, rel).read_text(encoding='utf-8'))
        if not report.get('passed'):
            raise AssertionError('Source or declared-geometry validation failed: ' + rel)
        if rel.startswith('oakvalley_v4_interiors/') and not report.get('existingCharactersByteIdentical'):
            raise AssertionError('Original interior character copy changed.')
    for row in contract['protectedGameImages']:
        if hashlib.sha256(image_bytes(revised, row['bundleImageKey'])).hexdigest() != row['sha256']:
            raise AssertionError('Protected character changed: ' + row['bundleImageKey'])

    selected_checks = []
    selected = json.loads(child(out, 'oakvalley_v4/selected-asset-registry.json').read_text(encoding='utf-8'))
    with zipfile.ZipFile(child(out, 'project/local-only/A04.zip')) as archive:
        for asset in selected:
            part = asset['sourceParts'][0]
            member = 'Pixel Crawler - Free Pack/' + part['file']
            raw = archive.read(member)
            if hashlib.sha256(raw).hexdigest() != part['fileSha256']:
                raise AssertionError('Selected A04 source hash mismatch: ' + asset['id'])
            source_image = Image.open(io.BytesIO(raw)).convert('RGBA')
            r = part['rect']
            crop = source_image.crop((r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h']))
            if hashlib.sha256(crop.tobytes()).hexdigest() != part['cropRgbaSha256']:
                raise AssertionError('Selected A04 crop hash mismatch: ' + asset['id'])
            expected = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.NEAREST)
            actual = Image.open(io.BytesIO(image_bytes(revised, asset['source']['url']))).convert('RGBA')
            if actual.size != expected.size or actual.tobytes() != expected.tobytes():
                raise AssertionError('Selected source RGB/alpha/export differs: ' + asset['id'])
            selected_checks.append(asset['id'])

    runtime = out / 'oakvalley_v4'
    template = (runtime / 'index.template.html').read_text(encoding='utf-8')
    replacements = {
        '/*__WORLD_BUNDLE__*/': 'window.WORLD_BUNDLE=' + json.dumps(revised, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';',
        '/*__SOURCE_QUEST_ENGINE__*/': (runtime / 'source-quest-engine.js').read_text(encoding='utf-8'),
        '/*__QUEST_BRIDGE__*/': (runtime / 'quest-bridge.js').read_text(encoding='utf-8'),
        '/*__WORLD_RUNTIME__*/': (runtime / 'runtime.js').read_text(encoding='utf-8'),
    }
    for marker, value in replacements.items():
        if template.count(marker) != 1:
            raise AssertionError('Expected exactly one empty template marker: ' + marker)
        template = template.replace(marker, value)
    html_rel = contract.get('privateHtmlPath', 'oakvalley_v4/Oakvalley-Coherence-04.html')
    child(out, html_rel).write_text(template, encoding='utf-8')

    comparisons = []
    for rel, expected in contract['expectedOutputsSha256'].items():
        actual = sha(child(out, rel))
        comparisons.append({'path': rel, 'expectedSha256': expected, 'actualSha256': actual, 'identical': actual == expected})
    if not all(row['identical'] for row in comparisons):
        raise AssertionError('A frozen output differs; inspect the new private workspace.')
    for path, entry in inputs:
        require_hash(path, entry['sha256'])
    import PIL
    report = {
        'candidateId': 'WORLD-OAKVALLEY-COHERENCE-04', 'freshWorkspace': True,
        'privateInputFiles': 3, 'originalInputsUnchanged': True,
        'baseV2BundleSha256': contract['baseV2Bundle']['sha256'],
        'baseV3BundleSha256': contract['baseV3Bundle']['sha256'],
        'sourceGameZipSha256': contract['sourceGameZip']['sha256'],
        'changedExistingScenes': changed, 'unchangedOriginalScenes': len(unchanged_old),
        'existingRoomCount': len(expected_rooms), 'sourcePixelChecksPassed': True,
        'originalV3ImageBytesPreserved': len(original3['images']),
        'protectedGameImagesUnchanged': len(contract['protectedGameImages']),
        'exactSourceSelectedAssets': selected_checks, 'newOriginalArtCount': 0,
        'matchedOutputCount': len(comparisons), 'outputs': comparisons,
        'python': sys.version.split()[0], 'Pillow': PIL.__version__, 'buildLog': logs,
        'actualBrowserVerified': False, 'productionIntegration': False, 'userApproval': False,
        'scope': 'Byte reproduction, exact source crop/export, and old scene/image/quest preservation; not visual or gameplay approval.',
    }
    (out / 'reproduction-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'reproduced', 'outputs': len(comparisons), 'unchangedOriginalScenes': len(unchanged_old),
                      'report': str(out / 'reproduction-report.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
