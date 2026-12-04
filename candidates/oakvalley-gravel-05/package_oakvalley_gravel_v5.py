"""Package the owner's private gravel-map review from verified runtime outputs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib, json, re, shutil, zipfile

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'oakvalley_v5'
OUT=ROOT/'oakvalley_v5_deliverables'
OUT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
jwrite=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
qa=json.loads((SRC/'qa/v5-focused-qa-report.json').read_text())
assert qa['passed']
for key,fn in [('bundle','bundle.json'),('doorContract','door-contract.json'),('test','qa/verify_gravel.cjs')]+[(f,f)for f in ['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html']]:
    assert qa['inputHashes'][key]==sha(SRC/fn),'Changed after runtime test: '+fn
review=json.loads((ROOT/'v5_materials_research/draft-2-visual-review.json').read_text())
assert '0d9f60ec600ed036698962f9fe99c93333d9aeb441a763a1b8782f8bb14d6561' in json.dumps(review)
shutil.copy2(ROOT/'v5_materials_research/draft-2-visual-review.json',SRC/'qa/independent-visual-review.json')
for fn in ['original-preservation-report.json','reproduction-report.json']:
    assert json.loads((SRC/'qa'/fn).read_text())['passed'],fn
world=json.loads((SRC/'bundle.json').read_text())
template=(SRC/'index.template.html').read_text()
scripts={
    '/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+json.dumps(world,ensure_ascii=False,separators=(',',':')).replace('</',r'<\/')+';',
    '/*__SOURCE_QUEST_ENGINE__*/':(SRC/'source-quest-engine.js').read_text(),
    '/*__QUEST_BRIDGE__*/':(SRC/'quest-bridge.js').read_text(),
    '/*__WORLD_RUNTIME__*/':(SRC/'runtime.js').read_text(),
}
for marker,code in scripts.items():
    assert template.count(marker)==1
    template=template.replace(marker,code)
assert re.findall(r'<script>(.*?)</script>',template,re.S)==list(scripts.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://',template)
html=OUT/'Oakvalley-Earth-and-Gravel.html'
html.write_text(template,encoding='utf8')
captures={v['file']:v for v in qa['captures']}
full=SRC/'qa/v5-full-map.png'
assert sha(full)==captures[full.name]['sha256']
shutil.copy2(full,OUT/'Oakvalley-Gravel-Map.png')
im=Image.open(full).convert('RGB')
# A literal crop of the tested runtime export, enlarged by exact integer 2x.
box=(400,208,864,632)
street=im.crop(box).resize((928,848),Image.Resampling.NEAREST)
street.save(OUT/'Oakvalley-Gravel-Street.png')
shutil.copy2(SRC/'qa/v5-workshop-yard.png',OUT/'Oakvalley-Gravel-Workshop.png')
old=Image.open(ROOT/'oakvalley_v4_deliverables/Oakvalley-Medieval-Map.png').convert('RGB')
oldstreet=old.crop(box).resize((928,848),Image.Resampling.NEAREST)
comparison=Image.new('RGB',(1888,950),'#20251e')
d=ImageDraw.Draw(comparison)
font=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n,index=1)
d.text((16,16),'이전 · 돌포장 광장',font=font(25),fill='#e8dabd')
d.text((960,16),'수정 · 흙이 드러나는 잔자갈길',font=font(25),fill='#e8dabd')
comparison.paste(oldstreet,(16,60));comparison.paste(street,(960,60))
d.text((16,920),'같은 위치 · 같은 2배율 · 실제 후보 Canvas 전체 지도에서 자른 화면',font=font(16),fill='#b8c4ab')
comparison.save(OUT/'Oakvalley-Gravel-Before-After.png')

readme='''# 오크밸리 V5 — 흙이 드러나는 잔자갈길

사용자가 선택한 길 재료를 실제 지도에 적용한 별도 검수 후보입니다. 제공받은 A04 원본 PNG의 흙과 작은 자갈을 그대로 배치했습니다.

## 수정한 화면

- 상점가와 우물 주변의 넓은 돌포장을 연결된 흙 바닥으로 바꿨습니다.
- 주요 길의 중심과 공방 앞에는 작은 자갈을 더 모으고, 집 앞마당과 숲길에는 흙이 더 드러나게 했습니다.
- 원본에서 고유한 작은 자갈 9개와 같은 명도의 흙 변형 3개를 재사용했습니다. 신규 원화 제작 수는 0입니다. 기존 PNG의 색, 원래 픽셀, 시점과 크기는 바꾸지 않았습니다.
- 검은 테두리가 강한 돌의 비중을 낮추고, 가장자리의 같은 풀 반복은 모퉁이 몇 곳의 작은 군집으로 줄였습니다.
- 돌다리는 구조물로 유지했습니다. 이번에 줄인 것은 마을의 넓은 포장 바닥입니다.

실제 재질은 '잔자갈이 섞인 흙길'입니다. 참고 화면을 복사하거나 회색 도로로 채운 지도가 아닙니다.

## 실행

`Oakvalley-Earth-and-Gravel.html`을 내려받은 뒤 PC 브라우저에서 엽니다. 실행 코드·지도·PNG가 파일에 포함돼 있습니다. 외부 서버와 유료 API를 사용하지 않습니다.

방향키/WASD 이동, E 대화·살펴보기·문 출입, Shift 달리기, J 의뢰·가방입니다. 상단 '전체 보기'로 지도 전체를 볼 수 있습니다. 여관·가게·공방·주택 두 채에 들어갈 수 있고, 실내 크기는 V4의 작아진 상태를 유지했습니다.

V5 전용 저장을 사용합니다. 정식 세이브와 이전 후보의 저장을 읽거나 덮어쓰지 않습니다.

앞서 보고된 문제는 다운로드 링크 자체가 열리지 않는 것이었습니다. 이 파일의 사용자 PC 다운로드·실행 성공 여부는 아직 확인되지 않았습니다. 함께 제공한 전체 지도와 확대 PNG로 화면을 먼저 검수할 수 있습니다.

## 확인한 범위

실제 후보 JavaScript와 PNG를 Canvas 호스트에서 실행했습니다.

- 마을 주요 이동·상호작용 접근점 47/47.
- 다섯 건물 출입과 올바른 출구로 귀환.
- 다리 양방향 이동, 외부 출구 네 곳 왕복.
- 충돌 표본 22,680곳에서 V4와 차이 0.
- 별도 저장·복원 및 이전 저장 키 보존.
- 기존 15씬, 다섯 실내, 캐릭터·가구·퀘스트·경제 데이터 보존.
- 원본 프로젝트 1,804파일, 이전 후보 23개, V4 주요 산출물 9개 불변.
- 비공개 입력 두 개로 새 폴더에서 재생성한 25개 출력(15 PNG 포함) 바이트 일치.

이는 실제 코드와 이미지의 실행 근거이며 실제 Chrome UI나 사용자 PC 플레이 확인과 다릅니다. 브라우저 바이너리를 사용할 수 없어 그 범위는 미검증입니다. 정식 에디터의 지형 가져오기·다섯 실내 지원은 확정하지 않았습니다.

## 검수 상태와 남은 부분

내부 시각 검수는 이번 길 표면 수정 범위에서 사용자 검수 가능 상태입니다. 사용자 시각 승인, 정식 게임 통합, main 병합, 상용 품질 확정은 하지 않았습니다.

넓게 비는 잔디, 평면적인 지형, 마을 내부 수목 구성과 수관 색의 강도는 남아 있습니다. 이번 수정으로 마을 전체가 완성됐다고 판단하지 않습니다. 실내의 가구는 살펴보기 중심이며 앉기·취침·NPC 생활 일정은 추가하지 않았습니다.

## 포함 파일

- HTML: 별도로 실행하는 검수본.
- PNG: 실제 전체 지도, 상점가 확대, 공방 카메라, 같은 위치의 이전/수정 비교.
- `candidate/`: 맵 bundle, 실행 코드, 독립 저장 계약.
- `png/terrain/`: 원본을 재사용한 독립 PNG와 연결용 기술 atlas.
- `metadata/`, `qa/`: 원본 좌표·고유 ID·논리 크기·피벗·충돌·높이·레이어·연결 규칙·상태·출처 및 검사 근거.

원본·파생 PNG, 이미지가 포함된 HTML·bundle·ZIP은 원본 제공자의 비공개 검수용입니다. 공개 GitHub/CDN/artifact에 올리지 않습니다. 공개 후보 브랜치에는 재현 코드·텍스트 metadata·해시·검사 근거만 등록합니다. 기존 맵 예약 중단, Google 신규 작업 보류, 별도 캐릭터 작업 범위는 유지했습니다.
'''
(OUT/'README_KO.md').write_text(readme,encoding='utf8')
status={'candidateId':world['id'],'bundleSha256':sha(SRC/'bundle.json'),
    'visualReview':'ready_for_user_review_in_limited_surface_scope','userVisualApproval':'pending',
    'functionality':'focused_candidate_canvas_checks_passed','actualBrowserVerified':False,
    'officialEditorCompatibility':'provisional_terrain_extension','productionIntegration':False,
    'newOriginalArtCount':0,'uniqueReusedStoneShapes':9,'unchangedOtherScenes':20,
    'knownRemainingArtIssues':['broad empty lawns','flat terrain','tree placement within town','strong tree-canopy color'],
    'evidence':{'functionalReportSha256':sha(SRC/'qa/v5-focused-qa-report.json'),
                'visualReportSha256':sha(SRC/'qa/independent-visual-review.json'),
                'sourcePixelReportSha256':sha(SRC/'source-pixel-validation.json'),
                'preservationReportSha256':sha(SRC/'qa/original-preservation-report.json'),
                'reproductionReportSha256':sha(SRC/'qa/reproduction-report.json')}}
jwrite(SRC/'candidate-status.json',status)
manifest={**status,'selfContainedHtml':True,'embeddedScriptsMatchVerifiedInputs':True,'publicPixelUpload':False,
    'fullMapCaptureSha256':sha(full),'streetCrop':{'sourceSha256':sha(full),'rect':list(box),'integerScale':2},
    'downloadOnUserDevice':'not_yet_confirmed','files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OUT.iterdir()) if p.suffix in ['.png','.html','.md']}}
jwrite(OUT/'delivery-manifest.json',manifest)
zip_path=OUT/'Oakvalley-Gravel-Private.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(OUT.iterdir()):
        if p.suffix in ['.png','.html','.md','.json']:
            z.write(p,p.name)
    for name in ['bundle.json','runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html','door-contract.json']:
        z.write(SRC/name,'candidate/'+name)
    for p in sorted((SRC/'terrain-private').glob('*.png')):
        z.write(p,'png/terrain/'+p.name)
    for name in ['terrain-asset-registry.json','terrain-placement-manifest.json','source-provenance.json','source-pixel-validation.json','candidate-status.json']:
        z.write(SRC/name,'metadata/'+name)
    for p in sorted((SRC/'qa').glob('*.json')):
        z.write(p,'qa/'+p.name)
    for name in ['v5-inn-frontage.png','v5-workshop-yard.png','v5-home-yard.png','v5-forest-lane.png','v5-bridge.png']:
        z.write(SRC/'qa'/name,'qa/'+name)
with zipfile.ZipFile(zip_path) as z:
    assert not any(n.lower().endswith('.zip') for n in z.namelist())
    assert z.read('candidate/bundle.json')==(SRC/'bundle.json').read_bytes()
    assert z.read(html.name)==html.read_bytes()
jwrite(OUT/'package-validation.json',{'passed':True,'candidateId':world['id'],'htmlSha256':sha(html),'bundleSha256':sha(SRC/'bundle.json'),
    'zipSha256':sha(zip_path),'zipBytes':zip_path.stat().st_size,'embeddedScriptCount':4,'externalImageOrScriptRequests':0,
    'testedInputsMatchPackage':True,'sourceArchiveCountInPackage':0,'ownerPrivateReviewOnly':True})
print(json.dumps({'passed':True,'candidateId':world['id'],'output':str(OUT),'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(OUT.iterdir()) if p.is_file()}},ensure_ascii=False))
