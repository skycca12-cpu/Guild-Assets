"""Bind a reviewed asset revision to the issue version it addresses."""
import argparse
import json
from publish import REPO,issue_asset_ids,run
from server import ASSETS,BASE,DATA,ID,read,report,write

parser=argparse.ArgumentParser()
parser.add_argument("asset_id")
parser.add_argument("issue",type=int)
args=parser.parse_args()
catalog={r["id"]:r for r in read(DATA/"catalog.json")}
row=catalog.get(args.asset_id)
if row is None or not ID.fullmatch(args.asset_id) or args.issue<1:
    parser.error("unknown asset or issue")
issue=json.loads(run(["gh","issue","view",str(args.issue),"--repo",REPO,
                      "--json","number,state,updatedAt,title,body"],BASE).stdout)
if issue["state"]!="OPEN" or args.asset_id not in issue_asset_ids(issue, catalog):
    parser.error("the open issue must identify the exact asset")
item=report(row)
if item["quality"]["fileCheck"]!="passed" or item["quality"]["visualCheck"]!="passed":
    parser.error("the revised asset must pass both checks before recording a fix")
file=ASSETS/args.asset_id/"issue-resolutions.json"
states=read(file) if file.is_file() else {}
states[str(args.issue)]=dict(updatedAt=issue["updatedAt"],signature=item["quality"]["signature"])
write(file,states)
