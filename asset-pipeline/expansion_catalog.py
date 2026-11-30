"""Apply the scoped graphical additions without replacing any catalog rows."""
import json
from pathlib import Path

BACKLOG = Path(__file__).with_name("expansion-art.json")


def apply_expansion(rows):
    if not BACKLOG.is_file():
        return rows
    existing = {row["id"]: row for row in rows}
    additions = []
    for item in json.loads(BACKLOG.read_text(encoding="utf-8"))["items"]:
        row = dict({"frames": 1, "kind": "sprite", "interaction": False}, **item,
                   integration="개별 제작 규격을 적용했으며 실제 게임 배치와 연결은 미검증")
        key = row["id"]
        if key not in existing:
            additions.append(row)
            existing[key] = row
        elif existing[key] != row:
            raise ValueError(f"Expansion ID already has a different definition: {key}")
    return [*rows, *additions]
