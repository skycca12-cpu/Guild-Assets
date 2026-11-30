"""Publish verified production state and assets to the existing GitHub Pages repository."""
import argparse
from dialogue_catalog import dialogue_manifest
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime,timezone
from pathlib import Path
from server import ASSETS,BASE,DATA,ID,REVIEWS,read,report,snapshot,write

REPO='skycca12-cpu/Guild-Assets'
GIT=['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential']

def run(args,repo,check=True):
    return subprocess.run(args,cwd=repo,check=check,text=True,capture_output=True)

def issue_asset_ids(issue, catalog):
    """Resolve asset IDs from board submissions and manually identified reviews."""
    candidates = []
    if issue['title'].startswith('[수정 요청]'):
        candidates.extend(re.findall(r'^Asset: ([a-z0-9-]+)[ \t]*$', issue['body'], re.M))
    mapping = DATA/'issue-assets.json'
    if mapping.exists():
        candidates.extend(read(mapping).get(str(issue['number']), []))
    return list(dict.fromkeys(key for key in candidates if ID.fullmatch(key) and key in catalog))

def sync_issues(repo):
    result=run(['gh','issue','list','--repo',REPO,'--state','all','--limit','1000','--json','number,title,body,state,url,updatedAt'],repo)
    issues=json.loads(result.stdout)
    catalog={row['id']:row for row in read(BASE/'production/catalog.json')}
    per_asset={}
    for issue in issues:
        for key in issue_asset_ids(issue, catalog):
            per_asset.setdefault(key, []).append(issue)
    for key,group in per_asset.items():
        file=REVIEWS/(key+'.json')
        old=read(file) if file.is_file() else {}
        latest=sorted(group,key=lambda issue:issue['updatedAt'],reverse=True)
        resolutions=ASSETS/key/'issue-resolutions.json'
        recorded=read(resolutions) if resolutions.is_file() else {}
        quality=report(catalog[key])['quality'] if recorded else {}
        signature=quality.get('signature') if quality.get('visualCheck')=='passed' else None
        def pending(issue):
            expected={'updatedAt':issue['updatedAt'],'signature':signature}
            return issue['state']=='OPEN' and (not signature or recorded.get(str(issue['number']))!=expected)
        active=next((issue for issue in latest if pending(issue)),None)
        if not active and old.get('source')!='github' and not recorded: continue
        issue=active or latest[0]
        note=issue['body'].split('수정할 내용:',1)[-1].strip()
        value=dict(pending=bool(active),note=note,at=issue['updatedAt'],source='github',url=issue['url'])
        if old!=value: write(file,value)

def export(repo):
    docs=repo/'docs'
    docs.mkdir(exist_ok=True)
    checkpoint=repo/'asset-pipeline'
    checkpoint.mkdir(exist_ok=True)
    known=('catalog.py','quality.py','server.py','publish.py','lease.py','restore.py',
           'record_visual.py','export_motion.py','strip_tools.py','requirements.txt','package.json','make_elena_walk.py','make_elena_seating.py','record_run.py','record_issue_fix.py','animation_review.py','ANIMATION-STANDARD.md','HOURLY.md','STAFF-STANDARD.md','staff.json','dialogue_catalog.py','expansion-art.json','expansion_catalog.py','portrait-qc.json')
    for name in known:
        payload=BASE/name
        if payload.is_file(): shutil.copyfile(payload,checkpoint/name)
    for name in ('catalog.json','work.json','scheduler-run.json','issue-assets.json'):
        payload=BASE/'production'/name
        if payload.is_file(): shutil.copyfile(payload,checkpoint/name)
    for file in (BASE/'dist').iterdir():
        if file.is_file(): shutil.copyfile(file,docs/file.name)
    for supplemental in ('expansion-art.json', 'portrait-qc.json'):
        page_data=BASE/supplemental
        if page_data.is_file(): shutil.copyfile(page_data,docs/supplemental)
    (docs/'.nojekyll').touch()
    data=snapshot()
    state_file=docs/'state.json'
    old=read(state_file) if state_file.is_file() else {}
    at=old.pop('generatedAt',None)
    now=datetime.now(timezone.utc).isoformat()
    previous={item['id']:item for item in old.get('items',[])}
    old_log=old.get('briefing',{}).get('statusHistory',[])
    status_log=[]
    label={'waiting':'대기','active':'제작 중','complete':'완료','revision':'수정 필요','failed':'실패'}
    for item in data['items']:
        previous_item=previous.get(item['id'],{})
        current_status=item['status']
        before=previous_item.get('status','waiting')
        if current_status==before and item['errors']==previous_item.get('errors',[]): continue
        qa=item['quality']
        detail=' / '.join(item['errors']) or item.get('review',{}).get('note') or qa.get('visualNotes') or label[current_status]
        status_log.append(dict(at=now,title=f"{item['title']} · {label[before]} → {label[current_status]}",detail=detail))
    data['briefing']['statusHistory']=[*status_log,*old_log][:30]
    heartbeat=BASE/'production/scheduler-run.json'
    if heartbeat.is_file(): data['briefing']['schedulerRun']=read(heartbeat)
    data['generatedAt']=at if data==old and at else now
    write(state_file,data)
    write(docs/'dialogue-portraits.json',dialogue_manifest(data['items']))
    for item in data['items']:
        key=item['id']
        src=ASSETS/key
        if not src.is_dir(): continue
        dest=docs/'assets'/key
        dest.mkdir(parents=True,exist_ok=True)
        for path in src.iterdir():
            if path.is_file() and path.suffix.lower() in {'.png','.gif','.json'}:
                shutil.copyfile(path,dest/path.name)

def publish(repo,no_push):
    if not no_push:
        token=os.environ.get('GUILD_ASSETS_LEASE')
        if token:
            import sys
            run([sys.executable,str(BASE/'lease.py'),'verify',token],repo)
        sync_issues(repo)
        run(GIT+['pull','--ff-only','origin','main'],repo)
    export(repo)
    if no_push: return
    run(GIT+['add','--','docs','asset-pipeline'],repo)
    git_status=run(GIT+['diff','--cached','--quiet'],repo,check=False)
    if git_status.returncode==1:
        run(GIT+['-c','user.name=Codex','-c','user.email=codex@users.noreply.github.com','commit','-m','Update Dungeon asset board and verified assets'],repo)
    elif git_status.returncode!=0:
        raise RuntimeError(git_status.stderr)
    if token:
        run([sys.executable,str(BASE/'lease.py'),'verify',token],repo)
    run(GIT+['push','origin','HEAD:main'],repo)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('checkout',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--watch',action='store_true')
    mode.add_argument('--export-only',action='store_true')
    args=parser.parse_args()
    while True:
        try:
            publish(args.checkout.resolve(),args.export_only)
            print('Asset batch synchronized',flush=True)
        except subprocess.CalledProcessError as error:
            print(error.stderr,flush=True)
            if not args.watch: raise SystemExit(error.returncode)
        if not args.watch: break
        time.sleep(45)
