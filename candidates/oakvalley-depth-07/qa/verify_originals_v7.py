"""Read-only preservation check for the owner's sources and earlier candidates.

The private source index is deliberately not distributed with this verifier.
This checks historical file bytes, including the frozen V4 candidate and delivery.
It writes only a V7 QA report and never writes to an earlier candidate.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, required=True, help='Existing private working tree containing the original preservation index.')
args = parser.parse_args()
ROOT = args.root.resolve()
OUT = ROOT / 'oakvalley_v7/qa/original-preservation-report.json'
SOURCE_INDEX_DIGEST = 'b99c3e44bdbdb378e97f6eaba0eab58707454e1d8ec7f0d5cfedf46c42dd4b78'
BASELINES = {
    'candidate/runtime.js': '9c77b693df4baf5aeb56427e879358ea204583e2df0f0e0fa75ce3b2ab256853',
    'candidate/bundle.json': 'd38f455e4071e4e7d994daa53cfe96d5d24112f6e77d2ffbdc56cafc5931892b',
    'meadow_candidate/runtime.js': 'add6d51539de8404b0e7dfad38fe6ceaf103ce7a7ec039b008bdd1f74942ff97',
    'meadow_candidate/bundle.json': '38b0413657f0f0e6769208f85c1617e92479cf299ccebf8fa85832d55f03c765',
    'world_candidate/bundle.json': '382c472297e5be0f90e51d52d5841edebed6c5d6d6ea1bcf66e4022aeedd5d29',
    'world_candidate/runtime.js': '7a0f0b7d55dae5c3b46963c4b985754e612fc8c97a383f0710b07b1bd5e22887',
    'world_deliverables/World-Story-14-Maps.html': '2425de385dd0e48b856cfcf40f56317f41114e8ecff53de34f9c14c28d55b22d',
    'oakvalley_v2/bundle.json': '82177126a7b640519626b19852d68fdddb4d1b73716d9f1d4d9e63e232d73379',
    'oakvalley_v2/runtime.js': 'bb9c04cf2f99bd11d196a00c9b56b636bc8f9e84d7f3288c5d129a6ecc9b7001',
    'oakvalley_v2/index.template.html': '60049b78a8bc58c677e8c3b18242582754ee2a0792b7ee0b17cd96223308f743',
    'oakvalley_v2/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1',
    'oakvalley_v2/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd',
    'oakvalley_v2_deliverables/Oakvalley-Visual-Rebuild.html': '30b02171125bd8f0aed3edba9b3a918cc35774fc4474ac3a649e2848172f7d78',
    'oakvalley_v3/bundle.json': 'cc09c262e6f025b6d0ad4153970d4510b983f530cf72d388f6867aa4d9b24aa1',
    'oakvalley_v3/runtime.js': '2c02d9eada16a896f741659d5e168c0364476aaf0fc94e6c6ced2eeedf8e168b',
    'oakvalley_v3/index.template.html': 'fcd9921f7e4d56ed908b52139067ffec6ce0396f68f869f4b2dc2bba7f9f524d',
    'oakvalley_v3/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1',
    'oakvalley_v3/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd',
    'oakvalley_v3/door-contract.json': '83731e12d9082ef0bfda0b47657ebdb532dd4a8d705038b7b2213d5d89128458',
    'oakvalley_v3/qa/verify_livedin.cjs': 'bca437be3d858c5e464c4b4b74e1ab9141b710238d0ed26467ca998abe6d0f33',
    'oakvalley_v3/qa/v3-focused-qa-report.json': '54378e80e8b8772e04ff43caad2c5991e2cee0770638058f36c63243a64b876c',
    'oakvalley_v3/runtime-extension-provenance.json': '673b4a67bac48431fc9ed2a09e994f830855d8cae5f5ca1079a28ecb02eb9160',
    'oakvalley_v3_deliverables/Oakvalley-Lived-In.html': 'cc20914f1bb6d408c006bf6ad1511f532d7f703f6caa7160620b9c407adda259',
}
V4_BASELINES = {'oakvalley_v4/bundle.json': '58f63c8e769a2b91f362427946f5951bdf7d99ecf330d35fc8480f2bcc91a173', 'oakvalley_v4/runtime.js': '80fb5b8476ab5edab76fba621145901e7c2a8dbccb3d5c22d6503723fb2bc2a7', 'oakvalley_v4/index.template.html': '0a930290cdad6479074957d41654ab8025f85a75061910f793a937a15ec6373a', 'oakvalley_v4/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1', 'oakvalley_v4/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd', 'oakvalley_v4/door-contract.json': 'e0b8fadc143c39d269212c8ac3d96b851636c583cbdf0ed8c6bd797cdc6eb6a9', 'oakvalley_v4_deliverables/Oakvalley-Medieval-Quarter-Rooms.html': 'ec439456d6327fb215ffdfad04cd7f71f605389a25f9b40985f67b17e8f1c2c6', 'oakvalley_v4_deliverables/Oakvalley-Medieval-Private.zip': '0c0a5173e1ff1cc569d4d0d05f32c8966d3866c33a9005cbafe89e57a6732e7e', 'oakvalley_v4_deliverables/Oakvalley-Medieval-Map.png': '8e4d01b9c6cc694ad225a70438283f83c4f6d230f2493e4a27b376fdeb76d54a'}
V5_BASELINES = {'oakvalley_v5/bundle.json': '0d9f60ec600ed036698962f9fe99c93333d9aeb441a763a1b8782f8bb14d6561', 'oakvalley_v5/runtime.js': '954ea8bf2f85a72bd35fd0316eb1d67a9c78d86340a23a5fd0963e865aab31c5', 'oakvalley_v5/index.template.html': 'fcb5a9b6b1bde0e7db3e6644a0b32225ca44a05d34e696cea890b7529cce648e', 'oakvalley_v5/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1', 'oakvalley_v5/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd', 'oakvalley_v5/door-contract.json': 'e0b8fadc143c39d269212c8ac3d96b851636c583cbdf0ed8c6bd797cdc6eb6a9', 'oakvalley_v5_deliverables/Oakvalley-Earth-and-Gravel.html': 'f25f0ad0a10ccba2331277eee9f468880d2dad0ffc0dccb84eedba327e872ee4', 'oakvalley_v5_deliverables/Oakvalley-Gravel-Map.png': '273a24be7083ad01a1bad70a0388cae9072e7cfa261e6f978dfbde194d0dec82', 'oakvalley_v5_deliverables/Oakvalley-Gravel-Private.zip': '6617ac5f3a7e46110ce5924971a38cf984fb299c5f967cd0e9468595b0c585e9'}
V6_BASELINES = {'oakvalley_v6/bundle.json': '0ca3228009b364f6691057cf0fbfb4d4037ba91af6e56f35009bc3e28f7decac', 'oakvalley_v6/runtime.js': 'a84a61a0806271ea790dce480834bac3804e52cc279529063a16f1761084c6db', 'oakvalley_v6/index.template.html': '234fc21502504b551db79336800e362726a6753cc0501506cae0a204a3f9ac14', 'oakvalley_v6/quest-bridge.js': 'cbd01c16b1481c54b7c6a833ac7ef084f560fffc890decefa9227929637c43e1', 'oakvalley_v6/source-quest-engine.js': 'c8f4830729e245ea15bd9fe3a2061e88c423690edbd9dca89dc7a02b622fddcd', 'oakvalley_v6/door-contract.json': 'e0b8fadc143c39d269212c8ac3d96b851636c583cbdf0ed8c6bd797cdc6eb6a9', 'oakvalley_v6_deliverables/Oakvalley-Natural-Edges.html': '4619ca0158d58580485293bdcbca5a9532478233b994bbed870791b08a2fe08a', 'oakvalley_v6_deliverables/Oakvalley-V6-Private.zip': '0e11b27fb1f1b29c7f71f48b73061500680e8600d8bc6f367df30eacfd86dbe5', 'oakvalley_v6_deliverables/Oakvalley-V6-Map.png': '9c00fae8555361c52a19db1fc215c4541dd2def8cd1f2336ee479a9a24100804'}
ZIP_SHA = '83ab90bbdd9ea901029f670d2ceaf4e2f6e98988eba96142edb54b0dd1ec8318'
ZIP_REL = 'library-read-agqmacze/던전은-오늘도-영업-중(20261204-081257).zip'


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def safe_child(root, rel):
    p = PurePosixPath(rel)
    if p.is_absolute() or not p.parts or any(part in ('.', '..', '') for part in p.parts):
        raise ValueError('Unsafe source-index path')
    child = root.joinpath(*p.parts)
    child.resolve().relative_to(root.resolve())
    return child


def main():
    index_path = ROOT / 'world_research/original-source-sha256-private.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    rows = sorted(index, key=lambda row: row['path'])
    canonical = '\n'.join(row['path'] + '\t' + row['sourceSha256'] for row in rows).encode()
    index_digest = hashlib.sha256(canonical).hexdigest()
    if index_digest != SOURCE_INDEX_DIGEST or len(rows) != 1804:
        raise AssertionError('Private preservation input differs from the recorded 1,804-file source index.')
    changed, missing = [], []
    for row in rows:
        path = safe_child(ROOT / 'project', row['path'])
        if not path.is_file():
            missing.append(row['path'])
        elif sha(path) != row['sourceSha256']:
            changed.append(row['path'])
    prior = []
    for rel, expected in (BASELINES | V4_BASELINES | V5_BASELINES | V6_BASELINES).items():
        path = safe_child(ROOT, rel)
        actual = sha(path) if path.is_file() else None
        prior.append({'path': rel, 'expectedSha256': expected, 'actualSha256': actual,
                      'unchanged': actual == expected})
    zip_path = ROOT / ZIP_REL
    actual_zip = sha(zip_path) if zip_path.is_file() else None
    report = {
        'candidateId': 'WORLD-OAKVALLEY-DEPTH-07',
        'candidateBundleSha256': sha(ROOT / 'oakvalley_v7/bundle.json'),
        'verificationScriptSha256': sha(Path(__file__).resolve()),
        'scope': 'Read-only original-project, prior 23 baselines and frozen V4/V5/V6 runtime and private delivery preservation; this is not V7 visual or browser approval.',
        'sourceIndexSha256': index_digest, 'sourceIndexFileSha256': sha(index_path),
        'originalProjectFileCount': len(rows), 'originalProjectChanged': changed,
        'originalProjectMissing': missing, 'originalProjectPreserved': not changed and not missing,
        'priorCandidateBaselineCount': len(BASELINES), 'frozenV4BaselineCount': len(V4_BASELINES), 'frozenV5BaselineCount': len(V5_BASELINES), 'frozenV6BaselineCount': len(V6_BASELINES), 'totalBaselineCount': len(prior), 'priorCandidateBaselines': prior,
        'v2BundleUnchanged': next(row['unchanged'] for row in prior if row['path'] == 'oakvalley_v2/bundle.json'),
        'v3BundleUnchanged': next(row['unchanged'] for row in prior if row['path'] == 'oakvalley_v3/bundle.json'),
        'originalGameArchive': {'expectedSha256': ZIP_SHA, 'actualSha256': actual_zip,
                                'unchanged': actual_zip == ZIP_SHA},
        'v3VisualStatus': 'user_rejected',
        'v3UserDeliveryStatus': 'user_reported_download_link_unavailable_runtime_failure_not_established',
        'v4VisualStatus': 'path_revision_requested_by_user', 'v4UserApproval': False,
        'v4BundleUnchanged': next(row['unchanged'] for row in prior if row['path'] == 'oakvalley_v4/bundle.json'),
        'v6BundleUnchanged': next(row['unchanged'] for row in prior if row['path'] == 'oakvalley_v6/bundle.json'),
        'v5UserApproval': False, 'v6UserApproval': False, 'v7UserApproval': False, 'productionIntegration': False,
    }
    report['passed'] = report['originalProjectPreserved'] and all(row['unchanged'] for row in prior) and actual_zip == ZIP_SHA
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ['passed', 'originalProjectFileCount', 'priorCandidateBaselineCount', 'frozenV4BaselineCount', 'frozenV5BaselineCount', 'frozenV6BaselineCount', 'originalProjectChanged', 'originalProjectMissing', 'v2BundleUnchanged', 'v3BundleUnchanged', 'v4BundleUnchanged', 'v6BundleUnchanged']}, ensure_ascii=False))
    if not report['passed']:
        raise AssertionError('Original or previous-candidate files changed; inspect the report.')


if __name__ == '__main__':
    main()
