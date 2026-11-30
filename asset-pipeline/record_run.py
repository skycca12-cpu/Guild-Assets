"""Record a truthful scheduled run outcome in the durable checkpoint."""
import argparse
from datetime import datetime,timezone
from server import DATA, snapshot, write

parser=argparse.ArgumentParser()
parser.add_argument("status", choices=("produced","checked","blocked","complete"))
parser.add_argument("detail")
args=parser.parse_args()
if not args.detail.strip():
    parser.error("a factual result is required")
result=snapshot()
totals=result["totals"]
briefing=result["briefing"]
expansion=briefing.get("expansionScope")
complete = (
    totals["total"] > 0
    and totals["done"] == totals["total"]
    and totals["framesDone"] == totals["framesTotal"]
    and totals["unscoped"] == totals["failed"] == totals["revision"] == 0
    and not briefing["active"] and not briefing["remaining"]
    and (expansion is None or (
        expansion["status"] == "confirmed"
        and type(expansion["totalAssets"]) is int
        and expansion["totalAssets"] == expansion["registeredAssets"]
    ))
)
if args.status == "complete" and not complete:
    parser.error("the exact project completion conditions are not met")
write(DATA/"scheduler-run.json",dict(
    at=datetime.now(timezone.utc).isoformat(), status=args.status, detail=args.detail,
    verifiedAssets=totals["done"], verifiedFrames=totals["framesDone"],
))
