# WORLD-OAKVALLEY-GRAVEL-05 — 흙이 드러나는 잔자갈길

사용자가 선택한 흙·잔자갈 길 방향을 frozen V4 오크밸리 지도에 적용한 별도 후보입니다. 상점가와 우물 주변의 넓은 포장이 주변 집·흙길과 따로 보이던 문제를 줄였습니다. 본게임이나 main에 통합하지 않았습니다.

## 상태

| 구분 | 확인된 상태 |
|---|---|
| 실제 지도 | PNG 원본과 맵 JSON을 사용한 후보 생성 완료 |
| 내부 시각 검수 | 전체 지도와 실제 카메라 5장 확인, 이번 표면 수정 범위에서 사용자 검수 가능 |
| 기능 검수 | 실제 후보 JS·PNG·Canvas 실행, 집중 검사 통과 |
| 사용자 시각·플레이 승인 | 대기 |
| 실제 Chrome/사용자 PC 실행 | 미검증 |
| 정식 에디터 지형 가져오기·다섯 실내 계약 | 잠정 확장, 정식 지원 완료로 처리하지 않음 |
| 본게임 통합·main 병합·상용 품질 확정 | 하지 않음 |

## 변경

- 291개 돌포장 셀을 기존 경계에 맞는 흙 바닥으로 변경했습니다. 강과 30개 돌다리 타일은 그대로입니다.
- 주요 통행 중심에는 작은 잔자갈이 이어지고 집 앞·숲길에는 흙이 더 드러나게 밀도를 구분했습니다. 길의 위치나 충돌 면적을 넓히지 않았습니다.
- 상점가 표본의 자갈 alpha 면적은 약 16%, 공방 표본은 13.8%, 북쪽 숲길 표본은 1.5%입니다. 전체 표본은 `source-provenance.json`에 있습니다.
- 첫 시안에서 눈에 띄던 검은 돌의 비중을 줄이고, 길가 풀 37개를 모퉁이의 작은 군집들로 묶었습니다.
- 같은 명도의 실제 흙 변형 3개와 고유한 원본 작은 자갈 9개를 재사용했습니다. 독립 PNG와 연결용 기술 atlas를 준비했지만 **새 원화 제작 수는 0**입니다. 중복 원본 좌표를 별도 종류로 세지 않았습니다.

정확한 재질 표현은 **잔자갈이 섞인 흙길**입니다. 다져진 회색 쇄석도로로 판정하지 않았습니다. 넓은 빈 잔디, 평면적인 지형, 마을 내부 수목 배치와 강한 수관 색은 별도 미술 과제로 남습니다.

## 실제 검사

`qa/v5-focused-qa-report.json`은 minimal DOM/event/localStorage host에서 실제 후보 JavaScript와 PNG를 Skia Canvas로 실행한 결과입니다. 화면을 가짜 그래픽으로 대체하지 않았으며, 이 결과를 실제 브라우저나 공식 에디터 플레이 증거로 바꾸어 표현하지 않습니다.

- 마을 이동·상호작용·출구 접근점 **47/47** 도달.
- 다섯 건물 문 출입 및 올바른 현관으로 귀환.
- WASD 입력을 통한 다리 양방향 통행, 외부 출구 네 곳 왕복.
- 8px 간격 충돌 표본 **22,680개**에서 V4 대비 변경 **0개**.
- V5 전용 키 저장·복원, 이전 네 후보 저장 키 보존.
- 기존 다른 지역 15개와 compact 실내 5개, 이미지 키 408개, 캐릭터·가구·퀘스트·경제·문 계약 보존.
- 원본 프로젝트 1,804파일, 이전 후보 23개, V4 주요 산출물 9개 불변.
- 새로운 폴더에서 비공개 입력 두 개로 재생성한 **25개 출력, 15 PNG 포함, 전부 바이트 일치**.

시각 검수에 사용한 두 번째 전체 지도와 최종 기능 검사 후 지도는 SHA-256이 같습니다. `qa/independent-visual-review.json`은 실제 열어본 화면의 해시와 잔여 결함을 기록합니다. 사용자 승인은 별도입니다.

