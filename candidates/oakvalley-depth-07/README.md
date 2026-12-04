# 오크밸리 V7 — 돌다리·마당·실내 후보

사용자가 직접 지적한 다리의 구조, 집 주변의 풀·관목 군집, 실내 가구의 용도와 입구를 다루는 별도 후보입니다. 기존 V6, 정식 main, 다른 지역, 승인 원본·캐릭터, 정식 세이브를 덮어쓰지 않습니다. 신규 원화 수량은 0이며, 실제 원본 조합과 선언한 기술적 알파 적응을 별도 기록합니다.

다리의 수면 접촉 그림자는 조립한 석축 윤곽을 바탕으로 만든 기술적 적응입니다. 기존 원본의 그림자라고 주장하지 않으며 단색 RGB·22% 알파·변위·수면 제한을 manifest에 기록합니다. 마당 잔디는 원본 RGB를 유지하고 비직사각형 가장자리 알파를 별도로 조정합니다.

이 디렉터리에는 재현 코드·메타데이터·해시·검수 텍스트만 있습니다. 라이선스 원본 또는 파생 PNG, bundle, 실행 HTML, ZIP은 포함하지 않습니다. 비공개 소유자 검수용 실행본과 원본 소재는 별도로 필요합니다.

## 변경 범위

- 기존 다리의 석축 구조와 수면 접촉, 실제 통행·가림 검사. 물 아래로 걷는 기능을 추가한 것으로 처리하지 않습니다.
- 기존 원본 잔디의 두 층과 풀·덤불 군집, 짧은 울타리를 이용한 집 주변 배치. 길·문·기존 작물을 보호합니다.
- 다섯 작은 실내의 떠 있는 출구 문 그림을 없애고 기존 문턱과 출구 포털을 유지합니다. 여관·주거지의 산업 화로와 부자연스러운 프레임을 제거하며 가구를 용도와 통행에 맞춥니다. 작업장 화로와 도구는 보존합니다.

정식 C-LAND의 밭 렌더러 경계 또는 고정 관목 점유 결함을 수정했다고 주장하지 않습니다. 이번 후보에서 확인한 기능, 공식 에디터/게임 기능, 시각 검수와 사용자 승인은 별개입니다. 정식 에디터는 물 위 오브젝트를 거부하고 다리 통행면 도구가 없으므로 후보 확장은 정식 호환성 검증을 대신하지 못합니다.

## 필요한 비공개 입력

`private-input-contract.json`에 모든 입력의 SHA256과 위치가 있습니다.

1. 동결한 V6 비공개 ZIP 또는 V6 폴더의 일곱 파일: bundle, runtime, 빈 실행 템플릿, 퀘스트 연결 코드 두 개, 외부 문 계약, 배치 변경 manifest.
2. 실제 원본 A01 `TX Struct.png`, A01 `TX Tileset Wall.png`, A04 `Floors_Tiles.png`.

다른 파일을 대신 찾는 숨은 fallback이나 원본 다운로드는 없습니다. SHA가 다르거나 파일이 없으면 생성 전에 실패합니다. 원본 파일은 읽기만 하고 새 `--work-root`에 검증한 사본을 만듭니다. 소유자가 합법적으로 확보한 원본을 공개하거나 재배포하지 마세요.

## 로컬 재현

Python과 `requirements.txt`의 Pillow·NumPy가 필요합니다. 유료 API나 이미지 생성 API를 사용하지 않습니다.

```sh
python reproduce_oakvalley_depth_v7.py \
  --base-v6-private-zip "/private/Oakvalley-V6-Private.zip" \
  --a01-struct-png "/private/A01/Texture/TX Struct.png" \
  --a01-wall-png "/private/A01/Texture/TX Tileset Wall.png" \
  --a04-floors-png "/private/A04/Floors_Tiles.png" \
  --work-root "../private-v7-rebuild"
```

