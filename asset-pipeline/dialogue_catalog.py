"""Preserve the catalog's asset IDs while adding dialogue expressions and staff."""
import json
from pathlib import Path

STAFF = json.loads(Path(__file__).with_name("staff.json").read_text(encoding="utf8"))
COMMON = {
    "neutral": "기본", "gentle-smile": "가벼운 미소", "broad-laugh": "활짝 웃음",
    "surprise": "놀람", "flustered": "당황", "angry": "화남", "dissatisfied": "불만",
    "sad": "슬픔", "shy": "부끄러움", "serious": "진지함", "thoughtful": "고민",
    "tired": "피곤함", "bewildered": "어이없음", "confident": "자신감", "moved": "감동",
}
LEGACY = (
    "neutral", "gentle-smile", "surprise", "flustered", "thoughtful", "angry",
    "broad-laugh", "sad", "wink",
)
SPECIAL = {
    "marta": {"ears-up": "귀를 쫑긋", "ears-down": "축 늘어진 귀"},
    "lilith": {"mischievous": "장난스러운 표정", "demon-poise": "자신만만한 자세"},
    "belpina": {"relaxed-smile": "여유로운 미소", "teasing": "능청스러운 표정"},
    "bram": {"hearty-laugh": "호탕한 웃음", "show-muscles": "팔 근육 자랑"},
    "kyle": {"adjust-glasses": "안경 고쳐 쓰기", "sweat-after-mistake": "실수 뒤 식은땀"},
    "ethan": {"sigh": "한숨", "resignation": "체념", "absurdity": "황당함", "deadpan": "무표정"},
}
DIRECTIONS = {"down": "정면", "left": "좌측", "up": "후면", "right": "우측"}
DAILY = {
    "sit": ("앉기", 4), "seated": ("착석 유지", 4), "stand": ("일어서기", 4),
    "eat": ("식사", 6), "drink": ("음주", 6), "read": ("독서", 4), "sleep": ("수면", 4),
    "wake": ("기상", 4), "carry": ("운반", 4), "deliver": ("물건 전달", 4),
    "talk": ("대화 및 손짓", 4), "clean": ("청소 및 정리", 4),
}

def character_name(char):
    if char in STAFF:
        return STAFF[char]["name"]
    group, suffix = char.rsplit("-",1) if "-" in char else (char,"")
    labels = {"adventurer":"모험가", "monster":"몬스터", "secretary":"비서 후보"}
    return f"{labels[group]} {int(suffix)}" if group in labels and suffix.isdigit() else char


def expand_catalog(rows):
    expanded = []
    assigned = {}
    characters = {key: data["name"] for key, data in STAFF.items()}
    retired = set()
    for original in rows:
        row = dict(original)
        row.pop("hold", None)
        key = row["id"]
        if key.endswith("-run-review") or key == "crop-species-review":
            retired.add(key)
            continue
        if row.get("character") in STAFF:
            row["species"] = STAFF[row["character"]]["species"]
        if row["kind"] == "portrait":
            char = row.get("character") or key.split("-portrait", 1)[0]
            number = key.rsplit("-", 1)[-1]
            expression = row.get("expression") or (
                LEGACY[int(number)-1] if number.isdigit() and 1<=int(number)<=len(LEGACY) else "neutral"
            )
            row.update(character=char,expression=expression)
            assigned.setdefault(char, set()).add(expression)
            characters.setdefault(char, character_name(char))
        expanded.append(row)

    existing = {row["id"] for row in expanded}

    def add(category, key, title, count, kind, size, **fields):
        if key in existing:
            return
        expanded.append(dict(id=key,category=category,title=title,frames=count,kind=kind,
                             interaction=False,size=size,**fields))
        existing.add(key)

    for char,name in characters.items():
        supplementary = COMMON | SPECIAL.get(char,{})
        occupied = assigned.setdefault(char,set())
        for expression,label in supplementary.items():
            if expression not in occupied:
                add("초상화",f"{char}-portrait-{expression}",f"{name} · {label}",1,"portrait",[512,512],
                    character=char,expression=expression,
                    **({"species": STAFF[char]["species"]} if char in STAFF else {}))
                occupied.add(expression)

    for char in ("marta","lilith","ethan"):
        name = characters[char]
        species = STAFF[char]["species"]
        for direction,display in DIRECTIONS.items():
            add("주요 등장인물",f"{char}-static-{direction}",f"{name} {display} 정지",1,"sprite",[96,96],
                character=char,direction=direction,action="static",species=species)
            for action,label,count in (("idle","대기",4),("walk","걷기",6)):
                add("공통 생활 애니메이션",f"{char}-{action}-{direction}",f"{name} {display} {label}",count,
                    "animation",[96,96],character=char,direction=direction,action=action,species=species)
        for action,(label,count) in DAILY.items():
            add("공통 생활 애니메이션",f"{char}-{action}",f"{name} {label}",count,"animation",[96,96],
                character=char,direction="left",action=action,species=species)

    for char in STAFF:
        if f"{char}-run-review" in retired or char in {"marta","lilith","ethan"}:
            for direction,display in DIRECTIONS.items():
                add("공통 생활 애니메이션",f"{char}-run-{direction}",f"{characters[char]} {display} 달리기",6,
                    "animation",[96,96],character=char,direction=direction,action="run",
                    species=STAFF[char]["species"],integration="게임에서 달리기 속도·사용 여부 검증 필요")

    if "crop-species-review" in retired:
        for crop,label in (("wheat","밀"),("carrot","당근"),("turnip","순무")):
            for phase,step in (("seedling","새싹"),("growing","성장"),("harvest","수확")):
                add("농장 및 목장",f"crop-{crop}-{phase}",f"{label} · {step}",1,"sprite",[32,32],
                    crop=crop,growthStage=phase,integration="게임에서 작물 목록과 성장 시간 검증 필요")
    return expanded

