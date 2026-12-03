# 외부 지역 확장 04 — 2026-12-03
상태: 실제 게임 복사본의 시험 후보, 수정 필요, 사용자 승인/정식 통합/직접 Codex·Google 착수 아님. 기존 03 미완료 파일을 복구했으며 02 재제작 금지.
## 실제 결과 파일 (대화 첨부)
- 던전_지역확장_04_실행시험.zip: 97,192,032 bytes, SHA256 247c214a038a9b9670fdabf311def64c168a8dd40d1f2274f321a1f30248f844
- 던전_지역확장_04_인계후보.zip: 27,012,431 bytes, SHA256 e6fae665f88a8f415251cd1a8df65680f9fe1a75c673ecd8ead57d295d94ca58
CRC 정상. 소스, 변경 패치, 재사용 PNG, 맵/배치 JSON, 검사 스크립트/증거 포함. Git DNS 실패로 원격에는 이 작업 기록만 등록. ZIP/PNG 업로드 아님.
## 작업
03 미완료 깊은 숲(112×84 타일) 복구, 기존 초원 90×63 및 북쪽 숲길 108×72 보존. 농장 헛간을 가로지르는 샛길을 우회시키고, 맵 바깥/숲 연못 끝 경로 조정. 물가 바위 충돌 보완. 잔디/흙길/물 재질 4계절 12 PNG를 기존 참고 원화의 작은 표본으로 재가공, 256→768px 반복 단위 확대. 기존 농가·헛간·작물 유지. 신규 건물 원화 없음.
## 검수 근거
evidence/engine_route_tests.json: 10/10, 실제 이동 엔진에 시간 간격/방향 입력으로 허브→초원→숲길→깊은 숲 내부→숲길→초원→허브 왕복 및 3개 지역 길 중심선 검사. UI 도보 왕복으로 오인 금지.
evidence/browser_render_results.json: 10/10, 최종 게임 복사본 공식 시작 UI, M, 실제 키보드 허브→초원, 각 지역 렌더러/봄·겨울 로딩 및 예외 없음. farm_actual_ui.png 실제 UI, farm_detail/wood_detail/deep_wood_detail/deep_wood_winter PNG는 실제 렌더러의 별도 카메라 시험 화면. evidence/pre_final_ui는 최종 수정 전 초원→숲길 이동 성공과 시간 제한 중단 기록. 전체 UI 도보 왕복 미완료.
시각 품질: 수정 필요, 깊은 숲 밀도와 나무 크기/그늘/실제 입체감, 기존 건물과 밭, 물가 및 경로 디테일 미흡. 날씨·바람·낙엽·실제 채집/낚시·세이브·멀티 미검증.
## 인계/다음
별도 ZIP의 source/base-to-pilot-02.patch 이후 source/from-pilot-02.patch 적용. 최신 정식 코드와 비교 후 별도 시험만; main/승인 파일 무단 변경 금지. public/assets/gpt_regions 및 source/src 전체 수정 복사본, evidence/region_data.json 참고. 신규 고품질 건물 및 농작물 원화가 실제 게임에 적용되도록 작업하고, 깊은 숲 밀도/완성도 및 UI 도보 전체 왕복 재검수 후 별도 길드/마을과 제단 확장. 신규 원화/최종 승인 0종. 독립 검수 및 코드 검수 작업 변경 없음. 원격 main HEAD Guild-Assets 5e3a350019cb01817e77367b15abd717207f1fee, Game e5b7c876a08c5a58428c4726bf65336f2a715c2f 확인. 공통 규정 확인; 독립 검수 qa/review-holds.json 접근 404. Codex lease 읽기 owner null expires 0, 전용 브랜치만 수정.
