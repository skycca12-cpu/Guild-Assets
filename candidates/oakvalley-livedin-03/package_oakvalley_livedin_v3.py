"""Private delivery of the one-village/five-interior candidate; never public assets."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json,re,shutil,zipfile

ROOT=Path(__file__).resolve().parent;SRC=ROOT/'oakvalley_v3';OUT=ROOT/'oakvalley_v3_deliverables';OUT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
qa=json.loads((SRC/'qa/v3-focused-qa-report.json').read_text());assert qa['passed'] is True
for key,name in [('bundle','bundle.json')]+[(n,n)for n in ['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html','door-contract.json']]:
    assert qa['inputHashes'][key]==sha(SRC/name),'QA hash differs: '+name
world=json.loads((SRC/'bundle.json').read_text());t=(SRC/'index.template.html').read_text()
scripts={
 '/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+json.dumps(world,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';',
 '/*__SOURCE_QUEST_ENGINE__*/':(SRC/'source-quest-engine.js').read_text(),
 '/*__QUEST_BRIDGE__*/':(SRC/'quest-bridge.js').read_text(),
 '/*__WORLD_RUNTIME__*/':(SRC/'runtime.js').read_text(),
}
for marker,text in scripts.items():assert t.count(marker)==1;t=t.replace(marker,text)
assert re.findall(r'<script>(.*?)</script>',t,re.S)==list(scripts.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://',t)
html=OUT/'Oakvalley-Lived-In.html';html.write_text(t,encoding='utf8')

mapfile=SRC/'qa/v3-outside-map.png'
assert mapfile.is_file(),'Actual runtime whole-map export required'
shutil.copy2(mapfile,OUT/'Oakvalley-Lived-In-Map.png')
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';boldpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font=lambda size,bold=False:ImageFont.truetype(boldpath if bold else fontpath,size,index=1)
names=[('oakvalley_inn_interior','여관 · 식사 공간과 객실'),('oakvalley_shop_interior','상점 · 진열과 뒤쪽 살림'),
       ('oakvalley_workshop_interior','공방 · 작업과 휴식'),('oakvalley_home_west_interior','서쪽 집 · 부엌과 잠자리'),
       ('oakvalley_home_south_interior','남쪽 집 · 서가와 살림')]
atlas=Image.new('RGB',(1600,2160),'#202c24');d=ImageDraw.Draw(atlas)
d.text((28,18),'오크밸리 · 다섯 문 안쪽의 생활 공간',font=font(31,True),fill='#f1e7cc')
d.text((28,65),'원본 에셋으로 조립한 실내 · 후보 코드의 실제 Canvas 실행 화면',font=font(18),fill='#c2cdb3')
byfile={c['file']:c for c in qa['captures']}
for index,(rid,label) in enumerate(names):
    filename='v3-'+rid+'.png';capture=byfile[filename];im=Image.open(SRC/'qa'/filename).convert('RGB')
    cam=capture['camera'];bounds=capture.get('cameraBounds');scale=cam.get('zoom',2)
    if bounds:
        left=max(0,int((bounds['x']-cam['x'])*scale));top=max(0,int((bounds['y']-cam['y'])*scale))
        right=min(im.width,int((bounds['x']+bounds['w']-cam['x'])*scale));bottom=min(im.height,int((bounds['y']+bounds['h']-cam['y'])*scale))
        assert right>left and bottom>top
        im=im.crop((left,top,right,bottom))
    fit=min(750/im.width,600/im.height);im=im.resize((round(im.width*fit),round(im.height*fit)),Image.Resampling.NEAREST)
    x=(index%2)*800;y=110+(index//2)*680
    d.text((x+26,y),label,font=font(23,True),fill='#e3c38b')
    atlas.paste(im,(x+(800-im.width)//2,y+51+(600-im.height)//2))
    if index==3:shutil.copy2(SRC/'qa'/filename,OUT/'Oakvalley-Home-Play-View.png')
# The last panel makes the exterior/interior relation visible in the same review.
im=Image.open(SRC/'qa/v3-outside-inn.png').convert('RGB');im=im.resize((760,round(760*im.height/im.width)),Image.Resampling.NEAREST)
x,y=800,1470;d.text((x+26,y),'문을 열고 돌아오는 마을',font=font(23,True),fill='#e3c38b');atlas.paste(im,(x+20,y+110))
d.text((28,2107),'장식 살펴보기·문 출입·저장은 구현 / 가구 이용 애니메이션·정식 게임 통합·최종 승인은 별도',font=font(17),fill='#bfcbb1')
atlas.save(OUT/'Oakvalley-Five-Interiors.png')

comparison=Image.new('RGB',(1800,748),'#202c24');cd=ImageDraw.Draw(comparison)
for i,(label,p)in enumerate([('이전 V2',ROOT/'oakvalley_v2_deliverables/Oakvalley-Rebuilt-Map.png'),('V3 · 재질·색과 생활 공간 정리',OUT/'Oakvalley-Lived-In-Map.png')]):
    cd.text((i*900+24,18),label,font=font(25,True),fill='#ece3cb')
    im=Image.open(p).convert('RGB').resize((900,630),Image.Resampling.NEAREST);comparison.paste(im,(i*900,68))
cd.text((24,712),'동일한 맵 크기 · 환경만 별도 팔레트 재가공 · 캐릭터 원본 보존 · 사용자 승인 전 후보',font=font(17),fill='#c2cdb3')
comparison.save(OUT/'Oakvalley-Style-Before-After.png')

readme='''# 오크밸리 — 다섯 문 안쪽까지 이어지는 생활 공간

## 실행

`Oakvalley-Lived-In.html`을 PC에 내려받아 Chrome 또는 Edge에서 엽니다. 시작 버튼을 누르면 오크밸리에서 시작합니다. 원본 이미지와 실행 코드가 파일 안에 들어 있어 서버·설치·API 호출이 필요 없습니다.

- 방향키 / WASD: 걷기. Shift: 달리기. E: 문 열기·대화·살펴보기.
- 여관, 청록 지붕 상점, 작업장, 서쪽 집, 남쪽 집의 **실제 목재 문** 앞에서 E를 누릅니다. 상점의 중앙 파란 부분은 진열 창이며 문은 오른쪽입니다.
- 실내 아래쪽 출입문에서 E를 누르면 들어왔던 건물 앞마당으로 돌아옵니다.
- 실내 가구와 기존 주민에게 다가가 E로 살펴볼 수 있습니다.
- **저장**과 **진행 보관 파일**은 이 후보의 새 저장만 사용합니다. 실내에서 저장해도 같은 방에서 복원됩니다.
- **배치 편집**으로 외부 집을 옮긴 경우에도 해당 집의 문 위치를 따라 귀환합니다. 실내의 출구와 외곽 벽은 막다른 방이 되지 않도록 고정되어 있습니다.

## 실제 제작 범위

기존 외부 14지역 중 오크밸리 하나를 다듬고, 그 마을의 기존 다섯 건물에 별도 실내 다섯 곳을 연결했습니다. 여관은 공용 식사 자리와 객실, 상점은 진열 동선과 뒤쪽 살림/보관, 공방은 작업과 휴식, 두 집은 서로 다른 조리·취침·서가·식사 공간으로 구성합니다. 원래 마을의 토마스·레오를 원본 시트와 기존 인물 매핑 그대로 실내에 배치했습니다. 새 캐릭터 그림·걷기·가구 이용 모션을 제작한 것은 아닙니다.

외부 맵 크기는 90×63칸·논리16px 그대로입니다. 실내도 같은 데이터 컨테이너를 쓰지만 실제 방은 작은 영역으로 조성했고 방 바깥은 충돌로 막습니다. 실내 카메라는 해당 방의 크기에 맞춰 움직입니다.

## 스타일 마감

따뜻한 목재와 회벽, 잎 녹색, 청록 지붕과 차분한 물빛을 중심으로 환경의 재질별 색을 맞췄습니다. 원본 형상·픽셀 격자·투명도는 그대로 두고 별도 후보 PNG에만 RGB 변환을 적용했습니다. 단순 색 변형을 새 디자인 개수로 집계하지 않습니다. 원본 PNG, 기존 V2 실행본, 다른 15씬과 캐릭터 이미지 바이트는 보존했습니다.

사람이 쓰는 장소의 밀도를 높이기 위해 집 앞 장작·물단지·보관함, 여관 식사 공간, 상점 물품, 작업장 원재료와 도구, 작은 정원과 쉬는 자리를 정리했습니다. 통로를 소품으로 막거나 같은 목재를 겹쳐 계단처럼 보이게 하던 배치는 제거·이동했습니다.

## 현재 구현과 남은 범위

- 다섯 문 진입·같은 문으로 귀환, 실내 보행·벽/방 밖 충돌, 가구/주민 살펴보기, 새 저장 분리·복원은 별도 QA에 실제 실행 근거를 남깁니다.
- 침대에 눕기, 식탁에 앉아 식사하기, NPC의 하루 생활 일정, 모든 상점의 영업·거래는 이번에 새로 구현하지 않았습니다. 기존 도끼 판매와 원본 의뢰는 유지합니다.
- 기존 에디터 원격 MVP는 길드 실내 하나를 대상으로 하고, 사용자 프로젝트의 지역 카탈로그에는 새 다섯 실내 ID가 없습니다. 이 실행본의 문·카탈로그 확장은 **후보 규격**이며 정식 에디터에 이미 통합됐다고 표시하지 않습니다.
- 이번 긍정적인 V2 피드백은 후속 제작 방향으로 반영했습니다. V3의 최종 미술·사용자 승인과 정식 게임 통합은 별도입니다. 나머지 외부 지도들의 이전 시각 판정은 바꾸지 않습니다.
- 실제 PNG와 후보 JavaScript/Canvas를 로컬에서 실행한 검증이며 브라우저 UI/사용자 PC의 플레이 검수와 구분합니다.

## 파일

- `Oakvalley-Lived-In-Map.png`: 후보 런타임의 전체 오크밸리 지도.
- `Oakvalley-Five-Interiors.png`: 실제 실행 카메라에서 보이는 다섯 실내와 문 앞마당.
- `Oakvalley-Home-Play-View.png`: 서쪽 집의 실제 2배율 실행 화면.
- `Oakvalley-Style-Before-After.png`: 같은 축척의 이전 V2/새 V3 비교.

## 원본과 배포

사용자 제공 Cainos / Bluexel / Pixel Crawler 원본을 재사용했습니다. 새 구매·유료 API·외부 게임 이미지 픽셀 사용은 없습니다. 이 패키지는 원본 제공자의 개인 검수용이며 PNG·원본 ZIP·이미지 내장 HTML을 공개 저장소/CDN/artifact로 재배포하지 않습니다. 공개 후보에는 코드·메타데이터·해시·검증 근거만 남깁니다.
'''
(OUT/'README_KO.md').write_text(readme,encoding='utf8')
manifest={'candidateId':world['id'],'bundleSha256':sha(SRC/'bundle.json'),'changedExistingRegions':['oakvalley_village'],
 'newInteriors':[rid for rid,_ in names],'originalOtherRegionsPreserved':15,'originalEnvironmentSourcesModified':False,
 'candidateEnvironmentPaletteModified':True,'protectedCharactersModified':False,'newArtVariantCount':0,
 'officialEditorCompatibility':False,'productionIntegration':False,'actualBrowserVerified':False,'userApproval':'pending',
 'embeddedScriptsMatchFrozenInputs':True,'qaReportSha256':sha(SRC/'qa/v3-focused-qa-report.json'),
 'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)}for p in OUT.iterdir()if p.is_file()and p.suffix in ['.html','.png','.md']}}
(OUT/'delivery-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
with zipfile.ZipFile(OUT/'Oakvalley-Lived-In-Private.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for p in sorted(OUT.iterdir()):
        if p.is_file()and p.suffix!='.zip':z.write(p,p.name)
    for p in sorted((SRC/'qa').glob('*.json')):z.write(p,'qa/'+p.name)
    for rid in ['oakvalley_village']+[rid for rid,_ in names]:
        rr=world['regions'][rid]
        for key in ['document','assets','interactions','terrainDraws','collisionZones','portalBindings']:
            z.writestr('maps/'+rid+'/'+key+'.json',json.dumps(rr.get(key),ensure_ascii=False,indent=2))
    for p in [SRC/'source-provenance.json',SRC/'composition-report.json',SRC/'door-contract.json',ROOT/'oakvalley_v3_interiors/source-receipt.json',ROOT/'oakvalley_v3_interiors/source-pixel-validation.json']:
        z.write(p,'metadata/'+p.parent.name+'-'+p.name)
print(json.dumps({'output':str(OUT),'htmlSha256':sha(html),'bundleSha256':manifest['bundleSha256'],'files':{p.name:p.stat().st_size for p in OUT.iterdir()if p.is_file()}},ensure_ascii=False))
