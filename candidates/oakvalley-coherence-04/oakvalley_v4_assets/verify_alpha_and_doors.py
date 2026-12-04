"""Source-assembly alpha components and declared south-door clearance only."""
from collections import deque
from pathlib import Path
import hashlib
import json
from PIL import Image

OUT = Path(__file__).resolve().parent
registry = json.loads((OUT / 'asset-registry.json').read_text(encoding='utf-8'))
mapping = {row['assetId']: row for row in json.loads((OUT / 'building-instance-map.json').read_text(encoding='utf-8'))}


def components(image):
    alpha = image.getchannel('A')
    points = {(x, y) for y in range(image.height) for x in range(image.width) if alpha.getpixel((x, y))}
    result = []
    while points:
        start = min(points, key=lambda p: (p[1], p[0]))
        points.remove(start)
        queue = deque([start])
        count = 0
        min_x = max_x = start[0]
        min_y = max_y = start[1]
        while queue:
            x, y = queue.popleft()
            count += 1
            min_x, max_x = min(min_x, x), max(max_x, x)
            min_y, max_y = min(min_y, y), max(max_y, y)
            for dx, dy in [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]:
                point = (x + dx, y + dy)
                if point in points:
                    points.remove(point)
                    queue.append(point)
        result.append({'pixels': count, 'bounds': [min_x, min_y, max_x + 1, max_y + 1]})
    return sorted(result, key=lambda row: (-row['pixels'], row['bounds']))


rows = []
for asset in registry:
    if asset['id'] not in mapping:
        continue
    image = Image.open(OUT / 'native-private' / (asset['id'] + '.png')).convert('RGBA')
    comp = components(image)
    expected_count = 2 if asset['id'] == 'ov4_workshop_a04' else 1
    pos = mapping[asset['id']]['safeReturnOffset']
    clear = True
    for rect in asset['collisionByDirection']['S']:
        left, top = rect['offsetX'], rect['offsetY']
        near_x = min(max(pos['x'], left), left + rect['w'])
        near_y = min(max(pos['y'], top), top + rect['h'])
        if (pos['x'] - near_x) ** 2 + (pos['y'] - near_y) ** 2 < 8 ** 2:
            clear = False
    rows.append({'id': asset['id'], 'pngSha256': hashlib.sha256((OUT / asset['file']).read_bytes()).hexdigest(),
                 'alphaComponents': comp, 'expectedComponentCount': expected_count,
                 'componentCountMatches': len(comp) == expected_count,
                 'tinyStrayComponents': [part for part in comp if part['pixels'] <= 8],
                 'safeDoorApproachClearFor8pxRadius': clear})

report = {
    'candidate': 'WORLD-OAKVALLEY-COHERENCE-04', 'buildingRevision': 2,
    'method': 'Read actual native PNG alpha as 8-neighbor components and check declared south-door return clearance only.',
    'assets': rows,
    'expectedDisconnectedParts': {'ov4_workshop_a04': 'Original furnace intentionally separated from the main facade within the same assembly.'},
    'sourcePixelValidation': 'source-pixel-validation.json',
    'mapPlacementAndRuntimeCollision': 'not_verified_here',
    'visualReview': 'author_and_parent_reviewed_material_candidate',
    'userApproval': 'unapproved',
}
report['passed'] = len(rows) == 5 and all(row['componentCountMatches'] and not row['tinyStrayComponents'] and row['safeDoorApproachClearFor8pxRadius'] for row in rows)
(OUT / 'building-alpha-and-door-check.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'passed': report['passed'], 'buildingRevision': 2, 'buildingCount': len(rows)}, ensure_ascii=False))
if not report['passed']:
    raise AssertionError('Unexpected alpha components or south-door return collision.')
