"""Private owner-review delivery. Never upload output assets/HTML to public Git."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib, json, re, shutil, zipfile

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'oakvalley_v2'
OUT=ROOT/'oakvalley_v2_deliverables'
OUT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads((SRC/'qa/v2-focused-qa-report.json').read_text())
assert report['passed'] is True
assert report['inputHashes']['bundle']==sha(SRC/'bundle.json'),'QA is for an older composition'
for name in ['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html']:
    assert report['inputHashes'][name]==sha(SRC/name),name
world=json.loads((SRC/'bundle.json').read_text())
template=(SRC/'index.template.html').read_text()
scripts={
    '/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+json.dumps(world,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';',
    '/*__SOURCE_QUEST_ENGINE__*/':(SRC/'source-quest-engine.js').read_text(),
    '/*__QUEST_BRIDGE__*/':(SRC/'quest-bridge.js').read_text(),
    '/*__WORLD_RUNTIME__*/':(SRC/'runtime.js').read_text(),
}
for marker,content in scripts.items():
    assert template.count(marker)==1
    template=template.replace(marker,content)
html=OUT/'Oakvalley-Visual-Rebuild.html'
html.write_text(template,encoding='utf8')
embedded=re.findall(r'<script>(.*?)</script>',template,re.S)
assert len(embedded)==4 and embedded==list(scripts.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://',template)

# All map pixels come from the candidate's actual renderer or original source
# composition, never from the commercial-game reference screenshots.
shutil.copy2(SRC/'qa/v2-map.png',OUT/'Oakvalley-Rebuilt-Map.png')
shutil.copy2(SRC/'qa/v2-inn-1440.png',OUT/'Oakvalley-Play-View.png')
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
boldpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font=lambda size,bold=False:ImageFont.truetype(boldpath if bold else fontpath,size,index=1)
canvas=Image.new('RGB',(1800,770),'#202c24');d=ImageDraw.Draw(canvas)
d.text((24,16),'오크밸리 · 같은 원본 에셋, 생활 공간을 다시 구성',font=font(30,True),fill='#eee5cd')
panels=[('이전 후보 — 사용자 시각 불합격',ROOT/'world_candidate/qa/oakvalley_village-runtime.png'),
        ('재구성 후보 — 시각 승인 전',OUT/'Oakvalley-Rebuilt-Map.png')]
for col,(label,p) in enumerate(panels):
    x=col*900
    d.text((x+24,66),label,font=font(21,True),fill='#e4c482')
    im=Image.open(p).convert('RGB')
    assert im.size==(1440,1008),(p,im.size)
    canvas.paste(im.resize((900,630),Image.Resampling.NEAREST),(x,108))
d.text((24,742),'실제 배치 데이터의 전체 지도 · 동일 축척 · 기능 시험과 미술/사용자 승인은 별개',font=font(15),fill='#bbc8ad')
canvas.save(OUT/'Oakvalley-Before-After.png')

readme='''# 오크밸리 — 생활 공간 재구성 후보

## 바로 실행

`Oakvalley-Visual-Rebuild.html`을 PC에 내려받아 Chrome 또는 Edge로 열고 **마을 둘러보기**를 누릅니다. 별도 설치·서버·API 없이 원본 이미지와 실행 코드가 파일 안에 포함되어 있습니다.

- 방향키 / WASD: 걷기. Shift: 달리기. E: 대화·살펴보기·지역 이동.
- **전체 보기**: 마을 전체 배치. **의뢰 · 가방** 또는 J: 기존 의뢰와 소지품.
- **배치 편집**: 후보 배치만 편집. **저장**: 이 재구성 후보의 별도 저장.

권장 동선은 북서 길드 입구 → 여관과 상점의 공용 마당 → 우물 광장 → 작업장 → 동쪽 다리입니다. 서쪽과 남쪽 집의 텃밭은 생활 공간을 보여주는 장식이며 재배·수확 기능을 새로 구현했다고 표시하지 않았습니다.

## 이번에 실제로 바뀐 범위

외부 14개 지역 중 **오크밸리 한 지역**을 교체했습니다. 90×63칸, 논리 16px, 전체 1440×1008 규격을 유지합니다. 나머지 지역과 기존 의뢰 연결은 이전 후보의 상태이며 이번 미술 재검수에 합격한 것으로 취급하지 않습니다.

여관과 상점의 공용 앞마당, 우물 광장, 작업장, 주택 텃밭, 강과 실제 횡단 다리로 공간을 구별했습니다. 기존 주택·주민·퀘스트 ID와 네 지역 출구는 보존했습니다. 새 이야기, 상점 수, 상품 가격이나 주민 수를 정식 기획으로 확정하지 않았습니다.

제공받은 Cainos Basic / Village Props / Bluexel / Pixel Crawler 원본을 재사용했습니다. 참조 게임의 화면에서 픽셀을 가져오지 않았고, 원본 PNG 색을 바꾸거나 수량을 늘리기 위한 색 변형을 만들지 않았습니다. 연결용 지형은 원본 RGB와 투명 마스크를 조합한 기술 파생물이며 새 수작업 에셋 수로 세지 않습니다.

## 검수 상태

- **이전 14맵의 시각 판정:** 사용자 불합격.
- **이번 마을 시각 판정:** 구도 수정 후보. 상용 품질 승인이나 사용자 승인은 없음.
- **기능:** 별첨 실제 JavaScript/Canvas 검사의 입력 해시와 결과를 확인합니다. 그래픽을 가짜 도형으로 대체하지 않았습니다.
- **실제 브라우저/사용자 기기 플레이:** 미검증. 로컬 Canvas 실행 결과와 구분합니다.
- **정식 게임 통합·main 병합:** 하지 않았습니다. 후보 저장이 정식 세이브에 자동 적용되지는 않습니다.

## 남은 품질 문제

원본 팩 사이의 윤곽선·채도·픽셀 밀도 차이가 일부 남아 있습니다. 강가의 반복 무늬, 건물별 고유 장식, 주민의 생활 행동, 밤 조명과 계절 표현은 출시 수준으로 마감한 상태가 아닙니다. 건물 다섯 채가 있다는 이유만으로 영업 가능한 실내 다섯 곳이 구현되었다고 판단하지 않습니다. 이번 후보는 공간의 용도가 이전보다 읽히는지, 실제 이동 시 화면이 충분히 풍성한지를 확인하는 단계입니다.

## 검토한 공식 화면

공식 스크린샷의 구도에 대한 자체 분석이며 개발사의 내부 제작 공정을 확인했다는 의미는 아닙니다.

- [Stardew Valley 공식 미디어](https://www.stardewvalley.net/media/): 집과 밭·울타리·출입로가 함께 생활 단위를 만드는 방식.
- [Fields of Mistria 공식 프레스킷](https://www.fieldsofmistria.com/presskit): 건물 앞 공간과 물가·정원이 화면의 중심과 배경을 나누는 방식.
- [Cainos Basic 공식 데모 화면](https://cainos.itch.io/pixel-art-top-down-basic): 동일 원본의 돌길 연결, 수목 겹침, 소품의 크기와 밀도.
- [Cainos Village 공식 예시](https://cainos.itch.io/pixel-art-top-down-village): 인접 건물과 마당의 관계만 참조. 이 별도 유료 팩을 구매하거나 사용하지 않았습니다.

## 파일과 취급

`Oakvalley-Rebuilt-Map.png`는 실제 후보 렌더러의 전체 지도, `Oakvalley-Play-View.png`는 실제 2배율 플레이 화면의 로컬 Canvas 출력입니다. `Oakvalley-Before-After.png`는 동일 축척 비교입니다. 브라우저 캡처나 원본 게임 통합 화면이라고 표시하지 않습니다.

이 패키지는 원본 제공자 본인의 개인 검수용입니다. 포함 PNG와 이미지가 내장된 HTML을 공개 저장소·CDN·공개 artifact에 배포하지 않습니다. 공개 후보에는 재현 코드, 메타데이터, 출처와 검증 기록만 남깁니다.
'''
(OUT/'README_KO.md').write_text(readme,encoding='utf8')
copy_reports=[SRC/'composition-report.json',SRC/'source-provenance.json',
              SRC/'qa/v2-focused-qa-report.json',SRC/'qa/preservation-report.json',
              SRC/'qa/shore-water-preservation.json',ROOT/'oakvalley_v2_assets/source-pixel-validation.json']
manifest={'candidateId':world['id'],'baseBundleSha256':json.loads((SRC/'source-provenance.json').read_text())['baseBundleSha256'],
          'bundleSha256':sha(SRC/'bundle.json'),'changedRegions':['oakvalley_village'],
          'previousWorldVisualStatus':'rejected_by_user','userApproval':'pending','commercialArtApproval':False,
          'actualBrowserVerified':False,'productionIntegration':False,
          'files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in OUT.iterdir() if p.is_file() and p.suffix in ['.html','.png','.md']},
          'qaReportSha256':sha(SRC/'qa/v2-focused-qa-report.json'),'embeddedScriptsMatchFrozenInputs':True}
(OUT/'delivery-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
with zipfile.ZipFile(OUT/'Oakvalley-Private-Review.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.suffix!='.zip':z.write(p,p.name)
    for p in copy_reports:z.write(p,'qa/'+p.name)
    for n in ['map.json','asset-registry.json']:
        z.write(SRC/n,'metadata/'+n)
print(json.dumps({'output':str(OUT),'files':{p.name:p.stat().st_size for p in OUT.iterdir() if p.is_file()},'bundleSha256':manifest['bundleSha256'],'htmlSha256':sha(html)},ensure_ascii=False))
