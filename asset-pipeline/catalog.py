import json
from dialogue_catalog import expand_catalog, portrait_background_rows
from expansion_catalog import apply_expansion
from pathlib import Path

root = Path(__file__).parent / 'production'
rows = []
directions = [('down','정면'),('left','좌측'),('up','후면'),('right','우측')]
outcomes = {'elena': '엘레나','sophia':'소피아','bram':'브람','belpina':'벨피나','kyle':'카일','player':'주인공'}
missing = '기존 원화 또는 게임 데이터 확인 필요'
def add(group, key, title, count=1, kind='sprite', dimensions=None, hold=None, interaction=False, **attributes):
    row=dict(id=key,category=group,title=title,frames=count,kind=kind,interaction=interaction,**attributes)
    if dimensions: row['size']=dimensions
    if hold: row['hold']=hold
    rows.append(row)

def split(value):
    return value.split('|')

def add_set(group,prefix,names,**attributes):
    for n,title in enumerate(split(names),1):
        add(group,f'{prefix}-{n:02}',title,**attributes)

for person,name in outcomes.items():
    for direct,ko in directions:
        add('주요 등장인물',f'{person}-static-{direct}',f'{name} {ko} 정지',dimensions=[96,96],
            character=person,direction=direct,action='static',hold=None if person=='elena' else missing)
        for action,label,count in [('idle','대기',4),('walk','걷기',6)]:
            add('공통 생활 애니메이션',f'{person}-{action}-{direct}',f'{name} {ko} {label}',count,'animation',[96,96],
                None if person=='elena' else missing,character=person,direction=direct,action=action)
    feelings='기본|기쁨|놀람|당황|고민|분노|웃음|슬픔|윙크'
    add_set('초상화',f'{person}-portrait',feelings,kind='portrait',dimensions=[512,512],hold=None if person=='elena' else '초상화 원화 확인 필요',character=person)
    for action,label,n in [('sit','앉기',4),('seated','착석 유지',4),('stand','일어서기',4),('eat','식사',6),('drink','음주',6),
                           ('read','독서',4),('sleep','수면',4),('wake','기상',4),('carry','운반',4),('deliver','물건 전달',4),
                           ('talk','대화 및 손짓',4),('clean','청소 및 정리',4)]:
        add('공통 생활 애니메이션',f'{person}-{action}',f'{name} {label}',n,'animation',[96,96],
            None if person=='elena' or (person=='kyle' and action in ('sit','seated','stand','eat','drink')) else missing,character=person,action=action,
            **({'direction':'left'} if person=='elena' or (person=='sophia' and action in ('sit','seated','stand','eat','drink','read','sleep','wake','carry','deliver')) or (person=='kyle' and action in ('sit','seated','stand','eat','drink')) else {}))
    add('공통 생활 애니메이션',f'{person}-run-review',f'{name} 달리기 적용 확인',None,'review',hold='실제 게임에서 사용 여부 확인 필요')
for i in range(1,11):
    for mood,title in enumerate(split(feelings),1):
        add('초상화',f'secretary-{i:02}-portrait-{mood:02}',f'비서 후보 {i} {title}',kind='portrait',dimensions=[512,512],hold='비서 명단 및 주요 직원 중복 확인 필요')
for char in ['elena','sophia','belpina']:
    reception_actions = ('ledger','quill','quest','reward','checkin','tidy','explain')
    reception_titles = split('장부 작성|깃펜 필기|의뢰서 전달|보상 전달|접수 업무|청소 및 정리|모험가와 대화')
    for index,(title,action) in enumerate(zip(reception_titles,reception_actions),1):
        details = {'action':f'reception-{action}','direction':'down'} if char=='sophia' else {}
        add('역할별 전용 애니메이션',f'{char}-reception-{index:02}',title,4,'animation',[96,96],
            None if char in ('elena','sophia') else missing,character=char,**details)
for char in ['cook','player']:
    add_set('역할별 전용 애니메이션',char+'-cooking','조리대 요리|프라이팬 사용|국자 젓기|접시 운반|음식 전달|배식 및 서빙',count=4,kind='animation',dimensions=[96,96],character=char,hold=missing)
add_set('역할별 전용 애니메이션','player-work','괭이질|씨앗 심기|물주기|작물 수확|낚싯대 투척|낚시 대기|물고기 낚아올리기|가축 먹이주기|가축 쓰다듬기|착유|생산물 수확|비밀 책장 열기|집무실 장부 결재',count=4,kind='animation',dimensions=[96,96],character='player',hold=missing)
for noun,prefix,total,specific in [
    ('모험가','adventurer',10,'의뢰 게시판 열람|서재 독서|무기 정비|방어구 정비|직업별 공격|마법 시전|방어|피격|부상|보물상자 열기'),
    ('몬스터','monster',17,'던전 출근|교대|종족별 공격|방어|죽은 척|다시 일어나기|오락기|카드게임|목욕|흡연|휴식|파업 시위')]:
    group=f'{noun} {total}종' if prefix=='monster' else '모험가 10직업'
    for i in range(1,total+1):
        char=f'{prefix}-{i:02}'
        for direct,ko in directions:
            for action,label,n in [('static','정지',1),('idle','대기',4),('walk','걷기',6)]:
                add(group,f'{char}-{action}-{direct}',f'{noun} {i} {ko} {label}',n,'sprite' if n==1 else 'animation',[96,96],missing,character=char,direction=direct,action=action)
        add('초상화',f'{char}-portrait',f'{noun} {i} 기본 초상화',kind='portrait',dimensions=[512,512],hold=missing,character=char)
        add_set(group,char+'-action',specific,count=4,kind='animation',dimensions=[96,96],character=char,hold='직업·종족별 적용 여부와 '+missing)
        for state,n in [('앉기',4),('착석 유지',4),('일어서기',4),('식사',6),('음주',6),('독서',4),('수면',4),('기상',4),('대화',4),('운반',4),('물건 전달',4),('쓰러지기',6),('다시 일어서기',6)]:
            add(group,f'{char}-common-{len(rows)}',f'{noun} {i} {state}',n,'animation',[96,96], '직업·종족별 적용 여부와 '+missing,character=char)
