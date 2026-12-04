"""Reproduce the isolated V3 candidate from two owner-private input files.

The source game archive already contains the unchanged A02/A04 ZIPs. Only the
explicitly named ZIP, PNG and source-evidence members are read. No network or
public upload is used, and no supplied input is written.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile

from PIL import Image


RECIPE = Path(__file__).resolve().parent


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def child(root: Path, rel: str) -> Path:
    p = PurePosixPath(rel)
    if p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in p.parts):
        raise ValueError(f"Unsafe recipe output path: {rel!r}")
    dst = root.joinpath(*p.parts)
    dst.resolve().relative_to(root.resolve())
    return dst


def require_hash(path: Path, expected: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required owner input or frozen code is missing: {path}")
    actual = sha(path)
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: expected {expected}, found {actual}")


def image_bytes(bundle: dict, key: str) -> bytes:
    encoded = bundle["images"][key]
    if not encoded.startswith("data:image/png;base64,"):
        raise ValueError(f"Expected a local embedded PNG: {key}")
    return base64.b64decode(encoded.split(",", 1)[1], validate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-v2-bundle", type=Path, required=True)
    parser.add_argument("--source-game-zip", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="A NEW private workspace. Existing directories are refused.")
    args = parser.parse_args()
    contract = json.loads((RECIPE / "recipe-inputs.json").read_text(encoding="utf-8"))
    if contract.get("status") != "frozen":
        raise RuntimeError("This is a preparation recipe; the final source/data freeze is not recorded.")

    base, game_zip, out = (args.base_v2_bundle.resolve(), args.source_game_zip.resolve(), args.output.resolve())
    require_hash(base, contract["baseV2Bundle"]["sha256"])
    require_hash(game_zip, contract["sourceGameZip"]["sha256"])
    if out.exists():
        raise FileExistsError("Output must be new; previous maps, sources and candidates are not overwritten.")
    if not contract.get("expectedOutputsSha256"):
        raise RuntimeError("The frozen output comparison set is missing.")
    for rel, expected in contract["codeSha256"].items():
        require_hash(child(RECIPE, rel), expected)

    # Archive member names are exact, hash-bound recipe inputs. They are never
    # used as output paths; each destination below is independently whitelisted.
    members = []
    with zipfile.ZipFile(game_zip) as archive:
        for item in contract["gameZipMembers"]:
            info = archive.getinfo(item["member"])
            if info.file_size != item["bytes"]:
                raise ValueError(f"Original ZIP member size mismatch: {item['role']}")
            data = archive.read(info)
            digest = hashlib.sha256(data).hexdigest()
            if digest != item["sha256"]:
                raise ValueError(f"Original ZIP member hash mismatch: {item['role']}")
            members.append((item, data))

    out.mkdir(parents=True, exist_ok=False)
    for rel in contract["workingCode"]:
        dst = child(out, rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(child(RECIPE, rel), dst)
    base_copy = child(out, "oakvalley_v2/bundle.json")
    base_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base, base_copy)
    for item, data in members:
        dst = child(out, item["workspacePath"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)

    # Confirm the original character mapping, without editing any sprite sheet
    # or turning a candidate resident placement into a new canonical home owner.
    source = child(out, "project/src/game/sdCharacters.ts").read_text(encoding="utf-8")
    for npc, sheet in contract["existingNpcMappings"].items():
        if f"{npc}: '{sheet}'" not in source:
            raise AssertionError(f"Original NPC-sheet mapping not found: {npc}")
    village_source = child(out, "project/src/game/exteriorWorldEngine.ts").read_text(encoding="utf-8")
    for npc in contract["existingNpcMappings"]:
        if f"id: '{npc}'" not in village_source:
            raise AssertionError(f"Original village resident not found: {npc}")

    env = os.environ.copy()
    env["OAKVALLEY_V3_WORKSPACE"] = str(out)
    env["PYTHONHASHSEED"] = "0"
    log = []
    for rel in ["oakvalley_v3_interiors/build_oakvalley_interiors_v3.py", "build_oakvalley_livedin_v3.py"]:
        run = subprocess.run([sys.executable, str(child(out, rel))], cwd=out, env=env,
                             check=True, capture_output=True, text=True)
        log.append({"script": rel, "stdout": run.stdout.strip(), "stderr": run.stderr.strip()})

    original = json.loads(base.read_text(encoding="utf-8"))
    revised = json.loads(child(out, "oakvalley_v3/bundle.json").read_text(encoding="utf-8"))
    old_regions, new_regions = original["regions"], revised["regions"]
    expected_interiors = set(contract["newInteriorIds"])
    if set(new_regions) != set(old_regions) | expected_interiors:
        raise AssertionError("The scene set differs from the five-interior candidate contract.")
    changed = [rid for rid in old_regions if new_regions[rid] != old_regions[rid]]
    if changed != ["oakvalley_village"]:
        raise AssertionError(f"Unexpected existing scene changes: {changed}")
    for key, value in original.items():
        if key not in ("regions", "images", "id", "revision", "startRegion") and revised.get(key) != value:
            raise AssertionError(f"Unrelated world data changed: {key}")
    for key, value in original["images"].items():
        if revised["images"].get(key) != value:
            raise AssertionError(f"An existing source image changed: {key}")

    source_validation = json.loads(child(out, "oakvalley_v3_interiors/source-pixel-validation.json").read_text())
    if not source_validation.get("passed") or not source_validation.get("existingCharactersByteIdentical"):
        raise AssertionError("Interior source-pixel or original-character preservation failed.")
    for entry in contract["protectedGameImages"]:
        raw = image_bytes(revised, entry["bundleImageKey"])
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise AssertionError(f"Protected character image was altered: {entry['bundleImageKey']}")

    provenance = json.loads(child(out, "oakvalley_v3/source-provenance.json").read_text())
    alpha_checks = []
    for entry in provenance["imageDerivatives"]:
        source_raw = image_bytes(revised, entry["originalImageKey"])
        styled_raw = image_bytes(revised, entry["derivedImageKey"])
        source_image = Image.open(io.BytesIO(source_raw)).convert("RGBA")
        styled_image = Image.open(io.BytesIO(styled_raw)).convert("RGBA")
        good = (source_image.size == styled_image.size
                and source_image.getchannel("A").tobytes() == styled_image.getchannel("A").tobytes()
                and hashlib.sha256(source_raw).hexdigest() == entry["originalPngSha256"]
                and hashlib.sha256(styled_raw).hexdigest() == entry["derivedPngSha256"]
                and entry.get("newArtCount") == 0)
        if not good:
            raise AssertionError(f"Palette derivative geometry/alpha/source contract failed: {entry['derivedImageKey']}")
        alpha_checks.append(entry["derivedImageKey"])

    runtime = out / "oakvalley_v3"
    template = (runtime / "index.template.html").read_text(encoding="utf-8")
    replacements = {
        "/*__WORLD_BUNDLE__*/": "window.WORLD_BUNDLE=" + json.dumps(revised, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";",
        "/*__SOURCE_QUEST_ENGINE__*/": (runtime / "source-quest-engine.js").read_text(encoding="utf-8"),
        "/*__QUEST_BRIDGE__*/": (runtime / "quest-bridge.js").read_text(encoding="utf-8"),
        "/*__WORLD_RUNTIME__*/": (runtime / "runtime.js").read_text(encoding="utf-8"),
    }
    for marker, value in replacements.items():
        if template.count(marker) != 1:
            raise AssertionError(f"Expected exactly one empty source-template marker: {marker}")
        template = template.replace(marker, value)
    (runtime / "Oakvalley-Livedin-03.html").write_text(template, encoding="utf-8")

    comparisons = []
    for rel, expected in contract["expectedOutputsSha256"].items():
        actual = sha(child(out, rel))
        comparisons.append({"path": rel, "expectedSha256": expected, "actualSha256": actual, "identical": actual == expected})
    if not all(item["identical"] for item in comparisons):
        raise AssertionError("At least one frozen output differs; inspect the new private workspace.")
    require_hash(base, contract["baseV2Bundle"]["sha256"])
    require_hash(game_zip, contract["sourceGameZip"]["sha256"])
    import PIL
    report = {
        "candidateId": "WORLD-OAKVALLEY-LIVEDIN-03", "freshWorkspace": True,
        "baseBundleSha256": contract["baseV2Bundle"]["sha256"],
        "sourceGameZipSha256": contract["sourceGameZip"]["sha256"],
        "privateInputFiles": 2, "originalInputsUnchanged": True,
        "changedExistingScenes": changed, "unchangedExistingScenes": len(old_regions) - len(changed),
        "newInteriors": sorted(expected_interiors), "sourcePixelChecksPassed": True,
        "protectedGameImagesUnchanged": len(contract["protectedGameImages"]),
        "derivativeAlphaAndSizeChecksPassed": len(alpha_checks), "newArtCount": 0,
        "matchedOutputCount": len(comparisons), "outputs": comparisons,
        "python": sys.version.split()[0], "Pillow": PIL.__version__, "buildLog": log,
        "actualBrowserVerified": False, "productionIntegration": False, "userApproval": False,
        "scope": "Byte reproduction, source/alpha preservation and unchanged-scene checks; not new visual or gameplay approval.",
    }
    (out / "reproduction-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "reproduced", "outputs": len(comparisons),
                      "unchangedExistingScenes": 15, "newInteriors": len(expected_interiors),
                      "report": str(out / "reproduction-report.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
