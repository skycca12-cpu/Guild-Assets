"""Private delivery; all game pixels stay in owner-only files, never public Git."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json,re,shutil,zipfile

ROOT=Path(__file__).resolve().parent;SRC=ROOT/'oakvalley_v4';OUT=ROOT/'oakvalley_v4_deliverables';OUT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
qa=json.loads((SRC/'qa/v4-focused-qa-report.json').read_text());assert qa['passed']
for key,name in [('bundle','bundle.json')]+[(n,n)for n in ['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html','door-contract.json','qa/verify_coherence.cjs']]:
    assert qa['inputHashes'][key]==sha(SRC/name),'QA input changed: '+name
world=json.loads((SRC/'bundle.json').read_text());t=(SRC/'index.template.html').read_text()
blocks={'/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+json.dumps(world,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';',
        '/*__SOURCE_QUEST_ENGINE__*/':(SRC/'source-quest-engine.js').read_text(),
        '/*__QUEST_BRIDGE__*/':(SRC/'quest-bridge.js').read_text(),
        '/*__WORLD_RUNTIME__*/':(SRC/'runtime.js').read_text()}
for marker,text in blocks.items():assert t.count(marker)==1;t=t.replace(marker,text)
assert re.findall(r'<script>(.*?)</script>',t,re.S)==list(blocks.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://',t)
html=OUT/'Oakvalley-Medieval-Quarter-Rooms.html';html.write_text(t,encoding='utf8')
shutil.copy2(SRC/'qa/v4-outside-map.png',OUT/'Oakvalley-Medieval-Map.png')
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font=lambda n,b=False:ImageFont.truetype(bold if b else fontpath,n,index=1)
byfile={c['file']:c for c in qa['captures']}
def actual_room(rid):
    fn='v4-'+rid+'.png';c=byfile[fn];im=Image.open(SRC/'qa'/fn).convert('RGB');cam=c['camera'];bounds=c['cameraBounds'];zoom=cam['zoom']
    assert zoom==2 and c['roomFullyInView']
    return im.crop(tuple(round(v) for v in ((bounds['x']-cam['x'])*zoom,(bounds['y']-cam['y'])*zoom,
           (bounds['x']+bounds['w']-cam['x'])*zoom,(bounds['y']+bounds['h']-cam['y'])*zoom)))
names=[('oakvalley_home_west_interior','밭가 주택 · 화덕과 잠자리'),('oakvalley_home_south_interior','골목 주택 · 서가와 살림'),
       ('oakvalley_inn_interior','여관 · 식사 자리와 객실'),('oakvalley_shop_interior','상점 · 진열과 보관'),('oakvalley_workshop_interior','공방 · 작업과 휴식')]
atlas=Image.new('RGB',(1560,1330),'#20251e');d=ImageDraw.Draw(atlas)
d.text((24,18),'오크밸리 · 작고 밀도 있는 중세 생활 공간',font=font(28,True),fill='#eddcc1')
d.text((24,63),'모든 방 같은 2배율 · 가구 크기 유지 · 실제 후보 Canvas 실행 화면',font=font(17),fill='#bac6ab')
for i,(rid,label) in enumerate(names):
    im=actual_room(rid);x=(i%3)*520;y=110+(i//3)*600
    assert im.width<=500 and im.height<=550,(rid,im.size)
    d.text((x+20,y),label,font=font(20,True),fill='#dfc58d');atlas.paste(im,(x+(520-im.width)//2,y+42))
    im.save(OUT/(rid+'-room.png'))
d.text((1060,806),'실내 바닥 면적은 모두 이전의 25%',font=font(19,True),fill='#dfc58d')
for i,line in enumerate(['주택: 20×16 → 10×8칸','상점·공방: 24×18 → 12×9칸','여관: 28×22 → 14×11칸','문 출입·보행·가구 살펴보기·저장 검증','앉기·취침·NPC 생활 일정은 미구현']):
    d.text((1060,855+i*38),line,font=font(17),fill='#bec8b3')
d.text((24,1280),'원본 재료를 선택해 조립한 미승인 후보 · 정식 게임 통합 및 사용자 시각 승인 전',font=font(17),fill='#bac6ab')
atlas.save(OUT/'Oakvalley-Five-Compact-Interiors.png')

old=Image.open(ROOT/'oakvalley_v3/oakvalley_home_west_interior-styled-room.png').convert('RGB');new=actual_room('oakvalley_home_west_interior')
comparison=Image.new('RGB',(1096,798),'#20251e');d=ImageDraw.Draw(comparison)
d.text((20,16),'이전 · 20 × 16칸',font=font(24,True),fill='#dfd1ad');d.text((716,16),'수정 · 10 × 8칸',font=font(24,True),fill='#efd9ad')
d.text((20,52),'동일한 가구·캐릭터 배율',font=font(17),fill='#b8c2ad');d.text((716,52),'바닥 면적 25% · 중세 재료',font=font(17),fill='#b8c2ad')
comparison.paste(old,(12,90));comparison.paste(new,(720,90))
for i,line in enumerate(['벽돌 화덕 · 목재 선반 · 물통','작은 식탁과 잠자리','새 방은 실제 후보 실행 캡처','사용자 시각 승인 전']):
    d.text((716,556+i*38),line,font=font(18),fill='#dfd1ad')
comparison.save(OUT/'Oakvalley-Quarter-Room-Comparison.png')

im=Image.open(OUT/'Oakvalley-Medieval-Map.png').convert('RGB')
im.crop((400,208,864,632)).resize((928,848),Image.Resampling.NEAREST).save(OUT/'Oakvalley-Medieval-Frontage.png')
shutil.copy2(ROOT/'oakvalley_v4_assets/previews/coherent-buildings-contact.png',OUT/'Oakvalley-Medieval-Buildings.png')

readme='''# 오크밸리 — 작은 집과 중세 골목 V4

## 이번 수정

사용자의 실내 크기·가구 배치·색감·타일 연결·시대감 피드백을 반영한 별도 후보입니다. 원본 PNG 에셋과 실제 맵 데이터를 조립했습니다. 그림 생성으로 만든 완성 장면이 아닙니다.

- 주택 두 채: 바닥 20×16칸에서 10×8칸으로, 면적 25%.
- 상점·공방: 24×18칸에서 12×9칸으로, 면적 25%.
- 여관: 28×22칸에서 14×11칸으로, 면적 25%.
- 가구·주민의 크기는 유지했습니다. 침상·선반은 벽 쪽, 식탁·의자는 한 자리, 작업 도구는 작업대 주변에 배치했습니다.
- 금속 솥 스토브·싱크·큰 조리대처럼 현대적으로 읽히는 선택을 바꾸고 원본 벽돌 화덕·목재 가구·용기를 사용했습니다. 역사 고증 판정이 아니라 이 게임의 중세 분위기에 대한 미술 선택입니다.
- 외부 건물 다섯 채는 원본 A04 목재·회벽·벽돌 재료와 덧문·격자창을 선택했습니다. 이전 청록 지붕과 큰 전면 유리, 줄무늬 차양을 대체했습니다.
- 지면은 밝고 어두운 변형을 칸마다 섞지 않습니다. 같은 명도의 원본 타일을 연속해서 깔고 길 가장자리·곡선에 연결 마스크를 적용했습니다. 원본 A04 물과 해안도 16px 기준으로 연결합니다.
- 넓고 비어 있던 포장은 좁은 상업 가로와 작은 우물 광장으로 줄이고, 그 사이 녹지와 집 앞 생활 마당을 구분했습니다.

## 열기

`Oakvalley-Medieval-Quarter-Rooms.html`을 내려받아 PC 브라우저로 엽니다. 실행 코드·맵·PNG가 파일에 포함되어 외부 서버나 유료 API가 필요 없습니다.

방향키/WASD로 이동, E로 문 출입·대화·살펴보기, Shift로 달리기, J로 의뢰를 확인합니다. 다섯 건물의 목재 문 앞에서 E를 누르면 들어갈 수 있고, 실내 아래쪽 문에서 나옵니다. 저장은 V4 전용 저장 키만 사용합니다.

앞선 사용자 장애는 **다운로드 링크 자체 접근 불가**였습니다. HTML 실행 오류로 확인된 것이 아닙니다. 새 파일은 별도 파일 링크로 전달하며 사용자 PC에서 다운로드·실행 성공 여부는 아직 확인되지 않았습니다. 이미지 파일만으로 전체 지도와 다섯 실내를 먼저 확인할 수 있습니다.

## 실제 확인 범위

QA JSON에 고정된 PNG·JavaScript를 실제 Canvas 호스트에서 실행했습니다. 외부 이동·4개 출구 왕복·다리 양방향 통행·5개 문 출입과 가구 접근·실내 충돌·저장 복원·집 이동 후 귀환을 검사합니다. 이는 로컬 후보 코드 실행 근거이며 실제 Chrome/사용자 PC UI 검수와 구분합니다. 실제 브라우저 바이너리 확보가 막혀 그 범위는 미검증입니다.

다섯 새 실내는 정식 에디터가 아직 지원한다고 확인되지 않은 후보 확장입니다. main 병합·정식 게임 적용·상용 품질 확정·사용자 시각 승인은 하지 않았습니다. 가구는 살펴보기 중심이며 앉기·취침·NPC 생활 일정은 이번에 구현하지 않았습니다.

마을의 안내판·우물·일부 울타리는 기능과 동선을 보존하며 기존 원본을 재사용합니다. 새 짙은 목재 계열과의 세부 재질 차이는 남은 미술 검수 항목입니다. 마을 경관 나무·장식 전체에 자원 정리 기능을 넣지 않았습니다. 기존 길드 부지 정리와 마을 경관·이야기 장애물은 별도입니다.

## 보호와 참고

다른 기존 15씬, 원본 프로젝트 1,804파일, 기존 캐릭터 PNG, 이전 후보와 정상 저장은 보존합니다. 기존 의뢰·보상·아이템·경제 데이터를 바꾸지 않았습니다.

Stardew Valley의 실제 마을·Willow Lane 집·Saloon 화면에서 참고한 것은 동선 위계와 생활 공간의 관계입니다. 원본 게임 스크린샷 픽셀을 이 후보에 사용하지 않았습니다. 가구와 건축 재료는 우리 게임의 중세 분위기에 맞춰 사용자 제공 에셋에서 선택했습니다.

이 파일은 원본 제공자의 개인 검수용입니다. 원본·가공 PNG·이미지 내장 HTML/ZIP을 공개 GitHub/CDN/artifact로 배포하지 않습니다. 공개 후보에는 코드·메타데이터·해시·검증만 등록합니다. 새 구매·유료 API·Google 신규 작업은 없습니다.
'''
(OUT/'README_KO.md').write_text(readme,encoding='utf8')
manifest={'candidateId':world['id'],'bundleSha256':sha(SRC/'bundle.json'),'qaReportSha256':sha(SRC/'qa/v4-focused-qa-report.json'),
 'changedExistingRegions':['oakvalley_village']+[rid for rid,_ in names],'otherOriginalScenesPreserved':15,
 'roomAreaRatio':0.25,'furnitureScaleChanged':False,'sourcePngFilesOverwritten':False,'newOriginalArtCount':0,
 'externalReferencePixelsUsed':False,'publicPixelUpload':False,'officialEditorCompatibility':False,'productionIntegration':False,
 'actualBrowserVerified':False,'downloadLinkAccessOnUserDevice':'unconfirmed','userVisualApproval':'pending',
 'embeddedScriptsMatchFrozenInputs':True,'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in OUT.iterdir() if p.is_file() and p.suffix in ['.png','.html','.md']}}
(OUT/'delivery-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
with zipfile.ZipFile(OUT/'Oakvalley-Medieval-Private.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    z.write(SRC/'bundle.json','candidate/bundle.json')
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.suffix in ['.png','.html','.md','.json']:z.write(p,p.name)
    for p in sorted((SRC/'qa').glob('*.json')):z.write(p,'qa/'+p.name)
    for rid in ['oakvalley_village']+[rid for rid,_ in names]:
        rr=world['regions'][rid]
        for key in ['document','assets','interactions','terrainDraws','collisionZones','portalBindings','cameraBounds']:
            z.writestr('maps/'+rid+'/'+key+'.json',json.dumps(rr.get(key),ensure_ascii=False,indent=2))
    for folder,sub in [(ROOT/'oakvalley_v4_assets/png','png/buildings'),(ROOT/'oakvalley_v4_interiors/sprites','png/interiors'),(SRC/'selected-private','png/environment')]:
        for p in sorted(folder.glob('*.png')):z.write(p,sub+'/'+p.name)
    for p in [SRC/'source-provenance.json',SRC/'selected-asset-registry.json',SRC/'door-contract.json',ROOT/'oakvalley_v4_interiors/interior-manifest.json',ROOT/'oakvalley_v4_interiors/source-pixel-validation.json',ROOT/'oakvalley_v4_assets/freeze-receipt.json']:
        z.write(p,'metadata/'+p.parent.name+'-'+p.name)
print(json.dumps({'output':str(OUT),'htmlSha256':sha(html),'bundleSha256':manifest['bundleSha256'],'files':{p.name:p.stat().st_size for p in OUT.iterdir() if p.is_file()}},ensure_ascii=False))
