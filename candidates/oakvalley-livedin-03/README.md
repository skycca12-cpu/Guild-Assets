# WORLD-OAKVALLEY-LIVEDIN-03 — 스타일과 다섯 실내 실행 후보

오크밸리 외부 한 지역의 스타일·생활 밀도를 다듬고 기존 다섯 문에 서로 다른 실제 실내를 연결한 독립 실행 후보다. 최종 입력으로 로컬 Canvas 기능 검사와 두 비공개 입력의 새 폴더 재현을 완료했다. 기능 검사 통과와 미술·사용자 승인은 구분한다.

범위는 오크밸리 한 마을의 생활 밀도·스타일 마감과 기존 다섯 문에 연결되는 실내 후보다. 이전 V2의 개선 방향에 대한 사용자 긍정 피드백은 후속 작업 지시이며 최종 아트 승인이나 main 통합 승인이 아니다. 나머지 기존 15씬, 원본 그림과 승인 캐릭터, 기존 후보·정식 세이브는 보존한다.

RGB/팔레트 조율은 원본 파일을 바꾸지 않는 별도 파생 이미지로 만든다. 크기·알파·픽셀 경계를 보존하며 캐릭터 원본을 보호한다. **신규 원화 수는 0이며 색상 파생 이미지 수를 제작 수량으로 계산하지 않는다.** 새로 배치하는 토마스/레오는 기존 게임의 주민-스프라이트 매핑을 따르며 새로운 캐릭터 그림이나 모션을 만드는 작업이 아니다.

## 비공개 입력 두 개

1. 기존 V2 `bundle.json`: SHA-256 `82177126a7b640519626b19852d68fdddb4d1b73716d9f1d4d9e63e232d73379`.
2. 사용자 제공 원본 게임 ZIP: SHA-256 `83ab90bbdd9ea901029f670d2ceaf4e2f6e98988eba96142edb54b0dd1ec8318`.

게임 ZIP에는 변경되지 않은 A02/A04 원본 ZIP이 이미 들어 있다. 레시피는 이 두 고정 멤버, 기존 캐릭터 PNG 세 개, 주민 매핑 근거 TS 두 개만 새 폴더로 읽는다. 그 밖의 팩을 추출하거나 이용하지 않는다. 원본 ZIP의 일부 파일명이 기존 인코딩 때문에 다르게 표시되어도 기록된 정확한 멤버명·크기·SHA로 확인하고 새 폴더에는 정규화한 이름으로 저장한다. `extractall`은 사용하지 않는다.

```bash
python reproduce_oakvalley_livedin_v3.py \
  --base-v2-bundle /owner/private/oakvalley_v2/bundle.json \
  --source-game-zip /owner/private/source-game.zip \
  --output /owner/private/new-oakvalley-v3-reproduction
```

존재하는 출력 폴더는 거부한다. 공개 코드와 이미지 없는 HTML 템플릿에서 새 실내 → 팔레트/밀도/문 연결 → 비공개 실행 HTML 순으로 생성한다. Linux·UTF-8/LF, Python 3.12.16/Pillow 13.0.0의 새 폴더에서 실제로 **53개 출력이 바이트 동일**함을 확인했다. 지도·실내 bundle/메타데이터·렌더와 실행 HTML이 대상이다. 기존 15씬·공통 의뢰 데이터·원본 이미지/캐릭터·109개 파생의 크기/알파와 두 입력 원본도 보존했다. [재현 결과](oakvalley_v3/qa/reproduction-report.json)

| 최종 비공개 산출물 | SHA-256 |
| --- | --- |
| bundle | cc09c262e6f025b6d0ad4153970d4510b983f530cf72d388f6867aa4d9b24aa1 |
| 실행 HTML | cc20914f1bb6d408c006bf6ad1511f532d7f703f6caa7160620b9c407adda259 |

## 공개·검증 경계

공개 후보에는 소스 코드·이미지 없는 HTML 템플릿·출처 메타데이터·문 연결 계약·검수 기록만 둔다. 원본/파생 PNG·ZIP·이미지 포함 bundle/완성 HTML·미리보기·사용자 비공개 파일 링크는 넣지 않는다.

