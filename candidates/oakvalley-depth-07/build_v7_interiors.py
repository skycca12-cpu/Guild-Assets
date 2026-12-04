"""Bounded V7 interior layout repair using the existing V6 A04 sprite bytes.

The API mutates only the five Oakvalley interior region dictionaries and writes
an explicit delta manifest. It never paints, crops, recolors or replaces a PNG.
The original room floors, collision void, characters and portal coordinates
remain unchanged. No sitting/sleeping or household mechanics are introduced.
"""
from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path

SCOPE = "WORLD-OAKVALLEY-DEPTH-07"
ROOMS = (
    "oakvalley_inn_interior",
    "oakvalley_shop_interior",
    "oakvalley_workshop_interior",
    "oakvalley_home_west_interior",
    "oakvalley_home_south_interior",
)
FLOORS = {
    "oakvalley_inn_interior": {"x": 608, "y": 496, "w": 224, "h": 176},
    "oakvalley_shop_interior": {"x": 624, "y": 528, "w": 192, "h": 144},
    "oakvalley_workshop_interior": {"x": 624, "y": 528, "w": 192, "h": 144},
    "oakvalley_home_west_interior": {"x": 640, "y": 544, "w": 160, "h": 128},
    "oakvalley_home_south_interior": {"x": 640, "y": 544, "w": 160, "h": 128},
}


def digest(value):
    if not isinstance(value, bytes):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(value).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rects(obj, asset):
    size, pivot = asset["logicalSize"], asset["pivot"]
    visual = {"x": obj["x"] - pivot["x"], "y": obj["y"] - pivot["y"], "w": size["w"], "h": size["h"]}
    collision = []
    if obj.get("solid", True):
        for box in asset.get("collisionByDirection", {}).get(obj.get("direction", "S"), []):
            collision.append({"x": obj["x"] + box["offsetX"], "y": obj["y"] + box["offsetY"], "w": box["w"], "h": box["h"]})
    return visual, collision


