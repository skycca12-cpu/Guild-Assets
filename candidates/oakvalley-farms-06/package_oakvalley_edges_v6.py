"""Package V6 from the exact tested private candidate and actual runtime captures.

This packaging step never changes game data, source art, or an earlier candidate.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse, hashlib, json, re, shutil, zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
args = parser.parse_args()
ROOT = args.root.resolve()
SRC = ROOT / 'oakvalley_v6'
OUT = ROOT / 'oakvalley_v6_deliverables'
OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf8'))
def write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')

bundle_hash = sha(SRC / 'bundle.json')
qa = read(SRC / 'qa/v6-focused-qa-report.json')
layout = read(SRC / 'qa/v6-layout-review.json')
capture = read(SRC / 'qa/v6-farm-render-receipt.json')
visual = read(SRC / 'qa/independent-visual-review.json')
preservation = read(SRC / 'qa/original-preservation-report.json')
reproduction = read(SRC / 'qa/reproduction-report.json')
assert qa['passed'] and layout['passed'] and preservation['passed'] and reproduction['passed']
assert qa['inputHashes']['bundle'] == bundle_hash
assert layout['bundleSha256'] == capture['bundleSha256'] == visual['bundleSha256'] == bundle_hash
assert layout['layoutManifestSha256'] == sha(SRC / 'layout-change-manifest.json')
assert visual['userApproval'] == 'pending'
for name in ['runtime.js', 'quest-bridge.js', 'source-quest-engine.js', 'index.template.html']:
    assert sha(SRC / name) == qa['inputHashes'][name] == capture['sourceScripts'][name], name
assert qa['inputHashes']['doorContract'] == sha(SRC / 'door-contract.json')
world = read(SRC / 'bundle.json')
template = (SRC / 'index.template.html').read_text(encoding='utf8')
scripts = {
    '/*__WORLD_BUNDLE__*/': 'window.WORLD_BUNDLE=' + json.dumps(world, ensure_ascii=False, separators=(',', ':')).replace('</', r'<\/') + ';',
    '/*__SOURCE_QUEST_ENGINE__*/': (SRC / 'source-quest-engine.js').read_text(),
    '/*__QUEST_BRIDGE__*/': (SRC / 'quest-bridge.js').read_text(),
    '/*__WORLD_RUNTIME__*/': (SRC / 'runtime.js').read_text(),
}
for marker, code in scripts.items():
    assert template.count(marker) == 1
    template = template.replace(marker, code)
assert re.findall(r'<script>(.*?)</script>', template, re.S) == list(scripts.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://', template)
html = OUT / 'Oakvalley-Natural-Edges.html'
html.write_text(template, encoding='utf8')

full = SRC / 'qa/v6-farms-full-map.png'
full_hash = sha(full)
row = next(c for c in capture['captures'] if c['file'] == full.name)
assert row['sha256'] == full_hash
assert layout['fullMapSha256'] == full_hash
shutil.copy2(full, OUT / 'Oakvalley-V6-Map.png')
before_path = ROOT / 'oakvalley_v5_deliverables/Oakvalley-Gravel-Map.png'
assert sha(before_path) == '273a24be7083ad01a1bad70a0388cae9072e7cfa261e6f978dfbde194d0dec82'
before = Image.open(before_path).convert('RGB')
after = Image.open(full).convert('RGB')
font_path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(size):
    return ImageFont.truetype(font_path, size, index=1)

comparisons = []
def compare(filename, rect, scale, old_label, new_label):
    x0, y0, x1, y1 = rect
    w, h = (x1-x0)*scale, (y1-y0)*scale
    margin, gap, top, bottom = 16, 16, 52, 38
    image = Image.new('RGB', (margin*2 + gap + w*2, top + h + bottom), '#242a20')
    d = ImageDraw.Draw(image)
    d.text((margin, 12), old_label, font=font(20), fill='#e9ddc5')
    d.text((margin+w+gap, 12), new_label, font=font(20), fill='#e9ddc5')
    for source, x in [(before, margin), (after, margin+w+gap)]:
        image.paste(source.crop(rect).resize((w, h), Image.Resampling.NEAREST), (x, top))
    d.text((margin, top+h+9), f'같은 위치 · 같은 {scale}배율 · 실제 후보 맵 실행 화면', font=font(14), fill='#bac5b1')
    image.save(OUT / filename)
    comparisons.append({'file': filename, 'beforeSourceSha256': sha(before_path),
                        'afterSourceSha256': full_hash, 'cropRect': list(rect),
                        'integerScale': scale, 'pixelsRepainted': False})

compare('Oakvalley-V6-Bench-Before-After.png', (248, 704, 440, 872), 2,
        '이전 · 길을 가로막는 벤치', '수정 · 길 옆 연못 쉼터')
compare('Oakvalley-V6-Square-Before-After.png', (400, 312, 944, 632), 1,
        '이전 · 테이블과 흩어진 소품', '수정 · 통로와 휴식 공간 분리')
compare('Oakvalley-V6-Farm-Before-After.png', (240, 560, 384, 688), 3,
        '이전 · 직선으로 끊긴 밭', '수정 · 완만하게 달라지는 경계')
compare('Oakvalley-V6-Bridge-Before-After.png', (1104, 272, 1328, 384), 2,
        '이전 · 반듯하게 끊긴 다리 끝', '수정 · 흙과 맞물리는 돌 끝단')

readme = '''# 오크밸리 V6 — 자연스러운 경계와 길 옆 쉼터

사용자가 지적한 벤치의 통행로 침범, 불필요한 야외 테이블, 직선적인 재질 경계와 목재색 차이를 실제 후보 맵 데이터에서 수정했습니다. 원본 에셋을 사용한 별도 실행 후보이며 정식 게임 반영이나 사용자 승인을 완료한 버전은 아닙니다.

## 이번 수정

- 연못 벤치를 사선 산책로에서 옆의 작은 흙 쉼터로 옮겼습니다. 원래 길과 벤치 앞 접근 공간을 구분했습니다.
- 야외 테이블 세 개를 제거하고 여관 벤치 두 개를 출입문 양옆으로 정리했습니다. 용도가 있는 공방 작업대는 유지했습니다.
- 안내판을 통행로 옆으로 옮기고 상점 앞 상자·자루·수레·통을 건물 측면에 모았습니다.
- 밭과 길의 흙–잔디 경계는 원본 타일의 픽셀을 유지하면서 경계 투명도를 조정했습니다. 길의 긴 경계에는 넓고 얕은 불규칙한 기복을 넣고, 밭의 직각 모서리에는 서로 다른 원본 모서리 알파를 적용했습니다. 단순 흐림이나 반투명 색 덧칠은 사용하지 않았습니다.
- 돌다리는 중앙 바닥과 난간을 유지하고 양쪽 착지부에 원본의 돌 가장자리 타일을 적용했습니다.
- 우물과 안내판 두 소품의 목재색을 주변 A04 건물의 목재 팔레트에 맞췄습니다. 원본 PNG는 보존하고 별도 후보 ID를 사용했습니다. 우물 돌 부분은 유지했습니다.
- 기존 작물 39개, 캐릭터, 퀘스트, 다섯 작은 실내를 포함한 다른 20씬을 보존했습니다.

새로 그린 원화는 0개입니다. 기존 소품 두 개의 색조 적응과 기존 지형 픽셀의 연결용 알파 조정입니다. 기존 PNG가 모두 원래 RGB 그대로라고 주장하지 않습니다.

## 실행

`Oakvalley-Natural-Edges.html`을 내려받은 뒤 PC 브라우저에서 엽니다. 지도·PNG·코드가 한 파일에 포함되어 별도 서버나 API가 필요하지 않습니다.

WASD/방향키로 이동, E로 대화·살펴보기·문 출입, Shift로 달리기, J로 의뢰·가방을 엽니다. 상단 '전체 보기'는 지도 전체를 표시합니다. V6 전용 저장을 사용합니다.

함께 제공한 PNG는 실제 후보 실행 코드가 출력한 지도와 같은 위치의 이전/수정 비교입니다. 사용자의 이전 문제는 다운로드 링크 자체가 열리지 않는 것이었으며, 사용자 PC에서의 다운로드·브라우저 실행 성공은 아직 확인하지 못했습니다. 이미지로도 변경 결과를 확인할 수 있습니다.

## 검증한 범위

실제 JavaScript와 PNG를 Canvas 실행 호스트에서 검증했습니다. 넓은 잔디로 우회해 도착하는 것만으로 통행을 통과 처리하지 않았습니다. 지정한 여섯 통행 구간의 선을 따라 실제 이동 키 입력을 실행했고, 길 안으로 가구의 불투명 픽셀과 충돌 영역이 들어오는지도 확인했습니다.

밭 접근, 다리 양방향 이동, 변경한 소품의 충돌 범위, 별도 저장·복원과 기존 데이터 보존을 추가로 확인했습니다. 이동·삭제한 소품의 충돌은 의도대로 달라집니다. 변경 영역 밖의 기존 충돌 보존은 별도로 확인했습니다. 자세한 결과와 입력 SHA는 `qa/`에 있습니다.

이 실행 근거는 실제 Chrome 창이나 사용자 PC 플레이 검증과 다릅니다. 정식 에디터의 확장 지형·실내 가져오기 지원도 아직 검증되지 않았습니다. V6에서 앉기 애니메이션, 농사 성장·수확, NPC 생활 일정은 새로 구현하지 않았습니다.

## 검수 상태

이번 제한된 배치·경계·두 소품 색조 수정은 사용자 검수 후보입니다. 사용자 시각 승인과 정식 게임 통합은 대기입니다. 마을 전체의 밀도, 수목 구성과 입체감까지 완성한 것으로 처리하지 않습니다.

검수할 부분은 연못 벤치 옆으로 길이 막힘 없이 이어지는지, 야외 테이블을 뺀 공간이 자연스러운지, 밭·길·다리의 경계가 여전히 잘라 붙인 것처럼 보이는지, 우물과 안내판 색이 주변 건물과 어울리는지입니다.

## 파일과 원본 보호

- HTML: 독립 실행 검수본.
- PNG: 실제 전체 지도 및 벤치·상점가·밭·다리 비교.
- `candidate/`: 실제 맵 데이터와 실행 코드.
- `png/`: 이번에 적용한 독립 지형·소품 PNG.
- `metadata/`, `qa/`: 논리 크기, 피벗, 충돌, 레이어, 연결 규칙, 출처, 변경 범위와 검증 근거.

원본 또는 파생 이미지를 포함한 파일은 원본 제공자의 비공개 검수용입니다. 공개 GitHub/CDN/artifact에 올리지 않습니다. 공개 후보 브랜치에는 코드와 텍스트 근거만 등록합니다. 정식 main, 이전 후보, 승인 원본, 캐릭터와 정식 세이브는 덮어쓰지 않습니다.
'''
(OUT / 'README_KO.md').write_text(readme, encoding='utf8')
status = {
    'candidateId': world['id'], 'bundleSha256': bundle_hash,
    'visualReview': 'ready_for_user_review_limited_scope', 'userVisualApproval': 'pending',
    'functionality': 'focused_candidate_canvas_checks_passed', 'actualBrowserVerified': False,
    'officialEditorCompatibility': 'provisional_terrain_extension', 'productionIntegration': False,
    'newOriginalArtCount': 0, 'adaptedExistingPropCount': 2, 'candidatePropRgbChanged': True,
    'removedOutdoorTableCount': 3, 'existingCropDecorationsPreserved': 39,
    'unchangedOtherScenes': 20, 'actualSittingAnimationAdded': False, 'newAgricultureGameplay': False,
    'evidence': {p.name: sha(p) for p in [SRC/'qa/v6-focused-qa-report.json', SRC/'qa/v6-layout-review.json',
                 SRC/'qa/independent-visual-review.json', SRC/'qa/original-preservation-report.json', SRC/'qa/reproduction-report.json']},
}
write(SRC / 'candidate-status.json', status)
manifest = {**status, 'selfContainedHtml': True, 'verifiedRuntimeScriptsMatchEmbeddedScripts': True,
    'fullMapCaptureSha256': full_hash, 'comparisons': comparisons, 'publicPixelUpload': False,
    'downloadOnUserDevice': 'not_yet_confirmed',
    'files': {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(OUT.iterdir()) if p.suffix in ['.png', '.html', '.md']}}
write(OUT / 'delivery-manifest.json', manifest)
zip_path = OUT / 'Oakvalley-V6-Private.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in sorted(OUT.iterdir()):
        if p.suffix in ['.png', '.html', '.md'] or p.name == 'delivery-manifest.json':
            z.write(p, p.name)
    for name in ['bundle.json', 'runtime.js', 'quest-bridge.js', 'source-quest-engine.js', 'index.template.html', 'door-contract.json']:
        z.write(SRC / name, 'candidate/' + name)
    for folder, dest in [('terrain-private', 'png/terrain'), ('props-private', 'png/props')]:
        for p in sorted((SRC / folder).glob('*.png')):
            z.write(p, dest + '/' + p.name)
    for name in ['terrain-edge-asset-registry.json', 'terrain-edge-source-report.json', 'terrain-edge-change-manifest.json',
                 'layout-change-manifest.json', 'props-adaptation-registry.json', 'candidate-status.json']:
        z.write(SRC / name, 'metadata/' + name)
    for p in sorted((SRC / 'qa').glob('*.json')):
        z.write(p, 'qa/' + p.name)
    for p in sorted((SRC / 'qa').glob('*camera.png')):
        z.write(p, 'qa/' + p.name)
with zipfile.ZipFile(zip_path) as z:
    assert not any(name.lower().endswith('.zip') for name in z.namelist())
    assert z.read('candidate/bundle.json') == (SRC / 'bundle.json').read_bytes()
    assert z.read(html.name) == html.read_bytes()
write(OUT / 'package-validation.json', {
    'passed': True, 'candidateId': world['id'], 'bundleSha256': bundle_hash, 'htmlSha256': sha(html),
    'zipSha256': sha(zip_path), 'zipBytes': zip_path.stat().st_size, 'embeddedScriptCount': 4,
    'externalImageOrScriptRequests': 0, 'testedInputsMatchPackage': True, 'ownerPrivateReviewOnly': True,
    'originalSourceArchivesIncluded': 0,
})
print(json.dumps({'passed': True, 'candidateId': world['id'], 'files': {
    p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(OUT.iterdir()) if p.is_file()}}, ensure_ascii=False))
