# 햇살 초원 길 가장자리 — 2026-12-04 후보 (미통합)
가구 작업 전면 보류. 사용자가 올린 20261203-190147 ZIP 기준. 최신 Google 카메라/후속 수정본 미확보. 기존 V3.4 나무·농가·자원·충돌·Y-sort·M/N 지도·카메라 코드 변경 없음. 원본 지면 유지. 3개 기존 도로의 경계만 V3.4 풀숲 원화의 작은 픽셀 클러스터를 재사용해 보강. 새 독립 그래픽 수량이 아니다.
- 1440×1008 논리 지면, 16px 타일. 원본의 34px 중심 통로 및 농장/연못 제외 영역 보존. 4계절의 변경 픽셀 봄/여름/가을 각각 6713, 겨울 6745. 인식된 흙길 경계 변경 각각 308px.
- 초안에서는 교차로 가운데 풀잎이 생겼으나 원본 흙길 색상 1종 누락을 바로잡고 중심선 보호 조건을 추가한 뒤 폐기했다.
- `junction-sample.png`은 봄 후보의 실제 64×48 crop (690,447). 원본 전체 PNG 4종은 로컬 패키지에 생성됨. 이 브랜치는 재현 스크립트 및 실제 crop만 보관; 전체 PNG 미업로드.
- 재현: Python + Pillow + numpy + scipy, `python build_verges.py GAME_ROOT OUTPUT_DIR`. 최신 ZIP의 경로/해시를 대조하고 후보 PNG를 public/assets/gpt_regions/meadow_verge_candidate_1204/에 복사한 뒤 data/sunlit-meadow-layout.json의 groundLayers 키만 매핑 변경. 기존 전체 JSON 덮어쓰기 금지. 원본 레이아웃 SHA256 2bb25d15b5d0cd5ff2bcff894fe5146fe22fa1c285ca9c87aff368c69f609842. 실제 카메라 및 런타임 통합 미검증: npm offline ENOTCACHED(@google/genai).
- 시각 상태: 지면 비교 실시, 기존 자연물과 건물 유지. 변화가 작고 전경 Y-sort 및 실제 확대/축소 미검증; 승인 및 정식 통합 보류. 다음 최신 ZIP 확보 후 동일 카메라 전후 비교. 가구·캐릭터·초상화·대사·홈페이지 변경 없음.