# 길드 홀 · 리치의 탑 서재 후보

WORLD-STORY-14-01의 14개 야외 지역에 연결하는 **별도 실내 subscene 2개**입니다. 각 문서는 기존 후보와 동일한 90×63셀, 16논리 px이며 실제 방은 화면 중앙의 일부만 사용합니다. 원본 게임 프로젝트, 기존 길드/초원 후보, 정식 세이브 및 승인 캐릭터 파일은 수정하지 않습니다.

## 실제 파일

- `guild_hall/bundle.json`: 길드 접수대, 대기 탁자, 책장, 부엌·침상 구석, 벨피나, 첫 모험가, 청소 가능한 두 목재 잔해.
- `lich_tower_interior/bundle.json`: 책장과 연구 공간, 기존 연금술 작업대, 생활용 부엌·침상, 모르드레드.
- 각 디렉터리의 `*-room.png`: 같은 문서 좌표와 실제 원본 프레임을 로컬 Pillow 렌더러로 그린 검수 화면. 브라우저 플레이 캡처로 표시하지 않습니다.
- `interior-manifest.json`: 파일 해시, 입출구 계약, 배치 수, 기하 검수 결과.
- `build_interiors.py`: 원본 재사용과 후보 데이터/검수 화면을 재현하는 빌더.

## 원본 이미지 보호

이미지를 생성하거나 도형으로 가구·캐릭터를 대신 그리지 않았습니다. `project/public/assets/godot_sprites/environment`의 실제 원본, `sd_sprites/npc_caretaker_b.png`, `sd_sprites/adv_warrior.png`, 기존 주인공과 `godot_sprites/monsters/mon_lich.png`, 허용된 사용자 제공 A04의 Furniture/Esoteric/Alchemy 원본을 재사용합니다.

PNG는 `source_png/`에 **전체 파일을 바이트 동일하게 복사**하고 sourceRect로 실제 프레임을 선택합니다. source-provenance.json은 개별 배치 자산, image-provenance.json은 바닥과 플레이어를 포함한 모든 이미지의 원본 경로·해시·복사 해시를 기록합니다. 신규 가구/캐릭터 디자인이나 승인 상태를 만들지 않았습니다. 원본·bundle의 base64·실행본·미리보기 PNG는 비공개로 유지합니다.

벨피나와 첫 모험가는 원본 384×96 SD 시트의 첫 S 프레임 96×96을 기존 플레이어와 같은 32×32논리 크기로 표시합니다. 모르드레드는 기존 64×112 리치 시트의 S/idle 프레임 16×16을 32×32로 nearest 표시합니다. 이 원본은 SD 인물과 화풍/밀도 차이가 남아 있으므로 시각 품질 승인으로 분류하지 않습니다. 기존 캐릭터 재가공 예약은 건드리지 않습니다.

## 입출구

| 실내 ID | 진입 안전 지점 | 실내 출구 | 바깥 복귀 |
|---|---|---|---|
| `guild_hall` | (720,656) | (720,704), 반경26 | `guild_estate` (720,340) |
| `lich_tower_interior` | (720,656) | (720,704), 반경26 | `lich_tower` (720,464) |

기존 길드 부지의 실제 정문 portal 위치는 (720,299)입니다. 부모 월드 빌더가 기존 후보를 복제한 뒤 그 문의 목적지만 `guild_hall`로 연결합니다. 리치 탑 실외 문은 부모 빌더의 (720,432)입니다. 과거 실내 타일 좌표 (12,16)를 논리 px 좌표로 그대로 사용하지 않습니다.

방 외부는 `collisionZones`라는 **후보 확장 메타데이터**의 축 정렬 사각형으로 차단합니다. 물/절벽으로 위장하지 않으며, 이는 원본 에디터 v2 계약에 이미 구현되어 있는 필드가 아닙니다. 실제 벽 원본 PNG와 solid collider도 함께 배치하고 `terrain-boundary`로 편집 잠금합니다. 정식 연동 어댑터에서는 이 후보 충돌 정보를 명시적으로 옮겨야 합니다.

## 원본 퀘스트 연결

`hall_belpina`는 `caretaker_b`이고 원본 giver가 같은 G02/카렌/엘레나/리리스 4퀘스트를 연결합니다. 각 잔해 `spot_wood_scrap_1`, `spot_wood_scrap_2`는 성공 시 `restore_building:guild_restoration` 1회만 발생하며 사라집니다. 각 잔해를 정식 외부 자원 채집으로 위장하지 않습니다.

첫 모험가 `guild_hall_first_adventurer`의 `onTalk`는 원본 `obj_clean_repair_2 >= 2`가 된 후에만 `talk_npc:first_adventurer_served`를 1회 발생시킵니다. 의뢰 수락 전에 잔해가 소실되는 문제는 후보 런타임 담당과 협의하여 원본 official 초기 G02 자동수락으로 방어합니다. 월드의 `autoAcceptQuestIds`에는 원본 G02만 넣습니다. 실제 퀘스트 회귀 검수는 부모 월드 런타임에서 별도로 수행하며 기하 검사만으로 퀘스트 합격을 주장하지 않습니다.

`tower_mordred`는 `lich_enchanter`입니다. 기존 `q_g03_recruit_lich`의 발주자는 `receptionist_a`로 유지하며, 후보 월드의 `questBindings[q].turnInNpcIds=['lich_enchanter']`만 명시적으로 추가합니다. 새 탑 방문 필수 목표나 보상을 만들지 않았습니다.

## 검수 구분

빌더는 모든 waypoint의 5px 플레이어 발 충돌과 8px 간격 경로 탐색, 실내 spawn·출구 접근 및 방 외부 차단을 검사합니다. 이미지 원본 해시와 sourceRect 범위도 검사합니다. 이후 부모 월드 런타임에서 실제 E 상호작용, 지도 왕복, G02 순서·중복 방지, 모르드레드 물품 소비·보상, 저장/로드를 별도로 실행해야 합니다.

현재 폴더 자체의 검수는 **실제 원본 PNG 사용 및 후보 기하/시각 검수**입니다. 원본 게임 통합, 브라우저 플레이, 사용자 승인은 아직 완료되지 않았습니다.

## 재현

프로젝트 루트에서 `python world_interiors/build_interiors.py`를 실행합니다. A04 시트가 없을 때는 실제 사용자 원본 ZIP의 정확한 SHA-256을 확인하고 해당 멤버만 이 폴더의 source_cache로 복사합니다. 원본 미확보 시 실패하며 대체 원화를 만들지 않습니다.
