"""Rebuild the isolated candidate from owner-private inputs in a NEW directory.

No network calls, image downloads, original-file edits, or public uploads occur.
The previous WORLD bundle is a required private input, not an embedded asset.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile


RECIPE_ROOT = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def child(root: Path, name: str) -> Path:
    """Only fixed relative recipe paths may be written inside the new workspace."""
    p = PurePosixPath(name)
    if p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in p.parts):
        raise ValueError(f"Unsafe relative recipe path: {name!r}")
    result = root.joinpath(*p.parts)
    result.resolve().relative_to(root.resolve())
    return result


def require_hash(path: Path, expected: str, label: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"{label} is unavailable: {path}")
    actual = digest(path)
    if actual != expected:
        raise ValueError(f"{label} SHA-256 mismatch: expected {expected}, found {actual}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-bundle", required=True, type=Path,
                        help="Owner-private original WORLD bundle.json (382c4722...).")
    parser.add_argument("--archives-dir", required=True, type=Path,
                        help="Owner-private directory with the unchanged A01–A04 ZIPs.")
    parser.add_argument("--output", required=True, type=Path,
                        help="New private working directory; an existing directory is refused.")
    args = parser.parse_args()
    inputs = json.loads((RECIPE_ROOT / "recipe-inputs.json").read_text(encoding="utf-8"))
    if inputs.get("status") != "frozen":
        raise RuntimeError("This recipe is a preparation draft. Wait for the frozen candidate recipe.")

    base = args.base_bundle.resolve()
    archive_dir = args.archives_dir.resolve()
    output = args.output.resolve()
    require_hash(base, inputs["baseBundle"]["sha256"], "Private WORLD bundle")
    if not archive_dir.is_dir():
        raise FileNotFoundError("The owner-private archive directory is unavailable.")
    if output.exists():
        raise FileExistsError("Output must be a NEW private directory; no existing candidate is overwritten.")

    # Find unchanged user-supplied inputs by content, not mutable ZIP filenames.
    found: dict[str, Path] = {}
    for path in sorted(archive_dir.glob("*.zip")):
        found.setdefault(digest(path), path)
    archive_paths: dict[str, Path] = {}
    original_hashes = {str(base): inputs["baseBundle"]["sha256"]}
    for pack, info in inputs["archives"].items():
        path = found.get(info["sha256"])
        if path is None:
            raise FileNotFoundError(f"Unchanged owner-supplied {pack} ZIP is unavailable.")
        archive_paths[pack] = path
        original_hashes[str(path)] = info["sha256"]

    for rel, expected in inputs["codeSha256"].items():
        require_hash(child(RECIPE_ROOT, rel), expected, f"Frozen recipe source {rel}")

    # This public source template contains four placeholders, no original
    # images. The completed HTML will exist only in the owner's private output.
    runtime_dir = RECIPE_ROOT / "oakvalley_v2"
    for rel, expected in inputs["runtimeSha256"].items():
        require_hash(child(runtime_dir, rel), expected, f"Frozen candidate runtime {rel}")

    output.mkdir(parents=True, exist_ok=False)
    for rel in inputs["buildCode"]:
        dst = child(output, rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(child(RECIPE_ROOT, rel), dst)
    bundle_copy = child(output, "world_candidate/bundle.json")
    bundle_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base, bundle_copy)
    zip_dir = child(output, "project/local-only")
    zip_dir.mkdir(parents=True)
    for pack, path in archive_paths.items():
        shutil.copyfile(path, zip_dir / f"{pack}.zip")

    # Read only named members. No extractall, archive-controlled paths, or
    # writes into the supplied source/project directories.
    extracted = []
    for item in inputs["sourceMembers"]:
        with zipfile.ZipFile(archive_paths[item["pack"]]) as archive:
            data = archive.read(item["member"])
        actual = hashlib.sha256(data).hexdigest()
        if actual != item["sha256"]:
            raise ValueError(f"Original source member hash mismatch: {item['member']}")
        dst = child(output, item["workspacePath"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        extracted.append({"pack": item["pack"], "member": item["member"], "sha256": actual})

    env = os.environ.copy()
    env["OAKVALLEY_V2_WORKSPACE"] = str(output)
    sequence = [
        "oakvalley_v2_assets/build_assets.py",
        "oakvalley_v2_assets/validate_assets.py",
        "oakvalley_v2_assets/build_garden_addon.py",
        "oakvalley_v2_assets/validate_assets.py",
    ]
    log = []
    for rel in sequence:
        result = subprocess.run([sys.executable, str(child(output, rel))], cwd=output,
                                env=env, check=True, capture_output=True, text=True)
        log.append({"script": rel, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()})

    registry = json.loads(child(output, "oakvalley_v2_assets/asset-registry.json").read_text())
    if len(registry["assets"]) != inputs["selectedSourceProps"]:
        raise AssertionError("Selected source-prop manifest is incomplete; map build is stopped.")
    if registry.get("revision") != 2:
        raise AssertionError("The 17-prop source base plus one original sunflower is required.")
    for a in registry["assets"]:
        require_hash(child(output / "oakvalley_v2_assets", a["file"]), a["source"]["hash"], a["id"])
    validation = json.loads(child(output, "oakvalley_v2_assets/source-pixel-validation.json").read_text())
    if not validation.get("passed"):
        raise AssertionError("Original source-pixel validation failed.")

    result = subprocess.run([sys.executable, str(output / "rebuild_oakvalley_v2.py")], cwd=output,
                            env=env, check=True, capture_output=True, text=True)
    log.append({"script": "rebuild_oakvalley_v2.py", "stdout": result.stdout.strip(), "stderr": result.stderr.strip()})

    baseline = json.loads(base.read_text(encoding="utf-8"))
    revised = json.loads(child(output, "oakvalley_v2/bundle.json").read_text(encoding="utf-8"))
    before_regions, after_regions = baseline["regions"], revised["regions"]
    if set(before_regions) != set(after_regions):
        raise AssertionError("The 16-scene region set changed.")
    changed_regions = [r for r in before_regions if before_regions[r] != after_regions[r]]
    if changed_regions != ["oakvalley_village"]:
        raise AssertionError(f"Unexpected changed regions: {changed_regions}")
    if revised["regions"]["oakvalley_village"]["candidateInfo"].get("approved") is not False:
        raise AssertionError("Candidate art must remain unapproved.")
    for key, value in baseline.items():
        if key not in ("regions", "images", "id", "revision", "startRegion") and revised.get(key) != value:
            raise AssertionError(f"An unrelated world-level property changed: {key}")
    for key, value in baseline["images"].items():
        if revised["images"].get(key) != value:
            raise AssertionError(f"An existing embedded source image changed: {key}")

    template = child(runtime_dir, "index.template.html").read_text(encoding="utf-8")
    replacements = {
        "/*__WORLD_BUNDLE__*/": "window.WORLD_BUNDLE=" + json.dumps(revised, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";",
        "/*__SOURCE_QUEST_ENGINE__*/": child(runtime_dir, "source-quest-engine.js").read_text(encoding="utf-8"),
        "/*__QUEST_BRIDGE__*/": child(runtime_dir, "quest-bridge.js").read_text(encoding="utf-8"),
        "/*__WORLD_RUNTIME__*/": child(runtime_dir, "runtime.js").read_text(encoding="utf-8"),
    }
    for marker, value in replacements.items():
        if template.count(marker) != 1:
            raise AssertionError(f"Runtime template marker is missing or repeated: {marker}")
        template = template.replace(marker, value)
    child(output, "oakvalley_v2/Oakvalley-Visual-02.html").write_text(template, encoding="utf-8")

    comparisons = []
    for rel, expected in inputs["expectedOutputsSha256"].items():
        actual = digest(child(output, rel))
        comparisons.append({"path": rel, "expectedSha256": expected, "actualSha256": actual, "identical": actual == expected})
    if not comparisons or not all(x["identical"] for x in comparisons):
        raise AssertionError("Frozen output comparison failed; inspect the new private workspace.")
    for name, expected in original_hashes.items():
        require_hash(Path(name), expected, "Read-only supplied input after reproduction")

    import PIL
    report = {
        "candidateId": "WORLD-OAKVALLEY-VISUAL-02",
        "inputBundleSha256": inputs["baseBundle"]["sha256"],
        "changedRegions": changed_regions,
        "otherRegionsUnchanged": len(before_regions) - len(changed_regions),
        "originalInputsUnchanged": True,
        "selectedProps": len(registry["assets"]),
        "sourcePixelChecksPassed": validation["passed"],
        "sourceMembers": extracted,
        "outputs": comparisons,
        "privateHtmlAssembled": True,
        "python": sys.version.split()[0],
        "pillow": PIL.__version__,
        "buildLog": log,
        "browserVerified": False,
        "productionGameVerified": False,
        "userApproval": False,
        "scope": "Local byte reproduction and source-pixel checks only; no new visual or gameplay approval.",
    }
    child(output, "reproduction-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "reproduced", "matchedOutputs": len(comparisons), "unchangedOtherRegions": 15,
                      "privateHtmlAssembled": True, "report": str(output / "reproduction-report.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
