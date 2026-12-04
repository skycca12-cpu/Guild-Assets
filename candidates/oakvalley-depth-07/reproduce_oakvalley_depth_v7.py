"""Reproduce the private V7 candidate from a frozen V6 package and three PNGs.

This public recipe contains no licensed image payload. All private inputs are
required explicitly and checked against recorded SHA256 values before writing
to a new isolated directory. The original project and all input files stay
unchanged; no network or API call is made.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import zipfile

SOURCE = Path(__file__).resolve().parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def relative(name):
    p = PurePosixPath(name)
    if "\\" in name or p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in name.split("/")) or ":" in p.parts[0]:
        raise ValueError("Unsafe relative path: " + name)
    return p


def zip_member(archive, name, expected, limit):
    relative(name)
    rows = [x for x in archive.infolist() if x.filename == name]
    if len(rows) != 1:
        raise ValueError("Expected exactly one frozen ZIP member: " + name)
    row = rows[0]
    if row.is_dir() or stat.S_ISLNK(row.external_attr >> 16) or row.file_size > limit:
        raise ValueError("Unsafe ZIP member type or size: " + name)
    raw = archive.read(row)
    if digest(raw) != expected:
        raise AssertionError("Frozen ZIP member SHA256 mismatch: " + name)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--base-v6-dir", type=Path)
    group.add_argument("--base-v6-private-zip", type=Path)
    parser.add_argument("--a01-struct-png", type=Path, required=True)
    parser.add_argument("--a01-wall-png", type=Path, required=True)
    parser.add_argument("--a04-floors-png", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    contract = json.loads((SOURCE / "private-input-contract.json").read_text(encoding="utf-8"))
    expected = json.loads((SOURCE / "expected-builder-outputs.json").read_text(encoding="utf-8"))["files"]
    code_contract = json.loads((SOURCE / "builder-code-hashes.json").read_text(encoding="utf-8"))["files"]
    work = args.work_root.resolve()
    if work.exists():
        raise FileExistsError("Use a new work-root; existing maps or projects will not be overwritten.")
    if work == SOURCE or SOURCE in work.parents:
        raise ValueError("Keep private generated files outside this public recipe directory.")
    if len({row["path"] for row in expected}) != len(expected):
        raise AssertionError("Duplicate expected output path.")
    for row in expected:
        relative(row["path"])
    for row in code_contract:
        if file_hash(SOURCE / relative(row["path"])) != row["sha256"]:
            raise AssertionError("Public builder code differs from the frozen recipe: " + row["path"])

    originals = {}
    base_files = {}
    if args.base_v6_dir:
        base = args.base_v6_dir.resolve(strict=True)
        if not base.is_dir():
            raise NotADirectoryError(base)
        for row in contract["baseV6Files"]:
            p = base / relative(row["name"])
            raw = p.read_bytes()
            if digest(raw) != row["sha256"]:
                raise AssertionError("Frozen V6 input SHA256 mismatch: " + row["name"])
            originals[p] = row["sha256"]
            base_files[row["name"]] = raw
        input_kind = "frozen_v6_directory"
    else:
        archive_path = args.base_v6_private_zip.resolve(strict=True)
        archive_hash = file_hash(archive_path)
        if archive_hash != contract["baseV6PrivateZipSha256"]:
            raise AssertionError("The private V6 ZIP differs from the frozen delivered package.")
        originals[archive_path] = archive_hash
        with zipfile.ZipFile(archive_path) as archive:
            for row in contract["baseV6Files"]:
                base_files[row["name"]] = zip_member(archive, row["privateZipMember"], row["sha256"], row["maxBytes"])
        input_kind = "frozen_v6_private_zip"

    args_by_key = {"A01_STRUCT": args.a01_struct_png, "A01_WALL": args.a01_wall_png, "A04_FLOORS": args.a04_floors_png}
    source_files = {}
    for row in contract["sourcePngs"]:
        p = args_by_key[row["id"]].resolve(strict=True)
        raw = p.read_bytes()
        if len(raw) > row["maxBytes"] or digest(raw) != row["sha256"]:
            raise AssertionError("Required original PNG SHA256 mismatch: " + row["id"])
        if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Required source is not a PNG: " + row["id"])
        originals[p] = row["sha256"]
        source_files[row["destination"]] = raw

    work.mkdir(parents=True, exist_ok=False)
    base = work / "oakvalley_v6"
    base.mkdir()
    for name, raw in base_files.items():
        (base / relative(name)).write_bytes(raw)
    for name, raw in source_files.items():
        target = work / relative(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    # Text-only diagnostic host is copied for optional inspection of the new
    # private build. The reproduction gate itself does not execute gameplay.
    host_name = "world_candidate/test_runtime_node.cjs"
    host_target = work / host_name
    host_target.parent.mkdir(parents=True, exist_ok=True)
    host_target.write_bytes((SOURCE / host_name).read_bytes())

    subprocess.run([sys.executable, "-B", str(SOURCE / "build_oakvalley_depth_v7.py"), "--root", str(work), "--out", str(work / "oakvalley_v7")], cwd=work, check=True)
    comparisons = []
    for row in expected:
        path = work / relative(row["path"])
        actual = file_hash(path) if path.is_file() else None
        comparisons.append({"path": row["path"], "expectedSha256": row["sha256"], "actualSha256": actual, "matched": actual == row["sha256"]})
    actual_paths = {p.relative_to(work).as_posix() for p in (work / "oakvalley_v7").rglob("*") if p.is_file()}
    expected_paths = {row["path"] for row in expected}
    inputs_preserved = all(file_hash(p) == checksum for p, checksum in originals.items())
    copies_preserved = all(file_hash(base / name) == digest(raw) for name, raw in base_files.items()) and all(file_hash(work / name) == digest(raw) for name, raw in source_files.items())
    copies_preserved = copies_preserved and file_hash(host_target) == file_hash(SOURCE / host_name)
    passed = inputs_preserved and copies_preserved and actual_paths == expected_paths and all(row["matched"] for row in comparisons)
    report = {
        "candidateId": "WORLD-OAKVALLEY-DEPTH-07", "passed": passed,
        "scope": "Deterministic private-input build reproduction; no browser or official game/editor play test.",
        "baseV6BundleSha256": next(row["sha256"] for row in contract["baseV6Files"] if row["name"] == "bundle.json"),
        "privateInputKind": input_kind, "privateInputsUnchanged": inputs_preserved, "copiedInputsUnchanged": copies_preserved,
        "requiredSourcePngHashes": {row["id"]: row["sha256"] for row in contract["sourcePngs"]},
        "builderHashes": {row["path"]: row["sha256"] for row in code_contract},
        "expectedOutputCount": len(comparisons), "matchedOutputs": sum(row["matched"] for row in comparisons),
        "comparedPngCount": sum(row["path"].endswith(".png") for row in comparisons),
        "unexpectedOutputs": sorted(actual_paths - expected_paths), "missingOutputs": sorted(expected_paths - actual_paths),
        "files": comparisons, "browserVerified": False, "officialEditorVerified": False,
        "productionIntegration": False, "userApproval": "pending", "newOriginalArtCount": 0,
    }
    qa = work / "oakvalley_v7" / "qa"
    qa.mkdir(exist_ok=True)
    (qa / "reproduction-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("passed", "privateInputKind", "privateInputsUnchanged", "copiedInputsUnchanged", "expectedOutputCount", "matchedOutputs", "comparedPngCount")}, ensure_ascii=False))
    if not passed:
        raise AssertionError("Reproduction failed; inspect the private local reproduction report.")


if __name__ == "__main__":
    main()