V6 폴더를 사용할 때는 `--base-v6-private-zip` 대신 `--base-v6-dir "/private/oakvalley_v6"`를 지정합니다. 기존 디렉터리를 work-root로 지정하면 실패합니다. 생성 결과는 `private-v7-rebuild/oakvalley_v7/`에만 저장됩니다.

재현기는 `expected-builder-outputs.json`의 모든 출력 해시와 파일 집합, 입력 보존을 대조합니다. 그 결과는 생성 폴더의 `qa/reproduction-report.json`에 남습니다. 원본 PNG 없이 공개 저장소만 내려받아 실행할 수 있는 게임 배포본은 아닙니다.

## 검수 범위

최종 상태와 남은 한계는 `candidate-status.json` 및 `qa/`의 근거를 확인합니다. 실제 JS와 PNG를 사용하는 Canvas 검수, 실제 키 입력/포털 동작, 독립 시각 검수, 사용자 승인 여부를 각각 기록합니다. 자체 검사 통과는 사용자 승인이나 상용 품질 확정을 뜻하지 않습니다. 앉기·취침·실내 요리·생활 시뮬레이션은 추가하지 않았습니다.

작업 임대는 GitHub 이슈 #22에서 공유하며 Codex 세션을 직접 실행하거나 대화했다고 주장하지 않습니다. 기존 맵 제작 예약 중단과 별도 캐릭터 검수 범위는 유지합니다.

## Google 인계와 후속 작업

사용자의 후속 지시로 **만든 맵 파일과 Google이 해야 할 일을 정리하여 전달하는 범위**는 보류를 해제했습니다. 직접 Google에 접속하거나 자동 적용하라는 요청으로 해석하지 않습니다. ZIP 수신이 불가능했던 조건에 맞춰 `Dungeon-Guild-Maps-V7.json`과 `Google-Map-Tasks.md` 두 파일을 소유자에게 준비했습니다. 맵 JSON에는 외부 14개와 실내 7개, PNG 438키(서로 다른 PNG 바이트 370개), 현재 실행 코드와 계약이 있습니다. 438개 신규 에셋을 제작했다는 뜻이 아닙니다. 공개 저장소에는 이미지가 포함된 인계 JSON을 올리지 않습니다.

현재 맵의 시각적 완성도는 사용자 승인을 받지 못했습니다. Google 작업 목록은 시각 개선 우선 작업, 기존 게임 연결에 필요한 작업, 보존할 데이터·기능을 구분합니다. Google 환경에서의 실제 적용·실행·저장 검수는 별도의 근거가 필요하며 파일 준비를 적용 완료로 처리하지 않습니다. GPT는 별도 후보에서 공간·가구·식생 개선을 계속하고, Codex 담당 공식 에디터/C-LAND 구현과 보고된 결함의 우선 수정 범위를 침범하지 않습니다. 정식 main 병합과 사용자 시각 승인은 여전히 별도입니다.

`delivery/google-map-handoff-validation.json`은 실제로 쓴 JSON을 다시 읽어 PNG 438키와 출입 링크 40개를 확인하고, 내장 런타임으로 조립한 HTML이 검수용 HTML과 바이트 일치함을 기록합니다. 파일 무결성 검사이며 Google 적용이나 브라우저 검사가 아닙니다. `Google-Map-Tasks.md`에는 공식 연결 규칙 문서와 개발 커뮤니티의 경험을 구분한 제작 팁이 포함되어 있습니다.

`build_google_map_handoff_v7.py`는 별도 인계 패키징 코드입니다. 위 17출력 지도 재현기와 달리 소유자의 기존 `project/data/region-plan.json`, `project/data/world-topology-v3.json`, `project/asset-catalog/ASSET-LICENSES.md`, `oakvalley_coherence_research/GRAPHICS-STANDARD.snapshot.md`와 최종 검수 보고서, 패키징 HTML도 필요합니다. 이 파일들을 가진 비공개 작업 루트에서만 실행하며, 공개 저장소가 원본이나 인계 맵을 제공한다고 주장하지 않습니다. 공개 `delivery/`에는 전달 파일의 해시와 검사 결과만 있습니다.
