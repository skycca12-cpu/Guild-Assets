"""Package only the exact V7 candidate that passed the bounded runtime checks."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse, hashlib, json, re, shutil, zipfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
args=p.parse_args();ROOT=args.root.resolve();SRC=ROOT/'oakvalley_v7';OUT=ROOT/'oakvalley_v7_deliverables'
OUT.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
bundle_hash=sha(SRC/'bundle.json');world=read(SRC/'bundle.json')
qa=read(SRC/'qa/v7-focused-qa-report.json');capture=read(SRC/'qa/v7-render-receipt.json')
visual=read(SRC/'qa/independent-visual-review.json')
preservation=read(SRC/'qa/original-preservation-report.json');repro=read(SRC/'qa/reproduction-report.json')
assert qa['passed'] and preservation['passed'] and repro['passed']
assert qa['inputHashes']['bundle']==capture['bundleSha256']==visual['bundleSha256']==bundle_hash
assert visual['userApproval']=='pending' and visual['reviewStatus']=='ready_for_user_review_limited_scope'
for f in ['runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html']:
    assert sha(SRC/f)==qa['inputHashes'][f]==capture['sourceScripts'][f]
assert sha(SRC/'door-contract.json')==qa['inputHashes']['doorContract']
verified_captures={c['file']:c for c in capture['captures']}
def actual_capture(file):
    f=SRC/'qa'/file;assert sha(f)==verified_captures[file]['sha256'];return Image.open(f).convert('RGB')
full=actual_capture('v7-full-map.png')
shutil.copy2(SRC/'qa/v7-full-map.png',OUT/'Oakvalley-V7-Map.png')
before_map=ROOT/'oakvalley_v6/qa/v6-farms-full-map.png'
assert sha(before_map)=='9c00fae8555361c52a19db1fc215c4541dd2def8cd1f2336ee479a9a24100804'
before=Image.open(before_map).convert('RGB')
template=(SRC/'index.template.html').read_text()
scripts={'/*__WORLD_BUNDLE__*/':'window.WORLD_BUNDLE='+json.dumps(world,ensure_ascii=False,separators=(',',':')).replace('</',r'<\/')+';',
 '/*__SOURCE_QUEST_ENGINE__*/':(SRC/'source-quest-engine.js').read_text(),
 '/*__QUEST_BRIDGE__*/':(SRC/'quest-bridge.js').read_text(),'/*__WORLD_RUNTIME__*/':(SRC/'runtime.js').read_text()}
for marker,code in scripts.items():assert template.count(marker)==1;template=template.replace(marker,code)
assert re.findall(r'<script>(.*?)</script>',template,re.S)==list(scripts.values())
assert not re.search(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://',template)
html=OUT/'Oakvalley-V7-Play.html';html.write_text(template,encoding='utf8')

def font(size):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size,index=1)
comparisons=[]
def panel_pair(file,left,right,labels,scale=2,footnote='동일 위치·동일 배율 · 실제 후보 맵 코드와 PNG로 렌더'):
    assert left.size==right.size
    w,h=left.width*scale,left.height*scale;gap=16;mx=16;top=52;bottom=38
    canvas=Image.new('RGB',(w*2+mx*2+gap,h+top+bottom),'#242a20');d=ImageDraw.Draw(canvas)
    for im,x,label in [(left,mx,labels[0]),(right,mx+w+gap,labels[1])]:
        d.text((x,12),label,font=font(20),fill='#eadfc8')
        canvas.paste(im.resize((w,h),Image.Resampling.NEAREST),(x,top))
    d.text((mx,h+top+9),footnote,font=font(14),fill='#c1c9b9');canvas.save(OUT/file)
    return {'file':file,'integerScale':scale,'gamePixelsRepainted':False,'labelsOutsideGameFrame':True}

for filename,rect,labels in [
 ('Oakvalley-V7-Bridge-Before-After.png',(1104,272,1328,416),('이전 · 얇은 상판과 난간','수정 · 석축, 통수 아치, 물 접점')),
 ('Oakvalley-V7-Yard-Before-After.png',(208,432,464,656),('이전 · 집 옆의 꽃 장식','수정 · 낮은 풀밭과 수풀 무리'))]:
    entry=panel_pair(filename,before.crop(rect),full.crop(rect),labels)
    entry.update({'beforeSourceSha256':sha(before_map),'afterSourceSha256':sha(SRC/'qa/v7-full-map.png'),'cropRect':list(rect)})
    comparisons.append(entry)

old_receipt=read(ROOT/'v7_interiors_research/before/interiors-runtime-inspection.json')
assert old_receipt['bundleSha256']=='0ca3228009b364f6691057cf0fbfb4d4037ba91af6e56f35009bc3e28f7decac'
def room_image(rid):
    im=actual_capture('v7-'+rid+'-full-map.png');b=world['regions'][rid]['cameraBounds']
    return im.crop((b['x'],b['y'],b['x']+b['w'],b['y']+b['h']))
rid='oakvalley_inn_interior';old=next(x for x in old_receipt['rooms'] if x['regionId']==rid)
old_path=ROOT/'v7_interiors_research/before'/old['capture']['file'];assert sha(old_path)==old['capture']['sha256']
b=old['capture']['crop'];left=Image.open(old_path).convert('RGB').resize((b['w'],b['h']),Image.Resampling.NEAREST)
entry=panel_pair('Oakvalley-V7-Inn-Before-After.png',left,room_image(rid),('이전 · 화로·격자 칸·독립 문짝','수정 · 가구 용도·동선·열린 입구'))
entry.update({'beforeSourceSha256':sha(old_path),'afterSourceSha256':sha(SRC/'qa'/('v7-'+rid+'-full-map.png')),'regionId':rid});comparisons.append(entry)
panel_pair('Oakvalley-V7-Homes.png',room_image('oakvalley_home_west_interior'),room_image('oakvalley_home_south_interior'),
 ('서쪽 집 · 침대, 수납, 식사 자리','남쪽 집 · 침대, 수납, 독서 자리'),
 footnote='두 가정집의 실제 수정 화면 · 아래쪽 열린 입구에서 E로 출입')

room_names=[('oakvalley_inn_interior','여관 · 잠자리와 접수'),('oakvalley_shop_interior','상점 · 진열과 생활'),
 ('oakvalley_workshop_interior','공방 · 제작 설비와 장부'),('oakvalley_home_west_interior','서쪽 집 · 식사와 휴식'),
 ('oakvalley_home_south_interior','남쪽 집 · 독서와 휴식')]
cw,ch=512,610;gallery=Image.new('RGB',(cw*3,ch*2),'#242a20');d=ImageDraw.Draw(gallery)
for i,(rid,label) in enumerate(room_names):
    im=room_image(rid);x=(i%3)*cw;y=(i//3)*ch;d.text((x+16,y+16),label,font=font(22),fill='#eadfc8')
    im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST);gallery.paste(im,(x+(cw-im.width)//2,y+58))
d.text((cw*2+24,ch+70),'실내 다섯 곳 · 실제 맵 화면',font=font(24),fill='#eadfc8')
for n,line in enumerate(['문짝을 덜어낸 하단 출입구','용도에 맞게 모은 가구','가정집과 여관의 산업 화로 제거','기존의 작은 방 크기 유지','별도 후보 · 사용자 승인 대기']):
    d.text((cw*2+24,ch+130+n*44),line,font=font(19),fill='#c1c9b9')
gallery.save(OUT/'Oakvalley-V7-Interiors.png')

readme='''# 오크밸리 V7 — 실내 용도와 동선, 마당, 돌다리

실제 기존 PNG를 사용해 별도 후보의 맵 데이터를 수정했습니다. AI로 새 참고 그림을 생성한 결과가 아닙니다.

## 실내

여관과 두 가정집에서 공방용 벽돌 화로 세 개를 제거했습니다. 침대를 둘러싸던 큰 매트와 여관의 사각 테두리, 상점의 어색한 L자 내부 테두리를 정리했습니다. 잠자리·수납·식사·독서·접수·작업 공간을 각 방의 쓰임에 맞춰 모았으며, 식탁과 의자는 기존 PNG가 지원하는 방향으로 정렬했습니다. 공방의 화로와 제작 설비는 그 용도에 맞게 남겼습니다.

다섯 실내의 별도 문짝과 그 문짝에 종속됐던 바인딩을 제거했습니다. 원래의 하단 벽 틈과 바닥 문턱이 열린 입구가 됩니다. 밖에서는 건물 문 앞에서 E, 안에서는 아래쪽 열린 입구에서 E를 눌러 드나듭니다. 출입 포털과 외부 복귀 좌표는 보존했습니다. 집과 실내는 기존 작은 크기를 유지했습니다.

## 마당과 돌다리

집 옆과 뒤에 같은 A04 원본의 어두운 잔디 바닥을 연결하고 낮은 수풀·풀잎·짧은 울타리를 배치했습니다. 원본 잔디의 가장자리 알파를 연결에 맞춰 조정했으며 RGB를 재색칠한 잔디 변형은 아닙니다. 반복된 보라색 지면 꽃 띠는 줄이고 화분은 작은 장식으로 유지했습니다. 실제 길 픽셀, 문 앞 접근 구간, 밭과 기존 쉼터를 배치 제외 영역으로 사용했습니다.

돌다리는 실제 A01 석축과 통수 아치 부품으로 전면을 구성했습니다. 초안의 아치 두 개는 한쪽이 강둑 위에 걸려 탈락시켰고, 실제 좁은 물길에 맞는 아치 한 개를 사용했습니다. 전면의 그리기 순서를 캐릭터 발 위치와 맞추고 원본 구조의 실루엣으로 만든 접점 그림자를 실제 물 위에만 적용했습니다. 이 그림자의 색·불투명도는 명시된 기술적 조정입니다. 기존 다리 바닥 30칸과 난간 충돌은 유지했습니다. 다리 아래를 따로 걷는 기능은 추가하지 않았습니다.

## 실행

`Oakvalley-V7-Play.html`을 PC로 내려받아 브라우저에서 엽니다. 지도·PNG·코드가 한 파일에 포함되어 별도 서버와 API가 필요하지 않습니다. WASD/방향키로 이동, E로 대화·살펴보기·출입, Shift로 달리기, J로 의뢰·가방을 엽니다. 상단 전체 보기와 사진 버튼으로 전체 지도를 확인할 수 있습니다. V7의 별도 저장을 사용합니다.

PNG 비교와 실내 모음은 같은 실제 맵 코드로 렌더한 화면입니다. 게임 화면 위에 수정사항을 그려 넣지 않았습니다. 이전 다운로드 링크 문제에 대비해 이미지만으로도 실내와 외부를 검수할 수 있게 포함했습니다.

## 검증과 남은 상태

실제 JavaScript와 PNG를 Canvas 실행 호스트에서 실행해 기존 여섯 통행 구간, 다리 동서 이동과 난간 충돌, 전면 가림, 다섯 실내 출입과 가구 접근, 저장 복원을 확인했습니다. 선언된 변경 영역 밖 픽셀·충돌 보존을 따로 검사했습니다. 기존 작물 39개, 캐릭터 PNG·원본 퀘스트와 다른 15개 구역을 보존했습니다. 원본 프로젝트 1,804개 파일과 이전 후보 파일도 읽기 전용 해시 검사로 확인했습니다.

이 검증은 실제 Chrome 창이나 사용자 PC 플레이 검증을 의미하지 않습니다. 정식 에디터의 다리·실내 확장 계약 가져오기와 정식 게임 통합, 사용자 시각 승인은 아직 완료하지 않았습니다. 앉기·수면·농사 성장 등 새로운 생활 시뮬레이션은 이번 배치 수정에 포함하지 않았습니다. 새 원화 제작 수는 0이며 기존 원본의 조립·연결·배치 작업입니다.

## 검수할 부분

실내에서 가구가 각 용도에 맞는지, 식탁의 의자가 자연스러운지, 하단 입구가 떠 있는 문처럼 보이지 않는지 확인해 주세요. 집 옆 풀밭·수풀·울타리가 길을 침범하지 않는지, 다리의 석축과 아치가 물길에 붙어 보이는지도 같은 실행본에서 볼 수 있습니다.

## 포함 파일

HTML은 독립 실행 후보, PNG는 실제 지도·실내·전후 비교입니다. ZIP의 candidate에는 실제 데이터와 실행 코드, png에는 이번 연결 어댑터 PNG, metadata와 qa에는 논리 크기·피벗·높이·충돌·정렬·연결·출처와 검증 기록이 들어 있습니다.

이미지 또는 파생 이미지를 포함한 자료는 원본 제공자의 비공개 검수용입니다. 공개 GitHub에는 코드·텍스트 메타데이터·해시만 등록합니다. 원본 이미지, 정상 main, 정식 세이브와 기존 승인 캐릭터는 덮어쓰지 않습니다.
'''
(OUT/'README_KO.md').write_text(readme,encoding='utf8')
status={'candidateId':world['id'],'bundleSha256':bundle_hash,'visualReview':'ready_for_user_review_limited_scope',
 'functionality':'focused_real_js_png_canvas_checks_passed','userApproval':'pending','browserVerified':False,
 'officialEditorCompatibility':'provisional_extension','productionIntegration':False,'newOriginalArtCount':0,
 'preservedOtherRegions':15,'preservedCropCount':39,'nativeArchCount':1,'removedInteriorDoorSprites':5,
 'removedResidentialIndustrialFurnaces':3,'newLifestyleSimulation':False,
 'evidence':{f:sha(SRC/'qa'/f) for f in ['v7-focused-qa-report.json','v7-render-receipt.json','independent-visual-review.json','original-preservation-report.json','reproduction-report.json']}}
write(SRC/'candidate-status.json',status)
manifest={**status,'selfContainedHtml':True,'embeddedRuntimeMatchesTestedRuntime':True,'comparisons':comparisons,
 'publicPixelUpload':False,'downloadOnUserDevice':'not_yet_confirmed',
 'files':{f.name:{'sha256':sha(f),'bytes':f.stat().st_size} for f in sorted(OUT.iterdir()) if f.suffix in ['.png','.html','.md']}}
write(OUT/'delivery-manifest.json',manifest)
zip_path=OUT/'Oakvalley-V7-Private.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in sorted(OUT.iterdir()):
        if f.suffix in ['.png','.html','.md'] or f.name=='delivery-manifest.json':z.write(f,f.name)
    for name in ['bundle.json','runtime.js','quest-bridge.js','source-quest-engine.js','index.template.html','door-contract.json']:z.write(SRC/name,'candidate/'+name)
    for folder in ['bridge-private','yards-private']:
        for f in sorted((SRC/folder).glob('*.png')):z.write(f,'png/'+folder+'/'+f.name)
    for name in ['layout-change-manifest.json','bridge-assembly-manifest.json','yards-change-manifest.json','interiors-manifest.json','candidate-status.json']:z.write(SRC/name,'metadata/'+name)
    for f in sorted((SRC/'qa').glob('*.json')):z.write(f,'qa/'+f.name)
    for f in sorted((SRC/'qa').glob('*camera*.png')):z.write(f,'qa/'+f.name)
with zipfile.ZipFile(zip_path) as z:
    assert z.read('candidate/bundle.json')==(SRC/'bundle.json').read_bytes()
    assert z.read(html.name)==html.read_bytes()
    assert not any(n.lower().endswith('.zip') for n in z.namelist())
validation={'passed':True,'candidateId':world['id'],'bundleSha256':bundle_hash,'htmlSha256':sha(html),
 'zipSha256':sha(zip_path),'htmlBytes':html.stat().st_size,'zipBytes':zip_path.stat().st_size,
 'actualBrowserVerified':False,'sourcePixelsPubliclyUploaded':False,'userApproval':'pending'}
write(OUT/'package-validation.json',validation)
print(json.dumps(validation,ensure_ascii=False))