PORTRAIT_BACKGROUNDS = {
    "adventurer-02": "모험가 2 · 엘프 길잡이 길목 쉼터 배경",
    "secretary-03": "비서 후보 3 · 길드 경로 기록실 배경",
    "adventurer-04": "모험가 4 · 약초 건조 처마 배경",
    "adventurer-01": "모험가 1 · 길목 초소 배경",
    "adventurer-03": "모험가 3 · 작업 물품 전달소 배경",
    "secretary-01": "비서 후보 1 · 길드 면담실 배경",
    "secretary-02": "비서 후보 2 · 길드 물품 기록실 배경",
    "ethan": "에단 · 길드 물품 준비실 배경",
    "player": "주인공 · 야간 집무실 배경",
    "bram": "브람 · 수리 작업대 배경",
    "kyle": "카일 · 길드 기록실 배경",
    "belpina": "벨피나 · 지하 길드 휴게실 배경",
    "elena": "엘레나 · 길드 접수대 배경",
    "lilith": "리리스 · 계약 문서고 배경",
    "sophia": "소피아 · 안내 접수처 배경",
    "marta": "마르타 · 숲길 창가 게시대 배경",
}


def portrait_background_rows():
    return [
        dict(id=f"{character}-dialogue-background", category="초상화", title=title,
             frames=1, kind="portrait-background", size=[512, 512],
             interaction=False, character=character)
        for character, title in PORTRAIT_BACKGROUNDS.items()
    ]


def dialogue_manifest(items):
    characters = {}
    for item in items:
        if item["kind"] != "portrait" or not item.get("expression"):
            continue
        char, expression = item["character"], item["expression"]
        entry = characters.setdefault(char, {
            "name": character_name(char),
            "expressions": {},
        })
        expressions = entry["expressions"]
        if expression in expressions:
            raise ValueError(f"Duplicate portrait identity: {char}/{expression}")
        available = item["status"] == "complete"
        value = {"assetId": item["id"], "available": available}
        if available:
            value["image"] = f"assets/{item['id']}/{item['files']['pngs'][0]}"
            if item.get("portraitCrop"):
                value["crop"] = item["portraitCrop"]
        expressions[expression] = value
    for item in items:
        if item["kind"] != "portrait-background" or item["status"] != "complete":
            continue
        entry = characters.get(item["character"])
        if entry is not None:
            entry["background"] = {
                "assetId": item["id"],
                "image": f"assets/{item['id']}/{item['files']['pngs'][0]}",
                "size": item["size"],
                "drawOrder": ["background", "portrait"],
            }
    return {
        "version": 1,
        "commonExpressions": COMMON,
        "size": [512,512],
        "origin": "top-left",
        "alignment": "bottom-center",
        "composition": "head-through-natural-waist",
        "fallback": {"expression": "neutral", "requireAvailable": True},
        "consumers": ["dialogue","secretary"],
        "characters": characters,
    }
