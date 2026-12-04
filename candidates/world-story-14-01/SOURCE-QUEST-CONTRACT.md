# 원본 의뢰 계약과 후보 연결

원본 게임의 실제 `questEventEngine.ts` 함수를 타입 제거 후 그대로 사용합니다. 기존 5개 QuestSpec의 ID·목표·선행·선언 보상은 `world_research/quest-region-audit.json`에 원문 데이터로 보존했습니다. 원본에 없는 지역별 퀘스트나 보상은 만들지 않았습니다.

| 의뢰 | 원본 선행 | 원본 목표 | 원본 선언 보상 |
|---|---|---|---|
| `q_g02_guild_cleanup_opening` | 없음 | 길드 **실내** 복구 2회 + 첫 모험가 접수 1회 | 50G, 30EXP, 개장 플래그 |
| `q_g03_rescue_beastkin` | 개장 완료 | 초원 방문 + 양지 클로버 1개 전달 | 60G, 35EXP, 카렌 영입 |
| `q_g03_rescue_lost_child` | 개장 완료 | 초원 방문 + 채집 2회 | 80G, 40EXP, 엘레나 영입 |
| `q_g03_lilith_broken_altar` | 개장 완료 | 제단 단서 대화 + 약초 잎 1개 전달 | 120G, 60EXP, 리리스/전투·광산 해금 플래그 |
| `q_g03_recruit_lich` | 엘레나 의뢰 및 영입 | 초원 잉어 1개 전달 | 110G, 55EXP, 모르드레드 영입 |

출처: `project/src/game/recruitmentAndResourceSystem.ts:287–597`. 첫 4개 의뢰 발주자는 `caretaker_b`, 리치 의뢰 발주자는 `receptionist_a`입니다. 후보의 공간상 반납 NPC를 별도 메타데이터로 연결하며 원본 QuestSpec의 발주자를 바꾸지 않습니다.

원본 `simulation.ts:1040`처럼 G02를 시작 시 자동 수락합니다. 잔해 2개 정리 전에는 첫 모험가와 대화해도 목표 사건이 발생하지 않습니다. 밖의 나무·잡초 정리는 G02 실내 복구로 대체하지 않습니다. 전달할 물품과 근접 대상을 후보 런타임에서 검증하고, 수량을 실제 차감하며, 보상은 재시도나 재로드로 중복 지급하지 않아야 합니다. 원본 편의 함수가 누락한 선언 EXP는 후보 어댑터에서 보완하므로 원본 게임 수정 완료로 보고하지 않습니다.

## 덩굴, 제단, 광산

- G18은 마을 소문 이후 원본 조건에 따라 덩굴을 제거하는 동선입니다. 후보 탐색에서 통과시키더라도 원본 `outerForestGraphicsApproved`나 사용자 승인 플래그를 참으로 바꾸지 않습니다.
- G19는 정확히 두 수호 골렘을 **피해** 장치로 접근하는 이야기입니다. 기존 석상을 후보 표현으로 재사용합니다. 원본의 무조건 회피 성공 처리나 존재하지 않는 `obj_tend_lilith`를 사용하지 않고, 실제 의뢰 목표 `obj_altar_herb`와 연결합니다. 단서 개수/순서는 원본 미정입니다.
- 드워프 소문→가족 경고는 기존 사건/플래그입니다. 별도 신규 드워프 퀘스트를 만들지 않습니다.
- 50층 광산과 기존 6개 탐험 의뢰는 계약을 기록하되 이번 외부 지도에 보상이나 달성 처리를 가짜 연결하지 않습니다.
- G17 농부의 멧돼지 의뢰는 원본 보어 PNG가 없어 실제 전투 후보를 보류합니다. 다른 몬스터 그림으로 대체하지 않습니다.

출처: `project/src/game/g17g19QuestsSystem.ts`, `project/src/game/exteriorWorldEngine.ts`, `project/src/game/rpgSystem.ts`; 정확한 범위는 감사 JSON의 `specialStoryContracts`, `mineExploration`, `integrationRisks` 참조.

## 시작 도구와 금액

원본 공식 시작은 0G이며 무료 농기구를 지급하지 않습니다. `itemSystem.ts:834–850`의 공식 starter는 빵 2개와 길드 장부 1개입니다. 도끼는 `dev_sandbox`에만 기본 지급됩니다. 이번 후보의 `initialInventory`는 비어 있으며, 작업장 구매를 통해 도끼를 얻습니다. 15G 가격은 원본 `economyBalanceConfig.ts:111`의 **잠정 균형값**입니다. G02의 원본 50G 보상 후 구매하는 흐름이며, 이를 확정 경제 밸런스로 승인하지 않습니다.

## 실제 에디터 계약의 경계

원본 `worldEditorContract.ts`의 실제 검증 함수를 모든 씬과 에셋에 실행합니다. 원본에 등록된 외부 지역은 13개이며, 후보 `guild_estate`는 원본 `adventurer_guild`의 별칭으로 아직 정식 등록되지 않았습니다. `guild_hall`과 `lich_tower_interior`는 별도 후보 실내입니다. 이 3개 ID 및 포털 대상에서 생기는 정확한 catalog 오류를 공개 요약에서 분리하고 원본 목록을 조작하지 않습니다.

`collisionZones`와 `interactions`/`questBindings`는 후보 bundle 확장입니다. 원본 에디터 형식 검사, 후보 로컬 기능 검사, 원본 UI/게임 실제 연결, 사용자 승인은 각각 다른 상태입니다. 현재 원본 UI/게임 연결 및 사용자 승인은 확인되지 않았습니다.
