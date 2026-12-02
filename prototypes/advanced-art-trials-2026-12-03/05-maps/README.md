# 5. 같은 아틀라스로 조립한 두 숲

- 자작나무 갈림길 [기본 화면](birch-crossing-game.png) · [가림 확대](birch-crossing-occlusion.png) · [맵 JSON](birch-crossing.json)
- 연못 순환로 [기본 화면](pond-loop-game.png) · [가림 확대](pond-loop-occlusion.png) · [맵 JSON](pond-loop.json)
- [공용 아틀라스](shared-atlas.png) · [타일 비트 마스크](atlas-manifest.json) · [자동 검수](validation.json)

두 맵은 각각 26×17칸입니다. 타일 규칙을 먼저 만든 뒤 좌표에 배치했고, 38종을 두 맵에서 함께 썼습니다. 각 맵의 인접 변 841개 모두 픽셀이 동일합니다. 길 타일 141개와 139개는 각 맵에서 하나로 이어집니다. 엘레나가 나무 뒤에서 먼저 그려지는 것을 실제 엔진 순서에서 확인했습니다. 새 지형에서 AI 경로 탐색과 상호작용 트리거는 시험하지 않았습니다.