def apply_interiors(world: dict, root: Path, out: Path) -> dict:
    """Apply the bounded layout in-place and return/write interiors-manifest.json.

    The caller owns the candidate world and runtime packaging. ``root`` is an
    explicit workspace/reproduction root; no absolute source paths are needed.
    ``out`` receives text evidence only. The world image mapping is immutable.
    """
    root, out = Path(root).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    regions = world["regions"]
    before = {rid: copy.deepcopy(regions[rid]) for rid in ROOMS}
    image_hash = digest(world["images"])
    protected_regions = {rid: digest(r) for rid, r in regions.items() if rid not in ROOMS}
    protected_top = {key: digest(value) for key, value in world.items() if key not in ("regions", "images")}
    pool = {}
    provenance = {}
    for region in regions.values():
        for asset in region["assets"]:
            pool.setdefault(asset["id"], asset)
        for item in region.get("provenance", []):
            provenance.setdefault(item.get("assetId"), item)

    def objects(rid):
        return regions[rid]["document"]["objects"]

    def one(rid, aid, index=0):
        matches = [o for o in objects(rid) if o["assetId"] == aid]
        if index >= len(matches):
            raise ValueError(f"Missing expected original object: {rid}/{aid}/{index}")
        return matches[index]

    def ensure(rid, aid):
        asset = pool[aid]
        assert asset["source"]["pack"] == "A04", (rid, aid, "A04 original required")
        assert not asset.get("sourceRGBChanged", False)
        assert not asset.get("sourceAlphaChanged", False)
        if not any(a["id"] == aid for a in regions[rid]["assets"]):
            regions[rid]["assets"].append(copy.deepcopy(asset))
            if aid in provenance:
                regions[rid].setdefault("provenance", []).append(copy.deepcopy(provenance[aid]))
        return asset

    def remove(rid, predicate):
        chosen = [o for o in objects(rid) if predicate(o)]
        ids = {o["instanceId"] for o in chosen}
        regions[rid]["document"]["objects"] = [o for o in objects(rid) if o["instanceId"] not in ids]
        for iid in ids:
            regions[rid]["interactions"].pop(iid, None)
        return chosen

    def move(rid, aid, x, y, index=0, replacement=None):
        obj = one(rid, aid, index)
        obj["x"], obj["y"] = x, y
        if replacement:
            asset = ensure(rid, replacement)
            obj["assetId"], obj["assetVersion"] = replacement, asset["version"]
            obj["label"] = asset["name"]
            obj["layerGroup"] = asset["layerGroup"]
        return obj

    def text(rid, obj, value):
        current = regions[rid]["interactions"].get(obj["instanceId"])
        assert current and current["kind"] == "inspect"
        current["text"] = value

    def zone(label, x, y, w, h):
        return {"label": label, "bounds": {"x": x, "y": y, "w": w, "h": h}}

    # Detach the invisible routing endpoint before removing its visual parent.
    # The runtime otherwise removes a portal whose bound parent is missing.
    for rid in ROOMS:
        removed = remove(rid, lambda o: o["assetId"] == "ovi3_exit_door")
        assert len(removed) == 1, (rid, "Expected one original floating door")
        ids = {o["instanceId"] for o in removed}
        regions[rid]["portalBindings"] = [b for b in regions[rid].get("portalBindings", []) if b["parentInstanceId"] not in ids]

    for rid in (ROOMS[0], ROOMS[3], ROOMS[4]):
        remove(rid, lambda o: o["assetId"] in ("ovi3_brick_furnace", "ovi3_rug_small"))

    west = "oakvalley_home_west_interior"
    move(west, "ovi3_wares_shelf", 768, 584)
    move(west, "ovi4_wood_water_bucket", 784, 608)
    move(west, "ovi3_dining_set", 680, 648)
    # Both original south-facing seats occupy the north edge of the table.
    move(west, "ovi3_chair", 664, 630, replacement="ovi3_chair_small")
    move(west, "ovi3_chair_small", 688, 630, index=1)
    text(west, one(west, "ovi3_bed_single"), "벽 쪽에 놓은 작은 침상입니다.")
    text(west, one(west, "ovi3_dining_set"), "두 사람이 나란히 쓸 수 있는 작은 생활 식탁입니다.")
    regions[west]["qa"]["waypoints"].pop("kitchen", None)
    regions[west]["qa"]["waypoints"]["household_storage"] = {"x": 768, "y": 604}
    regions[west]["livingZones"] = {
        "sleep": zone("북서쪽 벽에 붙인 침상", 648, 552, 40, 64),
        "storage": zone("북동쪽 생활용품 선반과 물통", 744, 552, 48, 64),
        "dining": zone("같은 방향 의자와 앞쪽 통행이 가능한 식탁", 648, 614, 64, 44),
        "entry": zone("문턱에서 이어지는 중앙 통로", 712, 608, 24, 64),
    }

    south = "oakvalley_home_south_interior"
    move(south, "ovi3_wares_shelf", 672, 584)
    move(south, "ovi3_reading_desk", 760, 648)
    remove(south, lambda o: o["assetId"] == "ovi3_chair")
    move(south, "ovi3_chair_small", 760, 630)
    text(south, one(south, "ovi3_bed_wide"), "벽 쪽의 넓은 침구와 생활용품 선반입니다.")
    regions[south]["qa"]["waypoints"].pop("hearth", None)
    regions[south]["qa"]["waypoints"]["household_storage"] = {"x": 672, "y": 604}
    regions[south]["livingZones"] = {
        "sleep": zone("북동쪽 침상", 744, 552, 48, 64),
        "storage": zone("북서쪽 생활용품 수납", 648, 552, 48, 48),
        "reading": zone("의자 한 개와 앞쪽 통행이 가능한 독서 자리", 728, 614, 64, 44),
        "entry": zone("문턱에서 이어지는 중앙 통로", 704, 608, 32, 64),
    }

    inn = "oakvalley_inn_interior"
    remove(inn, lambda o: (o["assetId"] == "ovi3_wall_side" and o["x"] in (675.5, 739.5)) or (o["assetId"] == "ovi3_wall_cutaway" and o["y"] == 592))
    move(inn, "ovi3_chest", 664, 552)
    move(inn, "ovi3_leaf_pot", 656, 584)
    move(inn, "ovi3_leaf_pot", 816, 560, index=1)
    move(inn, "ovi4_wood_water_bucket", 800, 568)
    move(inn, "ovi3_reading_desk", 792, 600)
    move(inn, "ovi3_stool", 784, 576)
    move(inn, "ovi3_dining_set", 656, 632)
    move(inn, "ovi3_chair", 640, 608, replacement="ovi3_chair_small")
    move(inn, "ovi3_chair_small", 664, 608, index=1)
    pantry = ensure(inn, "ovi3_pantry")
    objects(inn).append({"instanceId": "ov7_inn_household_pantry", "assetId": pantry["id"], "assetVersion": pantry["version"], "x": 784, "y": 544, "z": 0, "direction": "S", "layerGroup": pantry["layerGroup"], "solid": True, "state": "candidate", "label": pantry["name"]})
    text(inn, one(inn, "ovi3_bed_single", 0), "북쪽 벽에 놓은 첫 번째 숙박 침상입니다.")
    text(inn, one(inn, "ovi3_bed_single", 1), "침구를 정돈한 두 번째 숙박 침상입니다.")
    regions[inn]["qa"]["waypoints"].pop("hearth", None)
    regions[inn]["qa"]["waypoints"].update({"common_table": {"x": 696, "y": 632}, "service_counter": {"x": 752, "y": 600}, "household_storage": {"x": 784, "y": 552}})
    regions[inn]["livingZones"] = {
        "guest_beds": zone("벽을 세우지 않은 두 숙박 침상", 616, 504, 112, 88),
        "guest_storage": zone("침상 사이 보관함", 648, 520, 32, 40),
        "service_storage": zone("식기 수납과 물통", 760, 512, 64, 64),
        "reception": zone("장부와 의자 한 개의 접수 자리", 760, 560, 64, 48),
        "common_dining": zone("북쪽에 의자를 붙인 공용 식탁", 624, 592, 64, 48),
        "entry": zone("가운데에서 두 생활 영역을 잇는 입구", 704, 584, 48, 88),
    }

    # The existing shop/workshop keep their purpose-specific equipment. Seat
    # alignment is corrected here too, without adding another desk or station.
    shop, workshop = "oakvalley_shop_interior", "oakvalley_workshop_interior"
    remove(shop, lambda o: (o["assetId"] == "ovi3_wall_side" and o["x"] == 747.5) or (o["assetId"] == "ovi3_wall_cutaway" and o["y"] == 624))
    move(shop, "ovi3_stool", 672, 606)
    regions[shop]["livingZones"]["rest"]["label"] = "오른쪽의 작은 휴식 자리"
    remove(workshop, lambda o: o["assetId"] == "ovi3_chair")
    move(workshop, "ovi3_chair_small", 664, 624)

    rationale = {
        inn: "Retain two guest beds, one chest, one shared meal table and one actual ledger desk; remove floor-box bedroom frames and industrial furnace; group service storage at the north wall. Native south-facing chairs sit on the north side of the table.",
        west: "Retain the compact single-room home: bed against the north wall, household storage opposite, small meal table with matching native chairs; remove industrial forge and large square mat.",
        south: "Retain the compact home with bed, household storage and one reading place; remove the industrial forge, large square mat and redundant second chair.",
        ROOMS[1]: "Keep the stocked shop on the left and small rest place on the right; remove the detached thin L-shaped divider, put one stool behind the counter, and remove the floating exit-door object and its parent binding.",
        ROOMS[2]: "Keep the workshop forge, stone floor, hand tools, anvil and work records; retain one native chair behind the records desk instead of two unrelated seats and remove the floating exit-door object and its parent binding.",
    }
    report = {"scopeId": SCOPE, "helper": "build_v7_interiors.py", "newOriginalArtCount": 0, "newImageCount": 0, "newFurnitureMechanics": [], "officialEditorCompatible": False, "sourceGameIntegrationVerified": False, "userApproved": False, "commercialQualityApproved": False, "regions": {}}
    for rid in ROOMS:
        old, new = before[rid], regions[rid]
        old_by = {o["instanceId"]: o for o in old["document"]["objects"]}
        new_by = {o["instanceId"]: o for o in new["document"]["objects"]}
        assets = {a["id"]: a for a in new["assets"]}
        used = {o["assetId"] for o in new_by.values()}
        new["document"]["requiredAssetVersions"] = {a["id"]: a["version"] for a in new["assets"] if a["id"] in used}
        changes, visual, collision = [], [], []
        for iid in sorted(old_by.keys() | new_by.keys()):
            a, b = old_by.get(iid), new_by.get(iid)
            if a == b:
                continue
            changes.append({"instanceId": iid, "kind": "added" if a is None else "removed" if b is None else "modified", "old": a, "new": b})
            for version, obj in (("old", a), ("new", b)):
                if obj is None:
                    continue
                v, boxes = rects(obj, assets[obj["assetId"]])
                visual.append({**v, "instanceId": iid, "version": version})
                collision.extend({**box, "instanceId": iid, "version": version} for box in boxes)
        interaction_changes = [{"instanceId": iid, "old": old["interactions"].get(iid), "new": new["interactions"].get(iid)} for iid in sorted(old["interactions"].keys() | new["interactions"].keys()) if old["interactions"].get(iid) != new["interactions"].get(iid)]
        removed_doors = [d["instanceId"] for d in changes if d["old"] and d["old"]["assetId"] == "ovi3_exit_door"]
        preservation_keys = ("terrainDraws", "collisionZones", "cameraBounds", "rendering", "player", "attachmentGroups")
        preserved = {key: old.get(key) == new.get(key) for key in preservation_keys}
        preserved.update({"documentPortals": old["document"]["portals"] == new["document"]["portals"], "spawn": old["document"]["spawn"] == new["document"]["spawn"], "allExistingAssetDefinitions": all(a in new["assets"] for a in old["assets"]), "existingNpcObjects": all(new_by.get(o["instanceId"]) == o for o in old_by.values() if assets[o["assetId"]].get("category") == "npc")})
        assert all(preserved.values()), (rid, preserved)
        assert not any(o["assetId"] == "ovi3_exit_door" for o in new_by.values())
        if rid != "oakvalley_workshop_interior":
            assert not any(o["assetId"] == "ovi3_brick_furnace" for o in new_by.values())
        report["regions"][rid] = {"purposeRationale": rationale[rid], "floorBoundsPx": FLOORS[rid], "objectDeltas": changes, "allowedVisualRects": visual, "allowedCollisionRects": collision, "removedDoorInstanceIds": removed_doors, "portalBindingDelta": {"old": old["portalBindings"], "new": new["portalBindings"], "reason": "Remove parent binding only so syncAttachments preserves the unchanged standalone exit portal."}, "preservedPortalContract": copy.deepcopy(new["document"]["portals"]), "interactionDeltas": interaction_changes, "qaChanges": {"old": old["qa"], "new": new["qa"]}, "approachPoints": copy.deepcopy(new["qa"]["waypoints"]), "livingZonesChanges": {"old": old["livingZones"], "new": new["livingZones"]}, "addedAssetDefinitions": [a["id"] for a in new["assets"] if a["id"] not in {x["id"] for x in old["assets"]}], "removedAssetIds": [], "preserved": preserved, "actualRuntimeStatus": "pending caller runtime verification"}
    assert digest(world["images"]) == image_hash, "Existing PNG payload changed"
    assert all(digest(regions[rid]) == checksum for rid, checksum in protected_regions.items())
    assert all(digest(world[key]) == checksum for key, checksum in protected_top.items())
    used_a04 = sorted({o["assetId"] for rid in ROOMS for o in objects(rid) if pool.get(o["assetId"], {}).get("source", {}).get("pack") == "A04"})
    image_evidence = []
    for aid in used_a04:
        asset = pool[aid]
        uri = world["images"][asset["source"]["url"]]
        raw = base64.b64decode(uri.partition(",")[2])
        image_evidence.append({"assetId": aid, "sourcePack": "A04", "sourceParts": asset.get("sourceParts", []), "existingPngSha256": digest(raw), "sourceMetadataHash": asset["source"].get("hash"), "pngBytesUnchangedFromV6": True, "newArt": False})
    report["sourceReuse"] = image_evidence
    report["preservation"] = {"worldImagesCanonicalSha256": image_hash, "worldImagesByteStringsUnchanged": True, "otherRegionsUnchanged": protected_regions, "worldTopLevelUnchanged": protected_top, "newOriginalArtCount": 0, "otherRegionCount": len(protected_regions)}
    report["limits"] = ["Static native furniture only; no sitting, sleeping, crafting or household simulation was added.", "The removed door graphic is replaced by the existing floor threshold and unchanged E portal, not a new door animation.", "Runtime and independent visual reports must be attached by the caller; this helper does not claim browser or official game approval."]
    write_json(out / "interiors-manifest.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    world = json.loads(args.input.read_text(encoding="utf-8"))
    report = apply_interiors(world, args.root, args.out)
    write_json(args.out / "bundle.json", world)
    print(json.dumps({"scope": SCOPE, "rooms": len(report["regions"]), "output": str(args.out), "newImageCount": 0}, ensure_ascii=False))
