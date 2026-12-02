# 고난도 그래픽 제작 및 성능 시험

시험 브랜치의 게임 캔버스 캡처와 분리 원본입니다. 여섯 시험별 검증 범위와 남은 작업을 기록했습니다. 승인 원본, 게임 코드, 홈페이지, 제작 현황과 대사 탭은 보존했습니다.

| 시험 | 실제 결과 |
| --- | --- |
| 1. 자연환경 | [전후 PNG](01-trees/comparison.png) · [참나무](01-trees/oak-crown.png) · [침엽수](01-trees/pine-spire.png) · [자작나무](01-trees/birch-light.png) · [상세](01-trees/README.md) |
| 2. 식당 공간 | [기존 배치](02-dining/dining-old.png) · [낮](02-dining/dining-new.png) · [밤](02-dining/dining-night.png) · [상세](02-dining/README.md) |
| 3. 소피아 식사 | [좌향 GIF](03-dining-motion/sophia-left.gif) · [정면 진단 GIF](03-dining-motion/sophia-down.gif) · [우향 진단 GIF](03-dining-motion/sophia-right.gif) · [후면 진단 GIF](03-dining-motion/sophia-up.gif) · [상세](03-dining-motion/README.md) |
| 4. 모듈형 서랍장 | [직선](04-storage/straight-game.png) · [L자](04-storage/elbow-game.png) · [U자](04-storage/wrap-game.png) · [상세](04-storage/README.md) |
| 5. 재사용 숲 지형 | [자작나무 갈림길](05-maps/birch-crossing-game.png) · [연못 순환로](05-maps/pond-loop-game.png) · [공용 아틀라스](05-maps/shared-atlas.png) · [상세](05-maps/README.md) |
| 6. 시각 문제 수정 | [측면 사용면 전후](06-fix/side-before-after.png) · [수정 전 인게임](06-fix/side-before-game.png) · [수정 후 인게임](06-fix/side-after-game.png) · [상세](06-fix/README.md) |

## 검증 환경

- 원본 에셋 기준 ee3c55696fbe9f0a4f2cf48c1e082435bb441a73. 이전 숲 제작 기준 c9be7a3e827b93f0ee90f6da1e400c90c88ba03f.
- 실행 게임 36f14945749a7ef03ea09029e6563e834dfe7231. 게임 main 7d926ac4bad55a5cdc3b18c1ba6ae62618c425f7와 대조했습니다. 캔버스·캐릭터 렌더러와 추적된 public 리소스는 동일합니다. 지도 정의, 경로 탐색, NPC 자율 동작 등 소스 다섯 개는 차이가 있습니다. [대조표](game-tree-provenance.json)
- Playwright가 실제 게임에서 맵·좌표·시험 스프라이트를 주입했습니다. 기존 캔버스, 배율, 캐릭터 및 오브젝트 정렬을 사용했습니다. 캐릭터 접근과 자세의 타임라인은 검수용으로 제어했습니다. AI 이동, 좌석 예약, 시설 사용 및 배포용 연동은 검수 대기입니다. [런타임 기록](runtime-evidence.json)
- 타일 16 논리 px, 자연환경 원본 2픽셀/논리 픽셀, 소피아 표시 18px. 씬별 47개 프레임 간격. 낮 식당 중앙값 16.8ms, 밤 33.2ms, 두 숲 16.7ms. 장면별 95백분위는 33.3~33.4ms였습니다. 동일 클라우드의 헤드리스 Chromium에서 일시 정지한 시뮬레이션의 화면을 측정했습니다.

## 재현

Pillow와 NumPy를 설치한 Python에서 build_landscape.py에 이전 숲 시험 payload 경로를 주면 아틀라스와 나무를 재생성합니다. build_storage.py는 0403 제작 폴더와 0603 모듈 갤러리 경로를 받습니다. export_motion.py는 고정된 공개 커밋에서 소피아 원본과 메타데이터를 가져옵니다. capture.mjs는 로컬 게임 URL QA_GAME_URL, 모듈 경로 PLAYWRIGHT_MODULE, 이전 숲 폴더 PILOT_ROOT, 게임 SHA QA_GAME_COMMIT을 받습니다. 실행 모드는 all, forest, furniture, motion입니다. [작업 시간과 실패·재시도 기록](trial-log.md)
