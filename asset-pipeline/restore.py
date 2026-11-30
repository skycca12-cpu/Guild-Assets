"""Restore the production tree from the GitHub checkpoint into a clean directory."""
import argparse
import json
import os
from pathlib import Path
from shutil import copy2,copytree

parser=argparse.ArgumentParser()
parser.add_argument("destination",type=Path)
args=parser.parse_args()
source=Path(__file__).resolve().parent.parent
dest=args.destination.resolve()
dest.mkdir(parents=True,exist_ok=False)
payload=source/"asset-pipeline"
for item in payload.iterdir():
    if item.is_file():
        copy2(item,dest/item.name)
production=dest/"production"
web=dest/"dist"
production.mkdir()
web.mkdir()
for name in ("catalog.json","work.json"):
    copy2(payload/name,production/name)
issue_map=payload/"issue-assets.json"
if issue_map.is_file():
    copy2(issue_map,production/issue_map.name)
for name in ("index.html","board.js","style.css"):
    copy2(source/"docs"/name,web/name)
copytree(source/"docs"/"assets",production/"assets",copy_function=copy2)
state=json.loads((source/"docs"/"state.json").read_text(encoding="utf8"))
for item in state["items"]:
    folder=production/"assets"/item["id"]
    ns=item["updated"]
    if folder.is_dir() and ns:
        for entry in folder.iterdir():
            if entry.is_file():
                os.utime(entry,ns=(ns,ns))
print(dest)
