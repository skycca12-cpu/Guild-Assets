"""Record the result after viewing the actual asset, bound to the checked bytes."""
import argparse
from datetime import datetime,timezone
from animation_review import RULESET
from server import ASSETS,DATA,read,report,write

cli=argparse.ArgumentParser()
cli.add_argument('id')
cli.add_argument('status',choices=['passed','failed'])
cli.add_argument('notes',help='Observed visual checks and any defects')
args=cli.parse_args()
row=next((item for item in read(DATA/'catalog.json') if item['id']==args.id),None)
if row is None: cli.error('Unknown asset')
current=report(row)
quality=current['quality']
if quality['fileCheck']!='passed' or not args.notes.strip():
    cli.error('A passing file check and an observation are required')
motion=row['kind']=='animation'
if motion and args.status=='passed' and quality['motionFindings']:
    cli.error(' / '.join(quality['motionFindings']))
result=dict(status=args.status,notes=args.notes,checkedAt=datetime.now(timezone.utc).isoformat(),signature=quality['signature'])
if motion:
    result['ruleset']=RULESET
write(ASSETS/args.id/'visual-review.json',result)
