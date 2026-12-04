"""Rebuild the private V5 candidate from two owner-supplied inputs.

The public recipe contains no image payload. Supply the frozen V4 bundle (or
the owner's V4 private delivery ZIP) and the unchanged A04 original archive.
Only four explicitly named A04 files are extracted into a new work directory.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import zipfile

SOURCE = Path(__file__).resolve().parent
BASE_BUNDLE_SHA256 = '58f63c8e769a2b91f362427946f5951bdf7d99ecf330d35fc8480f2bcc91a173'
A04_ARCHIVE_SHA256 = 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'
V4_CODE_SHA256 = {
    'runtime.js': '80fb5b8476ab5edab76fba621145901e7c2a8dbccb3d5c22d6503723fb2bc2a7',
    'index.template.html': '0a930290cdad6479074957d41654ab8025f85a75061910f793a937a15ec6373a',
    'quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1',
    'source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd',
    'door-contract.json': 'e0b8fadc143c39d269212c8ac3d96b851636c583cbdf0ed8c6bd797cdc6eb6a9',
}
A04_MEMBERS_SHA256 = {
    'Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png': '9c30bb02ff1f776ed6a036270af63d9ad2e369c37c68440f28b1a87ad0d44891',
    'Pixel Crawler - Free Pack/Environment/Props/Static/Rocks.png': '37b0e1bd023f945099f30cf79d37a8098a5acbb5c616a4c2482bc0cb3c923464',
    'Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png': '44259a988c5f5b83ca0f15fb980a30d2f44e50e86f486df0b8ae6e68ed8bb65b',
    'Pixel Crawler - Free Pack/Terms.txt': '1d3e08e2ded4b14b716d8fdd60270ce653deac35e8e3231c7b15d46d4a1822b0',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def safe_relative(name):
    rel = PurePosixPath(name)
    if '\\' in name or rel.is_absolute() or not rel.parts or any(p in ('', '.', '..') for p in name.split('/')):
        raise ValueError('Unsafe relative member or output path: ' + name)
    if ':' in rel.parts[0]:
        raise ValueError('Drive-qualified archive path is not allowed.')
    return rel


def checked_member(archive, member, expected, maximum_bytes):
    matches = [item for item in archive.infolist() if item.filename == member]
    if len(matches) != 1:
        raise ValueError('Expected exactly one archive member: ' + member)
    info = matches[0]
    safe_relative(info.filename)
    if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16) or info.file_size > maximum_bytes:
        raise ValueError('Unsafe member type or size: ' + member)
    raw = archive.read(info)  # zipfile verifies the member CRC before returning.
    if digest(raw) != expected:
        raise AssertionError('Source hash mismatch: ' + member)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = parser.add_mutually_exclusive_group(required=True)
    base.add_argument('--base-v4-bundle', type=Path)
    base.add_argument('--base-v4-private-zip', type=Path)
    parser.add_argument('--a04-archive', type=Path, required=True)
    parser.add_argument('--work-root', type=Path, required=True,
                        help='A path that does not exist yet, outside this public source directory.')
    parser.add_argument('--run-focused-qa', action='store_true',
                        help='Run actual candidate JavaScript with the shipped Node Canvas host; not a browser.')
    parser.add_argument('--node', default='node')
    parser.add_argument('--expected-output-manifest', type=Path,
                        help='Optional explicit {files:[{path,sha256}]} list relative to work-root.')
    args = parser.parse_args()
    work = args.work_root.resolve()
    if work.exists():
        raise FileExistsError('Use a new work-root; existing sources and candidates will not be overwritten.')
    if work == SOURCE or SOURCE in work.parents:
        raise ValueError('Keep private reproduced files outside the public recipe directory.')
    base_input = (args.base_v4_bundle or args.base_v4_private_zip).resolve(strict=True)
    archive_input = args.a04_archive.resolve(strict=True)
    inputs = {str(path): file_digest(path) for path in (base_input, archive_input)}
    if inputs[str(archive_input)] != A04_ARCHIVE_SHA256:
        raise AssertionError('A04 original ZIP differs from the approved owner-provided archive.')
    if args.base_v4_bundle:
        bundle = base_input.read_bytes()
        if digest(bundle) != BASE_BUNDLE_SHA256:
            raise AssertionError('The supplied V4 bundle is not the frozen candidate input.')
    else:
        with zipfile.ZipFile(base_input) as archive:
            bundle = checked_member(archive, 'candidate/bundle.json', BASE_BUNDLE_SHA256, 64 * 1024 * 1024)
    original_files = {}
    with zipfile.ZipFile(archive_input) as archive:
        for name, expected in A04_MEMBERS_SHA256.items():
            original_files[name] = checked_member(archive, name, expected, 4 * 1024 * 1024)
    code = {}
    for name, expected in V4_CODE_SHA256.items():
        raw = (SOURCE / 'inputs/v4-code' / name).read_bytes()
        if digest(raw) != expected:
            raise AssertionError('Public V4 baseline text differs: ' + name)
        code[name] = raw
    builder = SOURCE / 'build_oakvalley_gravel_v5.py'
    if not builder.is_file():
        raise FileNotFoundError('The final V5 builder has not been staged.')
    if args.run_focused_qa:
        for required in ('world_candidate/test_runtime_node.cjs', 'qa/verify_gravel.cjs'):
            if not (SOURCE / required).is_file():
                raise FileNotFoundError('Missing frozen runtime check: ' + required)
    expected_rows = None
    if args.expected_output_manifest:
        manifest = json.loads(args.expected_output_manifest.read_text(encoding='utf-8'))
        expected_rows = manifest['files'] if isinstance(manifest, dict) else manifest
        names = [row.get('path', row.get('relativePath')) for row in expected_rows]
        if len(names) != len(set(names)):
            raise AssertionError('Duplicate expected output paths.')
        for name in names:
            safe_relative(name)

    work.mkdir(parents=True, exist_ok=False)
    baseline = work / 'oakvalley_v4'
    baseline.mkdir()
    (baseline / 'bundle.json').write_bytes(bundle)
    for name, raw in code.items():
        (baseline / name).write_bytes(raw)
    for name, raw in original_files.items():
        target = work / 'building_work/A04' / safe_relative(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    subprocess.run([sys.executable, str(builder), '--root', str(work)], cwd=work, check=True)
    qa = work / 'oakvalley_v5/qa'
    qa.mkdir(parents=True, exist_ok=True)
    if args.run_focused_qa:
        host_target = work / 'world_candidate/test_runtime_node.cjs'
        host_target.parent.mkdir(parents=True)
        shutil.copy2(SOURCE / 'world_candidate/test_runtime_node.cjs', host_target)
        test_target = qa / 'verify_gravel.cjs'
        shutil.copy2(SOURCE / 'qa/verify_gravel.cjs', test_target)
        subprocess.run([args.node, str(test_target), str(work)], cwd=work, check=True)
    matches = []
    for row in expected_rows or []:
        name = row.get('path', row.get('relativePath'))
        target = work / safe_relative(name)
        actual = file_digest(target) if target.is_file() else None
        matches.append({'path': name, 'expectedSha256': row['sha256'], 'actualSha256': actual,
                        'matched': actual == row['sha256']})
    preserved_inputs = all(file_digest(Path(name)) == expected for name, expected in inputs.items())
    preserved_copies = file_digest(baseline / 'bundle.json') == BASE_BUNDLE_SHA256
    preserved_copies &= all(file_digest(baseline / name) == expected for name, expected in V4_CODE_SHA256.items())
    preserved_copies &= all(file_digest(work / 'building_work/A04' / name) == expected for name, expected in A04_MEMBERS_SHA256.items())
    report = {
        'candidateId': 'WORLD-OAKVALLEY-GRAVEL-05',
        'passed': preserved_inputs and preserved_copies and all(row['matched'] for row in matches),
        'scope': 'Private-input reconstruction; optional actual Node Canvas checks are not browser or official-game verification.',
        'baseV4BundleSha256': BASE_BUNDLE_SHA256, 'a04OriginalArchiveSha256': A04_ARCHIVE_SHA256,
        'privateInputKind': 'v4_bundle' if args.base_v4_bundle else 'v4_private_zip_member',
        'privateInputsUnchanged': preserved_inputs, 'copiedInputsUnchanged': bool(preserved_copies),
        'originalArchiveMembersExtracted': list(A04_MEMBERS_SHA256),
        'builderSha256': file_digest(builder), 'focusedNodeCanvasQaExecuted': args.run_focused_qa,
        'expectedOutputComparisonRequested': expected_rows is not None,
        'expectedOutputCount': len(matches), 'matchedOutputs': sum(row['matched'] for row in matches),
        'files': matches, 'browserVerified': False, 'productionIntegration': False, 'userApproval': 'pending',
    }
    (qa / 'reproduction-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('passed', 'privateInputKind', 'privateInputsUnchanged', 'copiedInputsUnchanged', 'expectedOutputCount', 'matchedOutputs', 'focusedNodeCanvasQaExecuted')}))
    if not report['passed']:
        raise AssertionError('Reproduction or input preservation failed; see the local report.')


if __name__ == '__main__':
    main()
