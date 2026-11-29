"""Bind a reviewed asset revision to the issue version it addresses."""
import argparse
import json
from publish import REPO,run
from server import ASSETS,BASE,DATA,ID,read,report,write

parser=argparse.ArgumentParser()
parser.add_argument("asset_id")
parser.add_argument("issue",type=int)
args=parser.parse_args()
row=next((r for r in read(DATA/"catalog.json") if r["id"]==args.asset_id),None)
if row is None or not ID.fullmatch(args.asset_id) or args.issue<1:
    parser.error("unknown asset or issue")
issue=json.loads(run(["gh","issue","view",str(args.issue),"--repo",REPO,
                      "--json","state,updatedAt,title,body"],BASE).stdout)
if issue["state"]!="OPEN" or f"Asset: {args.asset_id}" not in issue["body"].splitlines():
    parser.error("the open issue must identify the exact asset")
item=report(row)
if item["quality"]["fileCheck"]!="passed" or item["quality"]["visualCheck"]!="passed":
    parser.error("the revised asset must pass both checks before recording a fix")
file=ASSETS/args.asset_id/"issue-resolutions.json"
states=read(file) if file.is_file() else {}
states[str(args.issue)]=dict(updatedAt=issue["updatedAt"],signature=item["quality"]["signature"])
write(file,states)