## 원본과 픽셀 계약

사용자 제공 **A04 Pixel Crawler Free Pack**의 `Floors_Tiles.png`, `Rocks.png`, `Vegetation.png`에서 실제 독립 형태를 사용합니다. 원본 RGB·alpha·광원·방향은 유지하며 좌우 반전, 임의 회전, 색상 필터, 비정수 축소를 하지 않습니다. 기존 길의 연결 alpha를 적용하는 흙 atlas만 기술적 파생입니다.

원본 16px를 논리 16px로 사용하고 독립 PNG는 nearest 2배로 내보냅니다. 작은 자갈은 논리 1×2~6×4px, 높이 0, 충돌 없음, ground layer이며 Y-sort/foreground에 들어가지 않습니다. ID·원본 rect·피벗·연결 규칙·출처·상태는 `terrain-asset-registry.json`, 실제 좌표는 `terrain-placement-manifest.json`에 있습니다.

A04의 실제 `Terms.txt`는 상업 프로젝트 사용·변경·무표기를 허용하고 에셋 자체 판매를 제한합니다. 원본 및 파생 픽셀은 소유자의 비공개 검수 파일에서만 사용합니다. 공개 저장소에는 이미지·원본 ZIP·bundle·이미지가 포함된 HTML·비공개 다운로드 URL을 올리지 않습니다. 유료 API·Google 신규 작업·캐릭터 작업은 없습니다. 이번 임대는 단일 지도 후보의 원본 재사용 배치이며 Codex의 공통 길·절벽·계단 원화 작업을 점유하지 않습니다. 기존 맵 예약은 중단 상태입니다.

## 비공개 입력으로 재현

필요 런타임: Python 3, Pillow, NumPy. 선택 실행 검사는 Node와 `@napi-rs/canvas`를 사용합니다.

| 비공개 입력 | SHA-256 |
|---|---|
| frozen V4 bundle | `58f63c8e769a2b91f362427946f5951bdf7d99ecf330d35fc8480f2bcc91a173` |
| 사용자 제공 A04 ZIP | `d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b` |

V4 비공개 ZIP의 `candidate/bundle.json`도 입력으로 사용할 수 있습니다. 원본 파일을 바꾸지 않도록 `--work-root`는 존재하지 않는 새 경로여야 합니다.

```bash
python3 reproduce_oakvalley_gravel_v5.py \
  --base-v4-private-zip /private/Oakvalley-Medieval-Private.zip \
  --a04-archive /private/A04.zip \
  --work-root /private/reproduced-oakvalley-v5 \
  --expected-output-manifest expected-builder-outputs.json \
  --run-focused-qa
```

공개 helper는 정확히 일치하는 입력 해시와 A04의 선택 파일 네 개를 검증하고, baseline V4 코드 5개를 새 작업 폴더에 복사한 다음 builder를 실행합니다. expected manifest는 builder 출력만 비교합니다. 별도 배포 packager는 기존 검수 작업 공간의 실제 Canvas 캡처와 시각·기능 보고서를 이용하므로, 재현 완료를 사용자 PC 배포 검수 완료로 표시하지 않습니다.

## 동결 근거

| 대상 | SHA-256 |
|---|---|
| V5 bundle | `0d9f60ec600ed036698962f9fe99c93333d9aeb441a763a1b8782f8bb14d6561` |
| 실제 전체 지도 PNG | `273a24be7083ad01a1bad70a0388cae9072e7cfa261e6f978dfbde194d0dec82` |
| 기능 QA 보고서 | `457694dae0d0a8263e47178b01abd14da3d7adc45124d9e36b14f7c4049bb560` |
| 비공개 HTML | `f25f0ad0a10ccba2331277eee9f468880d2dad0ffc0dccb84eedba327e872ee4` |

V4 기준 커밋: `06800d352fec1edba5a3e5863e0d4110d7f2d017`.

임대 및 실제 결과는 [Guild-Assets #22](https://github.com/skycca12-cpu/Guild-Assets/issues/22)에 공유합니다. 외부 실행 주체의 세션을 직접 시작하거나 대화했다고 주장하지 않습니다.