실내 ID 다섯 개와 다중 문 연결은 후보 확장이다. 원격 C-EDITOR-01 `model.ts:47,178`의 단일 `adventurer_guild` target과 사용자 V3 `worldEditorContract.ts:736–740,930–969`의 공식 14지역 제한이 자동으로 해제되는 것은 아니다. 환경 enum에도 interior가 없다. 구체적인 소스·행과 정식 구현 측 확장 필요사항은 [임대/계약 근거](https://github.com/skycca12-cpu/Guild-Assets/issues/22#issuecomment-7411774718)에 남겼다. **실제 브라우저 UI·사용자 기기 플레이, 정식 에디터/게임 통합, 사용자 최종 미술 승인과 상용화 승인은 미완료**다. main·기존 세이브·캐릭터 검수 예약을 변경하지 않았고, 기존 맵 제작 예약 중단과 Google 신규 작업 보류를 유지한다.

`oakvalley_v3/qa/verify_preservation.py`는 제작 환경의 전체 원본 프로젝트와 이전 후보·비공개 원본 해시 목록을 대조하는 저자 측 검사 코드다. 공개하지 않는 전체 source-index와 이전 private 산출물이 필요하므로 두 입력만 사용하는 재현 명령의 필수 단계가 아니다. 새 폴더 재현은 제공된 V2 bundle과 게임 ZIP, 기존 이미지·주민 원본, 파생 크기·알파를 직접 검사하며, 제작 환경의 전체 1,804파일 검사 결과는 별도 최종 보고서로 제공한다.

`package_oakvalley_livedin_v3.py`의 그림·비교·ZIP 포장 역시 로컬 QA 캡처와 이전 산출물·글꼴이 필요한 별도 단계다. 위 재현 명령은 이 부가 포장 없이 정확한 지도·실내·실행 HTML을 만든다.

## 실제로 달라진 공간

잎·잔디·물·목재·회벽·지붕·환경 윤곽색을 같은 재질 기준으로 조율했다. 소품은 식사, 물 보관, 장작, 진열, 텃밭과 쉬는 장소에 묶었다. 공방 목재의 겹침을 정리하고 실제 목재 문 위치에 원본 매트를 놓아 상점의 큰 창과 입구를 구별했다. 실내에서는 북쪽 창문 정렬, 큰 화로의 크기감, 남쪽 선반의 벽 겹침, 상점 선반 반복을 수정했다.

| 문 / 실내 ID | 생활 공간 구분 |
| --- | --- |
| village_inn / oakvalley_inn_interior | 손님 침상, 공용 홀, 독서·식사·조리 |
| village_shop / oakvalley_shop_interior | 진열, 계산 자리, 보관, 뒤쪽 휴식 |
| village_workshop / oakvalley_workshop_interior | 공구, 작업대, 화로, 원재료·기록 |
| village_home_west / oakvalley_home_west_interior | 잠자리, 조리, 식사, 입구 보관 |
| village_home_south / oakvalley_home_south_interior | 독서·작업, 조리, 분리된 잠자리 |

작은 방 네 개는 입장 시 2배율 화면에 들어오고, 더 큰 여관은 북쪽 벽을 먼저 보여주며 이동하면 아래 출구가 보이도록 스크롤한다. 토마스·레오는 기존 원본을 쓴 정지 배치와 살펴보기 문구이며 새 집의 정식 소유 관계를 확정하지 않았다. [문 계약](oakvalley_v3/door-contract.json) · [구성 근거](oakvalley_v3/composition-report.json) · [실제 시각 검수 범위](oakvalley_v3/qa/visual-scope-report.json)

## 최종 입력으로 확인한 기능·보존

실제 후보 JavaScript·원본 의뢰 엔진·원본 PNG를 사용한 로컬 Skia Canvas 검사다. 브라우저 UI 실행 결과로 표현하지 않는다. [집중 기능 QA](oakvalley_v3/qa/v3-focused-qa-report.json) · [검사 코드](oakvalley_v3/qa/verify_livedin.cjs)

| 검사 | 결과 |
| --- | --- |
| 외부 이동 | 목표 47개 모두 도달, 강·다리 통행, 기존 4개 외부 연결 왕복 |
| 실내 이동 | 다섯 실내의 경로 73개, 벽·가구·외곽 빈 공간 충돌 확인 |
| 문 왕복 | 실제 키/E 입력으로 다섯 문 진입·정확한 귀환; E 연속 입력 즉시 재진입 방지 |
| 실내 저장 | 각 실내 저장 후 새 실행 환경으로 복원하고 외부 문으로 귀환 |
| 배치 편집 | 서쪽 집을 옮긴 뒤 실내 저장/복원 후 변경된 문 앞으로 귀환 |
| 저장 격리 | V3 전용 키, 이전 후보 키 보존. 16,206B / 5MiB 제한 내 |
| 원본 보존 | 프로젝트 1,804파일, 이전 후보 기준 13개, V2 이미지 184개, 보호 캐릭터 키 14개 불변 |
| 팔레트 파생 | 109개 환경 파생의 크기·알파 유지. 신규 원화 수 0 |
| 실행 HTML | 스크립트 4개 파싱, bundle 일치, 21씬·343개 PNG 내장, 외부 런타임 URL 없음 |

[원본·스타일 보존](oakvalley_v3/qa/preservation-and-style-report.json), [원본 실내 픽셀 검증](oakvalley_v3_interiors/source-pixel-validation.json), [HTML 검사](oakvalley_v3/qa/delivery-validation.json)에 결과가 있다. 기존 의뢰·보상·가격 등 공통 데이터는 유지했다. 이번 검사는 실내/출입/저장에 집중했으며 이전 전체 5개 의뢰를 다시 완주했다고 표시하지 않는다.

가구의 상호작용은 현재 살펴보기다. 수면·제작·영업 애니메이션이나 주민의 실제 생활 일정까지 구현한 것은 아니다. 기능은 위 범위 통과, 시각은 소유자 검수 후보 준비, 사용자 최종 승인은 대기 상태다. 제공 원본의 재질별 색조율과 생활 배치로 만든 첫 스타일이며 완전한 독자 원화·고유 건축 실루엣·지역 상징물·풍부한 조명까지 완성한 결과가 아니다. 기존 15씬의 미술을 새로 승인하거나 21씬 전체를 이번에 제작한 작업도 아니다.