add_set('몬스터 17종','monster-exclusive','스켈레톤 뼈 재조립|오크 광산 채굴|리치 전리품 제작',count=4,kind='animation',dimensions=[96,96],hold=missing)
guild='길드 정문|길드 뒷문|의뢰 접수대|배식 바|직원 출입문|칸막이|주방 조리대|조리 화덕|에일 저장고|의뢰 게시판|원형 식탁|의자|스툴|대기 벤치|몬스터 도감 및 공략 서가|도감 열람 책상|직원 숙소 침대|벽난로|갑옷 장식|무기 거치대|술통|식자재 상자|촛대|화분|창문|비밀 통로 책장|수리 모루|약초 치료대'
for level in range(1,4):
    add_set('모험가 길드 시설',f'guild-{level}',guild,interaction=True,state=level)
add_set('모험가 길드 시설','kitchen','빈 조리대|조리 중인 냄비|끓는 음식|김|연기|자동 조리 상태|수동 조리 상태|완성 음식|배식대 위 접시',interaction=True)
add_set('몬스터 길드 시설','monster-guild','출근 접수대|집무실 책상|인사 장부|비밀 통로 책장|전용 주방|식탁|의자|오락기|만화 및 잡지 책장|카드게임 테이블|온수 목욕탕|욕조|숙소 침대|개인 사물함|타임카드기|월급 정산함|복지 자판기|흡연 및 잡담 공간|파업 피켓|의무실 침대',interaction=True)
add_set('농장 및 목장','farm','잡초 땅|정리된 맨땅|갈아엎은 땅|씨앗을 심은 땅|물을 준 땅|새싹|성장 중인 작물|수확 가능한 작물|허수아비|스프링클러|축사|닭장|울타리|출입문|여물통|물통|건초|사료|우유통|달걀 바구니|우유|달걀|소고기|돼지고기|닭고기',interaction=True)
add('농장 및 목장','crop-species-review','작물 종별 성장 단계 목록',None,'review',hold='확정 작물 종류와 성장 설정 확인 필요')
for animal,states in [('소','송아지|성체|걷기|먹기|수면|착유'),('돼지','새끼|성체|걷기|먹기|수면'),('닭','달걀|병아리|성체|걷기|모이 쪼기|수면')]:
    for index,state in enumerate(split(states),1):
        n=4 if state in ['걷기','먹기','수면','착유','모이 쪼기'] else 1
        add('가축 성장 단계',f'animal-{len(rows)}-{index}',f'{animal} {state}',n,'animation' if n>1 else 'sprite')
add_set('생산 도구','tools','괭이|물뿌리개|씨앗 주머니|수확 바구니|강가 부두|낚싯대|낚싯줄|찌|물결|물고기|어망|보관함|광산 입구|곡괭이|광맥|철광석|마력 수정|미스릴|광석 보관함|제작 작업대|모루|용광로|제작 중인 장비|마력코어 강화 재료',interaction=True)
add_set('던전 시설','dungeon','마력코어|모험가 입장 포털|다음 층 이동 포털|귀환 포털|몬스터 출근 통로|석조 기둥|벽 횃불|닫힌 보물상자|열린 보물상자|금화 더미|장비 상자|간식통|교대 벤치|바닥 가시 함정|마법진|던전 광맥|보스 제단|왕좌|고대 기사 갑옷',interaction=True)
for key,name in [('fried-rice','볶음밥'),('bread','빵'),('cheese','치즈'),('meat','고기 요리'),('fish','생선 요리'),('vegetable','채소 요리'),('egg','달걀 요리'),('soup','수프')]:
    for state,label in [('table','식탁 위'),('held','손에 든 상태'),('eating','먹는 상태'),('empty','빈 접시')]:
        add('음식 및 음료',f'{key}-{state}',f'{name} · {label}',dimensions=[24,24],interaction=True)
for key,name in [('milk','우유'),('beer','맥주'),('red-wine','레드와인'),('white-wine','화이트와인')]:
    for state,label in [('full','담긴 잔'),('empty','빈 잔')]:
        add('음식 및 음료',f'{key}-{state}',f'{name} · {label}',dimensions=[24,24],interaction=True)
add_set('상태 아이콘','status','배고픔|목마름|피곤함|수면|기쁨|만족|애정|불만|분노|놀람|당황|고민|질병|부상|스트레스|번식 가능|임신|부화 대기|성장 완료|생산물 수확 가능|업무 완료|업무 지연|파업|낚시 입질',dimensions=[16,16])
add_set('소품 및 이펙트','effects','깃펜|장부|의뢰서|보상 주머니|팬|국자|접시|잔|수면 이불 레이어|포털 광원|마법진 빛|벽 횃불 불꽃|생산물 수확 이펙트',interaction=True)
rows = apply_expansion(expand_catalog(rows)) + portrait_background_rows()
assert len({r['id'] for r in rows})==len(rows)
root.mkdir(exist_ok=True)
(root/'catalog.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
