# 햇살 초원 원본 아틀라스 렌더 어댑터 · 별도 후보

이 폴더는 사용자 제공 프로젝트의 **실제 에디터 렌더러가 이번 초원 후보의 원본 타일을 표시하도록 준비한 별도 개발 후보**입니다. 정식 게임 적용본이나 에디터 필수 기능 완료본은 아닙니다. 제공 프로젝트·정상 맵·기존 초원 draft·active·세이브를 수정하지 않았습니다.

## 실제 준비한 파일

- `sunlit-meadow-candidate.patch`: 실제 `worldEditorContract.ts`와 `worldEditorRuntime.ts`에 대한 후보 패치입니다. 초원 지역 ID를 추가하거나 다른 지역을 변경하지 않습니다.
- `staged/data/world-editor/candidates/sunlit-meadow-story/`: 후보 manifest, schema-v2 맵 JSON, 에셋 정의입니다.
- `staged/data/world-editor/assets/registry.json`: 기존 551개 정의를 그대로 두고 후보 55개 정의를 덧붙인 별도 사본입니다.
- `staged/public/assets/sunlit-meadow-candidate/`: 원본 PNG와 원본 타일 배치로 합성한 지면 PNG입니다. **사용자 로컬 전용입니다. 공개 GitHub·CDN·공개 artifact에 올리지 않습니다.**
- `source-hashes.json`, `candidate-inputs.json`: 제공 원본과 후보 입력의 SHA-256 기록입니다.

`regions/sunlit_meadow/draft.json`과 `active.json`은 생성하지 않습니다. 정식 경로에 복사하거나 main에 병합하기 전에 실제 편집기 통합 검수와 사용자 승인이 필요합니다.

## 패치가 바꾸는 렌더 동작

`sunlit_meadow` 후보 문서에서 `sourceAtlasRendering: true`일 때만 원본 타일을 조립한 `baseGroundImageUrl`을 지면으로 표시합니다. 물·길·절벽 도형 레이어가 그 위를 다시 덮지 않게 합니다. 그림 로딩 완료 여부를 캐시 키에 포함해 첫 비동기 로딩의 빈 지면이 계속 남지 않도록 합니다.

이 후보는 언덕의 윗면과 절벽이 이미 화면 좌표에 배치되어 있으므로 `sourceAtlasElevationOffsetPx: 0`을 사용합니다. 물체·캐릭터·선택 테두리의 추가 높이 이동을 없애고 발치 Y 좌표로 그리는 순서를 맞춥니다. 다른 문서의 기존 렌더 동작은 그대로입니다.

## 검증 결과와 한계

`../qa/actual-editor-contract-report.json`은 제공 프로젝트의 수정 전 실제 계약 함수를 실행한 결과입니다. 초원 region·55개 에셋 정의가 통과했습니다. 열매 후보 5개의 임시 기능 참조 2개씩은 아직 정식 기능 카탈로그에 연결되지 않아 문서 경고 10개가 남습니다. 농가·축사·계단의 원본 방향 제한에 대한 에셋 경고 3개도 별도입니다.

`test_source_renderer.cjs`는 실제 계약·실제 에셋 카탈로그·후보 패치를 적용한 실제 에디터 렌더러를 로컬 Node/Skia에서 실행했습니다. PNG 디코딩과 Canvas는 실제 구현이며 그래픽 모형을 사용하지 않았습니다. 지면 픽셀이 원본 타일 합성 PNG와 일치했고 1,757개 배치를 렌더했습니다. 결과는 `../qa/actual-source-editor-render.png` 및 `../qa/actual-source-render-report.json`에 있습니다. `git apply --check`도 통과했습니다.

**브라우저의 에디터 UI·App.tsx·정식 게임 플레이를 실행했다는 뜻은 아닙니다.** 별도 로컬 후보 HTML의 이동·배치·저장 검수는 `../qa/node-runtime-test-report.json`의 독립된 결과입니다.

실제 에디터에는 다음 통합 작업이 남아 있습니다.

- 고정 지형 타일의 선택·이동 방지와 지형 아틀라스 편집/재생성
- 건물·그림자 그룹의 편집 동기화
- 정확한 계단 경계 이동과 배치 겹침 이후 안전한 위치 복구
- 실제 사용 가능한 플레이어 이미지 참조와 방향 프레임
- 농가 출입, NPC 퀘스트, 정식 채집·낚시·경제 연결

이 어댑터는 이러한 기능을 구현했다고 표시하지 않습니다. 승인된 캐릭터 이미지나 기존 게임 세이브도 교체하지 않습니다.

## 재현 명령

제공 원본 프로젝트와 후보 bundle이 실제로 있는 환경에서 실행합니다. 원본은 읽기만 하며 출력은 이 폴더의 `staged/`에 생성합니다.

```bash
python prepare_adapter.py --project /path/to/original-project --bundle ../bundle.json
node ../validate_contract.cjs /path/to/original-project ../bundle.json
node test_source_renderer.cjs /path/to/original-project staged
git -C /path/to/original-project apply --check /absolute/path/sunlit-meadow-candidate.patch
```

Node 검증은 로컬 `@napi-rs/canvas`를 사용합니다. 유료 API·외부 이미지 전송·게임 서버 연결은 사용하지 않습니다.
