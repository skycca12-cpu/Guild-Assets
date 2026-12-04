# 이번 세계 후보의 원본 사용 근거

2026-12-04 사용자 기준으로 공식 배포 페이지를 다시 읽고, 사용자가 제공한 실제 원본 ZIP을 SHA-256으로 확인했습니다. 이번 후보는 A01~A04의 실제 PNG와 기존 게임 PNG를 재사용합니다. 신규 원화 생성, 유료 API, AI 학습, 외부 이미지 생성 입력은 사용하지 않았습니다.

| 원본 | 이번 사용 범위 | 확인한 조건과 1차 출처 |
|---|---|---|
| A01 Cainos Top Down Basic | 기존 길드의 지면/수목, 석주·석문·유적·제단 원본 | 무료·상업 프로젝트 사용과 수정, 무표기 사용 가능. 원본 재배포·재판매 금지. [공식 페이지](https://cainos.itch.io/pixel-art-top-down-basic), Licence 항목. |
| A02 Cainos Village Props | 탑다운에 맞는 우물·수레·게시판·차양·덤불과 생활 소품 | 무료·상업 프로젝트 사용과 수정, 무표기 사용 가능. 원본 재배포·재판매 금지. [공식 페이지](https://cainos.itch.io/pixel-art-platformer-village-props), Licence 항목. |
| A03 Bluexel TopDown Environments | 초원과 새 지역의 잔디·길·물·절벽·경계·식생 | 개인/상업 사용과 수정, 무표기 사용 가능. 에셋 재판매와 인쇄물/물리 제품 사용 금지. [공식 페이지](https://bluexel.itch.io/free-topdown-environment-pixelart-tileset), Licence 항목. |
| A04 Anokolisa Pixel Crawler Free Pack | 건물 원본 모듈·그림자·수목 상태·암석·실내 가구·연금술 책상 | 무료 배포는 [공식 페이지](https://anokolisa.itch.io/free-pixel-art-asset-pack-topdown-tileset-rpg-16x16-sprites)에서 확인. 실제 ZIP 안 `Pixel Crawler - Free Pack/Terms.txt` 1~4항은 무표기/변경/상업 프로젝트 사용을 허용하고 에셋 자체 판매를 제한합니다. |

A04 실제 `Terms.txt` SHA-256: `1d3e08e2ded4b14b716d8fdd60270ce653deac35e8e3231c7b15d46d4a1822b0`. 각 ZIP의 해시와 사용한 원본 파일/크롭/원본 픽셀 해시는 `INPUTS.json` 및 `source-provenance.json`에 기록했습니다.

기존 게임의 주인공·엘레나 승인 시트·벨피나·모험가·리치·기존 실내 PNG는 해당 사용자가 제공한 프로젝트에서 그대로 읽었습니다. 해당 원본의 별도 재배포 허락을 얻었다는 뜻이 아닙니다. 승인된 주인공/엘레나 원본을 덮어쓰지 않았으며 신규 캐릭터 원화 작업도 하지 않았습니다. 드워프 등 기존 임시 매핑과 리치의 해상도 제한은 최종 원화 승인과 구분합니다.

A05 CraftPix는 사용자 지정 AI 관련 제한으로 사용하지 않습니다. A07/A08 Zerie는 별도 캐릭터 범위로 보류했고, A06 아이콘은 이번 지도에서 사용하지 않았습니다. 사용자 요청은 8종 제공 원본의 적합한 활용이며, 모든 팩을 억지로 한 화면에 넣거나 사용하지 않은 팩을 사용했다고 기록하지 않습니다.

이 저장소 후보에는 코드와 출처 메타데이터만 넣습니다. 원본·크롭 PNG, ZIP, 이미지 base64가 든 HTML/bundle은 소유자의 로컬 검수 출력으로만 생성합니다. 공개 GitHub/CDN/artifact에는 업로드하지 않습니다.
