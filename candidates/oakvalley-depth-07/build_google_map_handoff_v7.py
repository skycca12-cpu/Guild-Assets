"""Build one private, plain JSON handoff from the immutable tested V7 candidate.

Only the two named handoff outputs are written. No game/candidate/source file,
existing delivery file, previous QA result, or original archive is modified.
"""
from pathlib import Path
from collections import Counter
import argparse
import base64
import hashlib
import io
import json
import time

from PIL import Image

FROZEN_BUNDLE_SHA = 'd990f223f8e293da9d5d8c4586c4315a16059d2556637cc608fc8082df4e807b'
DELIVERY_HTML_SHA = 'd0367dc10df0d3c8925c1c1e53f224fe14e1d8db57df57a420d07b786aea5917'
DELIVERY_HTML_BYTES = 19898265
RUNTIME_FILES = ['runtime.js', 'quest-bridge.js', 'source-quest-engine.js', 'index.template.html']
STORY_FILES = ['project/data/region-plan.json', 'project/data/world-topology-v3.json']
GUIDANCE_FILES = ['project/asset-catalog/ASSET-LICENSES.md', 'oakvalley_coherence_research/GRAPHICS-STANDARD.snapshot.md']
CONTRACT_FILES = {
    'doors': 'door-contract.json',
    'layoutChanges': 'layout-change-manifest.json',
    'bridgeAssembly': 'bridge-assembly-manifest.json',
    'yardChanges': 'yards-change-manifest.json',
    'interiors': 'interiors-manifest.json',
}
VERIFICATION_FILES = {
    'focusedRuntime': 'v7-focused-qa-report.json',
    'runtimeRenders': 'v7-render-receipt.json',
    'independentVisualReview': 'independent-visual-review.json',
    'originalPreservation': 'original-preservation-report.json',
    'reproduction': 'reproduction-report.json',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def embedded_image_bytes(value):
    assert isinstance(value, str) and value.startswith('data:image/png;base64,'), 'An image is not an embedded PNG data URI.'
    data = base64.b64decode(value.split(',', 1)[1], validate=True)
    assert data.startswith(b'\x89PNG\r\n\x1a\n'), 'Invalid PNG signature.'
    return data


def decode_png_bank(images):
    records = {}
    for key, uri in images.items():
        data = embedded_image_bytes(uri)
        with Image.open(io.BytesIO(data)) as im:
            assert im.format == 'PNG', key
            im.load()
            records[key] = {'sha256': sha(data), 'bytes': len(data), 'width': im.width,
                            'height': im.height, 'mode': im.mode, 'decoded': True}
    return records


def check_references(world):
    counts = Counter()
    image_use_counts = Counter()
    portal_links = []
    regions = world['regions']

    def require_image(key, context, kind):
        assert isinstance(key, str) and key in world['images'], f'Missing image key at {context}: {key!r}'
        counts[kind] += 1
        image_use_counts[key] += 1

    assert world['startRegion'] in regions
    for rid, region in regions.items():
        document = region['document']
        assert document['regionId'] == rid
        assets = {asset['id']: asset for asset in region['assets']}
        assert len(assets) == len(region['assets']), f'Duplicate asset ID in {rid}'
        for asset in region['assets']:
            require_image(asset['source']['url'], f'{rid}/{asset["id"]}/source', 'assetSource')
            for direction, sprite in asset.get('directionalSprites', {}).items():
                if sprite.get('url') is not None:
                    require_image(sprite['url'], f'{rid}/{asset["id"]}/{direction}', 'directionalSprite')
        for i, draw in enumerate(region.get('terrainDraws', [])):
            require_image(draw['image'], f'{rid}/terrainDraws/{i}', 'terrainDraw')
        if region.get('player'):
            require_image(region['player']['image'], f'{rid}/player', 'player')
        for obj in document['objects']:
            assert obj['assetId'] in assets, f'Missing placed asset at {rid}/{obj["instanceId"]}'
            counts['placedObject'] += 1
        portals = {p['id']: p for p in document['portals']}
        assert len(portals) == len(document['portals']), f'Duplicate portal ID in {rid}'
        for portal in document['portals']:
            target_id = portal['targetRegionId']
            assert target_id in regions, f'Missing target region at {rid}/{portal["id"]}'
            target_portal = portal.get('targetPortalId')
            if target_portal is not None:
                assert any(p['id'] == target_portal for p in regions[target_id]['document']['portals']), f'Missing target portal at {rid}/{portal["id"]}'
            portal_links.append({'regionId': rid, 'portalId': portal['id'],
                                 'targetRegionId': target_id, 'targetPortalId': target_portal})
    return {'counts': dict(counts), 'portalLinks': portal_links,
            'usedImageKeyCount': len(image_use_counts), 'perImageUseCount': dict(image_use_counts),
            'missingImageKeys': [], 'missingPlacedAssets': [], 'missingPortalTargets': []}


def scene_inventory(world):
    entries = []
    for rid, region in world['regions'].items():
        d = region['document']
        assert (d['width'], d['height'], d['tileSize']) == (90, 63, 16), rid
        scene_type = 'interior' if d.get('settings', {}).get('environment') == 'interior' else 'exterior'
        entries.append({'regionId': rid, 'name': d.get('settings', {}).get('name', rid),
                        'sceneType': scene_type, 'grid': {'width': d['width'], 'height': d['height'], 'tileLogicalPx': d['tileSize']},
                        'logicalPixelSize': {'width': d['width'] * d['tileSize'], 'height': d['height'] * d['tileSize']},
                        'cameraBounds': region.get('cameraBounds'), 'objectCount': len(d['objects']),
                        'assetRegistrationCount': len(region['assets']), 'terrainDrawCount': len(region.get('terrainDraws', [])),
                        'portalCount': len(d['portals'])})
    exterior = [e['regionId'] for e in entries if e['sceneType'] == 'exterior']
    interior = [e['regionId'] for e in entries if e['sceneType'] == 'interior']
    compact_rooms = {e['regionId']: e['cameraBounds'] for e in entries if e['cameraBounds'] is not None}
    assert len(entries) == 21 and len(exterior) == 14 and len(interior) == 7
    assert len(compact_rooms) == 5 and all(rid.startswith('oakvalley_') for rid in compact_rooms)
    assert world['sourceStory']['interiorSceneCount'] == 2
    return {'sceneCount': len(entries), 'exteriorRegionCount': len(exterior), 'interiorSceneCount': len(interior),
            'exteriorRegionIds': exterior, 'interiorRegionIds': interior,
            'commonGrid': {'width': 90, 'height': 63, 'tileLogicalPx': 16, 'mapLogicalPixelWidth': 1440, 'mapLogicalPixelHeight': 1008},
            'compactOakvalleyRooms': compact_rooms, 'regions': entries,
            'legacyCountHint': {'field': 'world.sourceStory.interiorSceneCount', 'preservedLegacyValue': 2,
                                'actualInteriorCount': 7, 'additionalOakvalleyRoomCount': 5,
                                'worldFieldModified': False,
                                'explanation': 'The value 2 describes the earlier pair of story interiors. The frozen world also contains five Oakvalley interiors. Derive the current count from world.regions; do not discard those five rooms.'}}


def assemble_html(handoff):
    files = handoff['runtimeReference']['files']
    text = files['index.template.html']['content']
    replacements = {
        '/*__WORLD_BUNDLE__*/': 'window.WORLD_BUNDLE=' + compact(handoff['world']).decode('utf-8').replace('</', r'<\/') + ';',
        '/*__SOURCE_QUEST_ENGINE__*/': files['source-quest-engine.js']['content'],
        '/*__QUEST_BRIDGE__*/': files['quest-bridge.js']['content'],
        '/*__WORLD_RUNTIME__*/': files['runtime.js']['content'],
    }
    for marker, code in replacements.items():
        assert text.count(marker) == 1, f'Unexpected template marker count: {marker}'
        text = text.replace(marker, code)
    return text.encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root.resolve()
    src = root / 'oakvalley_v7'
    out = root / 'oakvalley_v7_deliverables'
    out.mkdir(exist_ok=True)
    output = out / 'Dungeon-Guild-Maps-V7.json'
    validation_path = out / 'google-map-handoff-validation.json'
    source_snapshots = {}

    def source_record(rel, is_json=False):
        raw = (root / rel).read_bytes()
        text = raw.decode('utf-8')
        source_snapshots[rel] = sha(raw)
        record = {'sourcePath': rel, 'sha256': sha(raw), 'bytes': len(raw),
                  'mediaType': 'application/json' if is_json else 'text/plain; charset=utf-8',
                  'content': json.loads(text) if is_json else text}
        if is_json:
            record['canonicalJsonSha256'] = sha(compact(record['content']))
            record['sha256Meaning'] = 'Original source-file bytes; canonicalJsonSha256 describes the embedded JSON content without source indentation.'
        return record

    world_raw = (src / 'bundle.json').read_bytes()
    assert sha(world_raw) == FROZEN_BUNDLE_SHA, 'The announced V7 candidate is no longer frozen.'
    world = json.loads(world_raw.decode('utf-8'))
    source_snapshots['oakvalley_v7/bundle.json'] = FROZEN_BUNDLE_SHA
    assert len(world['images']) == 438
    files = {name: source_record('oakvalley_v7/' + name) for name in RUNTIME_FILES}
    story = {Path(rel).name: source_record(rel, True) for rel in STORY_FILES}
    guidance = {Path(rel).name: source_record(rel) for rel in GUIDANCE_FILES}
    contracts = {key: source_record('oakvalley_v7/' + name, True) for key, name in CONTRACT_FILES.items()}
    verification = {key: source_record('oakvalley_v7/qa/' + name, True) for key, name in VERIFICATION_FILES.items()}
    qa = verification['focusedRuntime']['content']
    renders = verification['runtimeRenders']['content']
    visual = verification['independentVisualReview']['content']
    preserved = verification['originalPreservation']['content']
    reproduced = verification['reproduction']['content']
    assert qa['passed'] and preserved['passed'] and reproduced['passed']
    assert qa['inputHashes']['bundle'] == renders['bundleSha256'] == visual['bundleSha256'] == preserved['candidateBundleSha256'] == reproduced['candidateBundleSha256'] == FROZEN_BUNDLE_SHA
    assert visual['userApproval'] == 'pending'
    for name, record in files.items():
        assert record['sha256'] == qa['inputHashes'][name] == renders['sourceScripts'][name]
    assert contracts['doors']['sha256'] == qa['inputHashes']['doorContract']
    images = decode_png_bank(world['images'])
    references = check_references(world)
    inventory = scene_inventory(world)
    for key, record in images.items():
        record['runtimeReferenceCount'] = references['perImageUseCount'].get(key, 0)

    handoff = {
        'format': 'dungeon-guild-map-handoff-v1',
        'formatVersion': 1,
        'candidateId': world['id'],
        'purpose': 'Same-owner private game-map data and renderer reference for a requested Google implementation/quality handoff.',
        'status': {'userVisualQualityApproved': False, 'commercialQualityApproved': False, 'userApproval': 'pending',
                   'googleApplied': False, 'googleExecutionVerified': False, 'officialEditorImportVerified': False,
                   'productionMainIntegrated': False, 'actualBrowserVerified': False,
                   'candidateFunctionalEvidence': 'The embedded reports cover actual JavaScript/PNG Node Canvas execution in the stated limited scope.'},
        'privacy': {'containsExtractablePrivatePngs': True, 'sameOwnerPrivateDevelopmentOnly': True,
                    'publicRepositoryCdnOrArtifactUploadAllowed': False, 'originalSourceZipArchivesIncluded': False,
                    'aiTrainingAllowed': False, 'originalAssetsOrApprovedCharactersOverwritten': False},
        'worldSource': {'sourcePath': 'oakvalley_v7/bundle.json', 'sha256': FROZEN_BUNDLE_SHA, 'bytes': len(world_raw),
                        'canonicalJsonSha256': sha(compact(world)), 'parsedContentPreservedExactly': True,
                        'note': 'The world object is unchanged. The outer handoff is minified, so its formatting differs from the original source JSON.'},
        'inventory': inventory,
        'world': world,
        'pngInventory': {'imageKeyCount': len(images), 'uniquePngByteHashes': len({v['sha256'] for v in images.values()}),
                         'usedImageKeyCount': references['usedImageKeyCount'], 'encoding': 'data:image/png;base64',
                         'allImageBytesRemainIn': 'world.images', 'decodedAndHashed': True, 'byKey': images},
        'runtimeReference': {'role': 'Exact tested standalone candidate renderer reference; this is not a claim of production editor import compatibility.',
                             'files': files, 'worldGlobal': 'window.WORLD_BUNDLE',
                             'assembly': {'templateFile': 'index.template.html',
                                          'replacementOrder': ['/*__WORLD_BUNDLE__*/', '/*__SOURCE_QUEST_ENGINE__*/', '/*__QUEST_BRIDGE__*/', '/*__WORLD_RUNTIME__*/'],
                                          'worldScriptRule': 'window.WORLD_BUNDLE= + minified UTF-8 JSON of world with </ replaced by <\\/ + semicolon',
                                          'expectedDeliveryHtml': 'Oakvalley-V7-Play.html', 'expectedHtmlSha256': DELIVERY_HTML_SHA,
                                          'expectedHtmlBytes': DELIVERY_HTML_BYTES}},
        'storyDocuments': story,
        'contracts': contracts,
        'verification': verification,
        'assetGuidance': {
            'documents': guidance,
            'latestOwnerDirection': 'Maximize appropriate reuse of the eight owner-provided original packs while preserving the planned warm, coherent medieval-European pixel-art mood and existing story.',
            'scopeOfThisFile': 'All 438 PNG keys of the frozen candidate are included. The eight original source ZIP archives and unused originals are not included.',
            'unusedOriginalAccessRule': 'Use an unused original only after the receiving environment can actually access its file and its license is checked. Do not claim an original is available when it is not accessible.',
            'reusePriority': {'A01': 'Cainos Basic: principal top-down environment',
                              'A02': 'Only Village Props pieces that fit the top-down view',
                              'A03': 'Bluexel supplementary environment pieces when visually compatible',
                              'A04': 'Pixel Crawler architecture, interiors and facilities when their purpose and scale fit',
                              'A06': 'Cainos icons where an actual existing feature needs them'},
            'heldOrReserved': {'A05': 'CraftPix remains on hold; do not newly use, transform, train on, or redistribute it in this task.',
                               'A07': 'Reserved character scope; do not interfere with the separate character review/rework assignment.',
                               'A08': 'Reserved character scope; do not interfere with the separate character review/rework assignment.'},
            'preserve': ['Existing approved characters and protagonist', 'elena_v2_sheet.png', 'Formal game saves and working main',
                         'Original source images and original source archives', 'The exact current world object in this handoff as the comparison baseline'],
            'qualityRules': ['Maintain consistent pixel density, viewpoint, lighting and scale.',
                             'Keep ground and height connections coherent, entrances reachable, and visual density purposeful.',
                             'Avoid simplistic shapes, repeated crop collage, color-only quantity inflation, or source-clone claims.',
                             'Record visual, functional, browser/editor, and user approval states separately.'],
            'paidApiUseAllowed': False,
        },
        'referenceIntegrity': {k: v for k, v in references.items() if k != 'perImageUseCount'},
    }
    payload = compact(handoff)
    assert payload.startswith(b'{') and b'\n' not in payload and b'\r' not in payload
    output.write_bytes(payload)

    # Validate the actual written file, including byte-exact embedded scripts.
    reread_raw = output.read_bytes()
    reread = json.loads(reread_raw.decode('utf-8'))
    assert reread['world'] == world
    assert reread['worldSource']['canonicalJsonSha256'] == sha(compact(world))
    for name in RUNTIME_FILES:
        reconstructed = reread['runtimeReference']['files'][name]['content'].encode('utf-8')
        assert reconstructed == (src / name).read_bytes()
        assert sha(reconstructed) == reread['runtimeReference']['files'][name]['sha256']
    for key, record in reread['pngInventory']['byKey'].items():
        assert sha(embedded_image_bytes(reread['world']['images'][key])) == record['sha256']
    assert check_references(reread['world']) == references
    for rel, expected in source_snapshots.items():
        assert sha((root / rel).read_bytes()) == expected, f'Source changed during handoff build: {rel}'

    html_path = out / 'Oakvalley-V7-Play.html'
    deadline = time.monotonic() + 50
    while not html_path.exists() and time.monotonic() < deadline:
        time.sleep(1)
    assert html_path.is_file(), 'The packaged HTML is unavailable; byte comparison was not completed.'
    delivery_html = html_path.read_bytes()
    rebuilt_html = assemble_html(reread)
    assert len(delivery_html) == DELIVERY_HTML_BYTES and sha(delivery_html) == DELIVERY_HTML_SHA
    assert rebuilt_html == delivery_html, 'JSON-based HTML reconstruction differs from the actual packaged HTML.'
    validation = {'passed': True, 'format': reread['format'], 'candidateId': world['id'],
                  'candidateBundleSha256': FROZEN_BUNDLE_SHA, 'outputFile': output.name,
                  'outputBytes': len(reread_raw), 'outputSha256': sha(reread_raw), 'minifiedPlainJson': True,
                  'zipOrGzipEncoding': False, 'worldRoundtripEqualsFrozenSource': True,
                  'runtimeFileCount': len(RUNTIME_FILES), 'runtimeSourceBytesMatch': True,
                  'storyDocumentCount': len(story), 'assetGuidanceDocumentCount': len(guidance),
                  'contractCount': len(contracts), 'verificationDocumentCount': len(verification),
                  'regionCount': len(world['regions']), 'exteriorRegionCount': inventory['exteriorRegionCount'],
                  'interiorSceneCount': inventory['interiorSceneCount'], 'compactOakvalleyRoomCount': len(inventory['compactOakvalleyRooms']),
                  'legacyInteriorCountPreserved': 2, 'legacyInteriorCountHintIncluded': True,
                  'pngKeysDecoded': len(images), 'pngRoundtripShaChecks': len(images),
                  'uniquePngByteHashes': len({v['sha256'] for v in images.values()}),
                  'usedImageKeyCount': references['usedImageKeyCount'], 'imageReferenceCounts': references['counts'],
                  'portalTargetChecks': len(references['portalLinks']), 'missingImageKeys': [], 'missingPortalTargets': [],
                  'htmlReassembledFromReadbackJson': True, 'htmlMatchesPackagedBytes': True,
                  'htmlSha256': sha(rebuilt_html), 'htmlBytes': len(rebuilt_html),
                  'sourceFilesRehashedUnchanged': len(source_snapshots),
                  'builderSha256': sha(Path(__file__).resolve().read_bytes()),
                  'userApproval': 'pending', 'googleApplied': False, 'googleExecutionVerified': False,
                  'officialEditorImportVerified': False, 'productionMainIntegrated': False,
                  'publicPixelUpload': False, 'originalZipArchivesIncluded': False,
                  'scope': 'Transfer-file integrity only. No new gameplay, browser, official editor, Google integration, or user visual approval was tested.'}
    validation_path.write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'outputFile': str(output), 'bytes': len(reread_raw), 'sha256': sha(reread_raw),
                      'validationFile': str(validation_path), 'validationSha256': sha(validation_path.read_bytes()),
                      'regions': len(world['regions']), 'pngs': len(images), 'htmlBytesIdentical': True}, ensure_ascii=False))


if __name__ == '__main__':
    main()
