"""An optimistic, repository-wide lease for scheduled asset production."""
import argparse
import base64
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

REPOSITORY = "skycca12-cpu/Guild-Assets"
BRANCH = "codex-asset-lease"
PATH = f"repos/{REPOSITORY}/contents/lease.json"
DURATION = 45 * 60


def api(*args, data=None):
    return subprocess.run(
        ["gh", "api", *args], input=json.dumps(data) if data is not None else None,
        text=True, capture_output=True,
    )


def value():
    response = api(f"{PATH}?ref={BRANCH}")
    if response.returncode:
        if "HTTP 404" in response.stderr:
            branch = api(f"repos/{REPOSITORY}/branches/{BRANCH}")
            if branch.returncode == 0:
                return None, {}
        raise RuntimeError(response.stderr.strip())
    entry = json.loads(response.stdout)
    return entry["sha"], json.loads(base64.b64decode(entry["content"]))


def change(previous, data, message):
    body = dict(
        branch=BRANCH, message=message,
        content=base64.b64encode(json.dumps(data, indent=2).encode()).decode(),
    )
    if previous is not None:
        body["sha"] = previous
    response = api("--method", "PUT", PATH, "--input", "-", data=body)
    if response.returncode and not any(code in response.stderr for code in ("HTTP 409", "HTTP 422")):
        raise RuntimeError(response.stderr.strip())
    return response.returncode == 0


def store_owner(file, owner):
    fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as out:
        out.write(owner)


def command(action, file):
    now = int(time.time())
    sha, current = value()
    if action == "acquire":
        if file.exists():
            raise RuntimeError("Use a unique lease file for this run.")
        if current.get("expires", 0) > now:
            print("busy")
            return 75
        owner = secrets.token_hex(24)
        store_owner(file, owner)
        try:
            if change(sha, {"owner": owner, "expires": now+DURATION}, "Acquire production lease"):
                print("acquired")
                return 0
        except Exception:
            file.unlink(missing_ok=True)
            raise
        file.unlink(missing_ok=True)
        print("busy")
        return 75
    owner = file.read_text().strip()
    if current.get("owner") != owner:
        print("not owned", file=sys.stderr)
        return 75
    if action == "verify":
        if current.get("expires", 0) <= now:
            print("expired", file=sys.stderr)
            return 75
        print("verified")
        return 0
    if not change(sha, {"owner": None, "expires": 0}, "Release production lease"):
        print("lease changed", file=sys.stderr)
        return 75
    file.unlink()
    print("released")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("acquire", "verify", "release"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        sys.exit(command(args.action, args.file))
    except (RuntimeError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
