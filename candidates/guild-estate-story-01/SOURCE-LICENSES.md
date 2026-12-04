# 원본 사용 근거

사용자가 직접 제공한 8개 원본 ZIP을 SHA-256으로 대조했다. 이번 지도는 A01/A02/A04만 사용하며, 유료 API·이미지 생성·AI 학습·외부 이미지 생성 입력을 사용하지 않았다.

| 원본 | 실제 사용 | 확인한 이용 조건/근거 |
|---|---|---|
| Cainos Pixel Art Top Down Basic | 잔디·석재 길·나무·덤불·잡초·돌·돌 의자 | 공식 페이지: 무료/상업 프로젝트 사용, 수정, 무표기 가능; 원본 재배포/재판매 금지 |
| Cainos Pixel Art Platformer Village Props | 탑다운에 맞는 우물·게시판·수레·나무통·목재·들풀 | 공식 페이지: 무료/상업 프로젝트 사용, 수정, 무표기 가능; 원본 재배포/재판매 금지 |
| Anokolisa Pixel Crawler Free Pack Exterior 0.1 | 본관 원본 모듈·그림자 | 사용자 ZIP 내부 `Pixel Crawler - Free Pack/Terms.txt` 1·2·3·4항: 무표기·변경·상업 프로젝트 사용 가능; 에셋 자체 판매 불가 |

공식 출처:

- https://cainos.itch.io/pixel-art-top-down-basic
- https://cainos.itch.io/pixel-art-platformer-village-props
- https://anokolisa.itch.io/free-pixel-art-asset-pack-topdown-tileset-rpg-16x16-sprites

각 ZIP의 SHA-256과 각 출력 PNG의 crop·SHA는 `source-provenance.json`에 기록했다. 사용자 기존 주인공 `public/assets/sd_sprites/npc_manager.png`는 기존 게임의 승인 원본을 수정하지 않고 재사용했으며 외부 팩 캐릭터로 교체하지 않았다.

A03 Bluexel, A06 아이콘은 이번 맵에서 미사용. A05 CraftPix는 기존 AI 관련 제한에 따라 제외. A07/A08 Zerie는 후속 캐릭터 범위로 보류했다.

이 패키지는 같은 사용자의 비공개 개발·검수용이다. 공개 GitHub/CDN/artifact에는 이미지·ZIP·이미지 base64가 담긴 HTML/bundle을 올리지 않는다. 상업 게임 실행물 배포와 추출 가능한 원본 에셋 배포는 별도이므로, 정식 배포 전에 해당 방식의 약관을 다시 확인한다.
