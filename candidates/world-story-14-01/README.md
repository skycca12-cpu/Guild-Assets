# WORLD-STORY-14-01 · 14개 지역과 기존 의뢰의 실행 후보

**후보 코드/메타데이터만 공개합니다.** 사용자 소유의 원본 PNG·ZIP, 크롭 PNG, 완성 실행 HTML과 이미지가 내장된 bundle은 포함하지 않습니다. `main`, 정식 맵, 승인 캐릭터, 사용자 세이브를 수정하거나 승인 상태를 올리는 작업이 아닙니다.

구성은 외부 지역 14개(기존 길드 부지·햇살 초원 재사용 + 새 지역 12개), 별도 길드 홀/리치 탑 실내 2개입니다. 모든 씬은 90×63칸, 논리 16px입니다. 원본 A01~A04와 기존 게임 PNG를 재사용했습니다. A05/A07/A08 및 신규 캐릭터/가구 원화 제작은 포함하지 않습니다.

## 검토 파일

- `REGION-IMPLEMENTATION.md`, `region-implementation-status.json`: 원래 기획과 후보 구현/미구현의 구분.
- `SOURCE-QUEST-CONTRACT.md`, `world_research/quest-region-audit.json`: 5개 원본 의뢰, 실제 선행/보상과 별도 G17~G19/광산 계약.
- `qa/original-preservation-report.json`: 원본 게임 ZIP의 1,804개 파일 및 이전 후보 bundle/runtime 보존 근거.
- `qa/editor-contract-summary.json`: 수정하지 않은 실제 원본 검증기 결과와 명시적인 후보 catalog 예외.
- `INPUTS.json`: 소유자가 로컬에서 제공해야 하는 4개 원본 ZIP, 필요한 게임 파일, 정확한 SHA-256.

## 소유자 로컬 재현

Python/Pillow와 `node:module.stripTypeScriptTypes`를 지원하는 Node가 필요합니다. 네트워크 요청과 원본 파일 쓰기는 없습니다.

```sh
python reproduce_world.py --project /private/unpacked-game --output /private/new-world-candidate
```

출력 폴더는 반드시 새 경로여야 합니다. 기존 길드/초원 bundle을 입력으로 요구하지 않고 동봉한 이전 공개 텍스트 레시피로 각각 다시 생성한 뒤 원래 SHA-256과 대조합니다. 길드의 원래 빌더는 실행시각을 기록하므로 그 필드만 완료 당시의 기록 시각으로 복구하고 전체 bundle 동일성을 확인합니다. 나머지 세계를 생성하고 실제 원본 퀘스트 엔진을 타입 제거하여 HTML에 포함합니다. 결과 HTML과 PNG는 소유자 개인 검수용이며 공개 저장소에 올리지 않습니다.

최종 런타임 소스와 검사 스크립트를 포함했습니다. 실제 PNG를 디코딩하는 로컬 Skia/JavaScript 실행으로 아래 검사를 완료했고, 원본 게임/브라우저 UI 적용 및 사용자 승인은 별도로 남습니다.

## 남은 범위

원본 보어 PNG가 없는 G17 전투, 50층 광산 내부, 새 골렘/드워프 원화, 정식 에디터/UI 통합, `main` 병합 및 사용자 승인은 포함하지 않습니다. 도끼를 무료로 시작 지급하지 않으며, 원본의 잠정 15G 구매 가격을 사용합니다. 정식 0G 시작 규칙은 유지합니다. 상점 수와 지역별 미정 보상을 임의 확정하지 않습니다.

공동 작업 임대: https://github.com/skycca12-cpu/Guild-Assets/issues/22#issuecomment-7408524248

## 동결된 실제 검증 결과

| 구분 | 확인한 결과 | 근거 |
|---|---|---|
| 후보 런타임 | 실제 소스 엔진, PNG 158개 디코딩, 16씬, 15개 통합 검사 통과 | `qa/world-runtime-test-report.json` |
| 이동 | 90개 지점, 실제 키와 E로 30개 방향 링크(15쌍) 왕복 | `qa/world-navigation-report.json`, `qa/world-story-proof.json` |
| 기존 의뢰 | 5개 원본 의뢰 완료. 총 420G/220EXP 중 실제 도끼 구매 15G 차감 후 405G. 조건·물품 소모·한 번 지급 확인 | `qa/world-story-proof.json` |
| 제단 | 실제 두 수호상 순찰과 감지 1회 후 키 이동으로 회피/봉인 성공. 가짜 즉시 완료·수호자 삭제 차단 | `qa/world-guardian-proof.json` |
| 저장 | 16씬·5완료 의뢰·실제 배치 변경을 19,882B에 저장; 5MiB UTF-16 한도 및 새 VM 재로드 동일 | `qa/world-save-proof.json` |
| 독립 지형 | 최종 bundle의 90지점·30도착점·계단 20개 양방향; 오류/경고 0 | `qa/world-geometry-summary.json` |
| 근접 상호작용 | 정리 대상 제외 102개 접근과 실제 E 최근접 선택 확인 | `qa/world-interactions-summary.json` |
| 완전 재현 | 원본 4ZIP+프로젝트 61파일에서 두 기존 후보부터 재생성. 데이터/렌더 84개와 최종 HTML 1개 바이트 동일 | `qa/world-data-reproduction-report.json`, `qa/final-html-reproduction-report.json` |
| 원본 보존 | 원본 ZIP 전체 1,804개 변경/누락 0, 이전 후보 4파일 기준 해시 유지 | `qa/original-preservation-report.json` |

이 검사는 최소 DOM/event/storage 호스트와 실제 Skia Canvas를 사용하는 로컬 JavaScript 실행입니다. 사람의 브라우저 플레이, 정식 GameCanvas/에디터 UI 통합, 사용자 기기 검수와 같다고 표시하지 않습니다. 공개 검사 스크립트 실행에는 `@napi-rs/canvas`가 설치된 Node 환경 및 `CODEX_PRIMARY_RUNTIME_NODE_MODULES` 설정이 추가로 필요합니다.

실제 원본 에디터 검증기에는 후보 ID `guild_estate`, `guild_hall`, `lich_tower_interior`와 그 포털 대상에 따른 **catalog 오류 7개**가 남습니다. 이 명시된 후보 확장 외의 형식 오류/에셋 오류/기존 registry 충돌은 0개입니다. 길드/초원 후보 기능 참조 경고 602/10개 및 부분 방향 경고 31개도 보존했습니다. 모든 ID를 원본에 등록한 것처럼 통과 처리하지 않습니다.

전체 새 원화 수를 이미지·배치 수로 부풀리지 않습니다. bundle에 이미지 항목 160개가 있지만 실제 참조된 PNG 디코딩은 158개이며, 7개 원본 모듈 구조물과 기술적 그림자 4개를 구분합니다. 임시 수호상·덤불·기존 드워프 매핑과 최종 미감은 `qa/QUALITY-SCOPE.md`에 미승인으로 기록했습니다.
