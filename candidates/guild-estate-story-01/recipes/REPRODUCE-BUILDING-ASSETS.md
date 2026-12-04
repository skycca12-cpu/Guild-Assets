# 길드 부지 본관·소품 원본 재현 절차

이 문서는 사용자 전용 원본 에셋에서 후보 PNG를 다시 만드는 절차다. 최종 동결한 PNG/JSON은 이번 이식성 수정에서 다시 생성하지 않았다. 아래 제작 명령을 직접 실행하면 해당 후보 출력이 다시 생성되므로, 보관 중인 승인본 대신 별도 복제 작업 공간에서 실행한다.

## 작업 공간과 필요한 스크립트

작업 공간은 `GUILD_ESTATE_WORKSPACE` 환경변수를 우선 사용한다. 변수가 없으면 각 스크립트 파일의 `__file__.parents[1]`, 즉 `building_work` 디렉터리의 부모를 사용한다. 현재 터미널 작업 디렉터리에는 의존하지 않는다.

아래 네 Python 파일을 같은 `building_work` 폴더에 둔다.

- `source_inputs.py`: 입력 SHA 검증과 필요한 원본 PNG의 안전한 추출.
- `build_assets.py`: 본관 1개와 Cainos 소품 6개.
- `extract_undergrowth.py`: 하층식생 추가 후보 7개.
- `build_shadow.py`: 본관 접지 그림자 후보 1개와 적용 비교. 먼저 `build_assets.py`가 만든 본관 PNG/메타데이터가 있어야 한다.

기본 디렉터리는 다음과 같다.

| 위치 | 용도 |
|---|---|
| `project/local-only/` | 사용자가 제공한 원본 ZIP. 파일명이나 내용을 변경하지 않는다. |
| `building_work/A02/` | 검증 후 필요한 A02 원본 시트만 추출하는 위치. |
| `building_work/A04/` | 검증 후 필요한 A04 원본 시트만 추출하는 위치. |
| `candidate/building-assets/` | 후보 PNG, 메타데이터 및 그림자 검사 결과. |

제작에 사용한 환경은 **Python 3.12.16 / Pillow 13.0.0**이다. 픽셀 조립 규칙은 환경 경로와 무관하다. PNG 인코더 또는 Pillow 버전이 바뀌면 동일 픽셀이라도 파일의 바이트 SHA가 달라질 수 있으므로 바이트 단위 재현에는 같은 버전을 사용한다. 검사 미리보기의 기본 글꼴 역시 Pillow 버전에 영향을 받을 수 있다.

## 원본 ZIP 식별

ZIP은 파일명이 아니라 SHA-256으로 찾는다. 이름 인코딩이 깨진 상태여도 원본 내용이 같으면 사용할 수 있다. 네 스크립트는 ZIP을 이동·수정·이름 변경하지 않고 읽기만 한다.

| 팩 | 원본 ZIP SHA-256 |
|---|---|
| A02 Cainos Village Props | `844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59` |
| A04 Pixel Crawler Free Pack Exterior 0.1 | `d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b` |

원본 ZIP을 기존 `project/local-only/`에 그대로 둔다. `source_inputs.py`는 먼저 추출돼 있는 원본 PNG의 SHA를 확인한다. 모두 일치하면 파일을 쓰지 않는다. 필요한 PNG가 없거나 SHA가 다르면 같은 위치의 ZIP 중 위 SHA와 일치하는 원본을 찾고, 아래 멤버만 읽어 `building_work/A02/` 또는 `building_work/A04/`에 추출한다. ZIP 전체를 무조건 해체하지 않으며 다른 팩을 섞지 않는다.

| 팩 | ZIP 내부 파일 | 원본 PNG SHA-256 |
|---|---|---|
| A02 | `Textures/TX Village Props.png` | `e6e0ffebc06db80292da91387ea369507426043fbaaf027b32cbc53d3f7064ec` |
| A04 | `Pixel Crawler - Free Pack/Environment/Structures/Buildings/Roofs.png` | `2e1ab98c501a4d711ae998933d05f586f72444abb790377cab7d268caea63b07` |
| A04 | `Pixel Crawler - Free Pack/Environment/Structures/Buildings/Walls.png` | `e4af432e12f09226b8acaaa3f5b0230790a2f6c156a598c03b157a8f5d92b1a9` |
| A04 | `Pixel Crawler - Free Pack/Environment/Structures/Buildings/Props.png` | `d8dacb0e07d83f74ae4ccbcc70f7a61aad57042ffa17fde55df8d3a2f5dc0e2a` |
| A04 | `Pixel Crawler - Free Pack/Environment/Structures/Buildings/Shadows.png` | `38fc6615b67e85ea167c3375ee84bb7559a091a37f307f0e191dd7670ee033c0` |
| A04 | `Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png` | `44259a988c5f5b83ca0f15fb980a30d2f44e50e86f486df0b8ae6e68ed8bb65b` |

일치하는 원본이 없으면 필요한 SHA와 경로를 포함한 오류로 중단한다. 네트워크 다운로드, 대체 에셋, 생성 그림으로 대신하지 않는다. 원본과 파생 PNG를 공개 저장소·CDN·공개 artifact에 업로드하는 과정은 없다.

## 실행 순서

작업 공간 루트에서 원본만 검증하거나 필요한 시트를 추출하려면 다음을 실행한다. 후보 PNG/JSON은 생성하지 않는다.

```bash
python building_work/source_inputs.py
```

원본 검증 후 후보 아트를 다시 생성할 때만 아래 순서로 실행한다.

```bash
python building_work/build_assets.py
python building_work/extract_undergrowth.py
python building_work/build_shadow.py
```

세 제작 스크립트는 각각 필요한 원본을 자동 검증한다. 따라서 별도 수동 이미지 준비 단계는 없다. `build_assets.py`의 지붕 alpha 연결요소 분리도 원본 `Roofs.png`에서 실행 중 계산한다. `A04_roofisolated.png` 같은 임시 전처리 파일을 요구하지 않는다.

A02 원본 PNG는 그대로 저장하고 런타임에서 32 원본px→16 논리px로 표시한다. A04는 원본 16px를 그대로 사용한다. 생성된 세 메타데이터 파일의 source rect, 본관 parts, 그림자 moduleParts에 실제 원본 crop과 배치 위치가 기록된다. 경로의 구분자는 JSON에서 `/`로 고정하고 텍스트 인코딩은 UTF-8로 명시했다.

## 이번 수정의 검증 범위

스크립트의 경로 해석, Python 문법, 기존 추출 입력의 SHA를 확인했다. 제작 함수는 실행하지 않았으며 동결된 후보 폴더의 **PNG/JSON 20개 SHA-256이 수정 전후 동일**함을 확인했다. 후보의 시각 상태, 기능 검수 상태, 사용자 승인 상태는 이번 수정으로 바뀌지 않는다.
