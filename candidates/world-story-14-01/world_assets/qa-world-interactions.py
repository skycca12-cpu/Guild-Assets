"""Only authored non-clear story interactions: reachable feet and E selection.

One bundle snapshot; no quests completed, gates bypassed or objects removed.
The requested44px proximity and actual runtime38px E-selection are reported
separately. Land-clearing interactions are excluded from initial access checks.
"""
from pathlib import Path
from collections import defaultdict,deque,Counter
import ast,hashlib,json,math,time,re

ROOT=Path(__file__).resolve().parents[1]
raw=(ROOT/'world_candidate/bundle.json').read_bytes();world=json.loads(raw)
runtime_raw=(ROOT/'world_candidate/runtime.js').read_bytes();range_match=re.search(r'let best=null,bestD=([0-9.]+)',runtime_raw.decode())
observed_range=float(range_match.group(1))if range_match else None
if observed_range!=38:raise RuntimeError('Runtime interaction range changed; update this focused audit before treating it as current evidence.')
tree=ast.parse((ROOT/'world_assets/qa-world-geometry.py').read_text())
class_node=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Geometry')
scope={'math':math,'defaultdict':defaultdict,'deque':deque,'BIN':64,'GRID':8,'RADIUS':5,'DIRS':{'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}}
exec(compile(ast.Module(body=[class_node],type_ignores=[]),'independent_geometry_class','exec'),scope)
Geometry=scope['Geometry'];started=time.time()
report={'bundleSha256':hashlib.sha256(raw).hexdigest(),'runtimeSha256AtReview':hashlib.sha256(runtime_raw).hexdigest(),'observedRuntimeInteractionRangePx':observed_range,'runtimeRangeMatchesAudit':True,'scope':'Only physical access and closest-E selection. No story prerequisites, resources, removals, patrol timing, completion or portal gate tests.',
 'method':'5px player feet; independent8px BFS with2px segment checks, exact elevation transitions, water and collisionZones. Check same-height reachable feet within44px, then actual runtime38px strict interaction range and nearest-object/portal arbitration.',
 'requestedRangePx':44,'actualRuntimeRangePx':38,'regions':{},'failures':[],'warnings':[]}

for rid,r in world['regions'].items():
 g=Geometry(rid,r);reach=g.bfs(r['document']['spawn']);interactions=r.get('interactions',{});authored=[]
 for o in r['document']['objects']:
  i=interactions.get(o['instanceId']);a=g.assets.get(o['assetId'])
  if not i or not a:continue
  anchor=a.get('anchorsByDirection',{}).get(o.get('direction','S'),{});anchor=anchor.get('interact')or anchor.get('door')or {'x':0,'y':0}
  authored.append((o,i,o['x']+anchor['x'],o['y']+anchor['y']))
 byid={v[0]['instanceId']:v for v in authored}
 def selected_at(x,y,z):
  closest=None;distance=38
  for o,i,tx,ty in authored:
   if o.get('z',0)!=z:continue
   d=math.hypot(x-tx,y-ty)
   if d<distance:closest=o['instanceId'];distance=d
  portals=[]
  for p in r['document']['portals']:
   d=math.hypot(x-p['x'],y-p['y'])
   if d<p['radiusPx']and g.elev[g.cell(p['x'],p['y'])]==z:portals.append((d,p['id']))
  if portals:
   pd,pid=min(portals)
   if closest is None or pd<distance-1:return 'portal:'+pid
  return closest
 results={};excluded=[]
 for iid,i in interactions.items():
  if i.get('kind')=='clear':excluded.append(iid);continue
  if iid not in byid:
   results[iid]={'kind':i.get('kind'),'reachableWithin44':False,'reason':'authored_interaction_has_no_live_object_or_asset'};report['failures'].append({'region':rid,'instanceId':iid,**results[iid]});continue
  o,i,tx,ty=byid[iid];z=o.get('z',0);near=[];actual=[];selected=[];blockers=Counter()
  for y in range(math.ceil((ty-44)/8)*8,math.floor((ty+44)/8)*8+1,8):
   for x in range(math.ceil((tx-44)/8)*8,math.floor((tx+44)/8)*8+1,8):
    distance=math.hypot(x-tx,y-ty)
    if distance>=44 or (x,y)not in reach or g.elev[g.cell(x,y)]!=z:continue
    near.append((distance,x,y))
    if distance<38:
     actual.append((distance,x,y));s=selected_at(x,y,z)
     if s==iid:selected.append((distance,x,y))
     else:blockers[str(s)]+=1
  near.sort();actual.sort();selected.sort()
  rr={'kind':i.get('kind'),'label':o.get('label'),'objectPosition':{'x':o['x'],'y':o['y'],'z':z},'interactionAnchor':{'x':tx,'y':ty},
      'reachableWithin44':bool(near),'reachableWithinActual38':bool(actual),'selectableByE':bool(selected),'reachableSampleCount44':len(near)}
  if near:rr['nearestReachableFeet']={'x':near[0][1],'y':near[0][2],'distance':round(near[0][0],3)}
  if selected:rr['eSelectableFeet']={'x':selected[0][1],'y':selected[0][2],'distance':round(selected[0][0],3)}
  if not near or not actual:
   rr['anchorCollision']=g.blocked(tx,ty);rr['sameHeightReachableSamples']=sum(g.elev[g.cell(*p)]==z for p in reach)
   report['failures'].append({'region':rid,'instanceId':iid,**rr})
  elif not selected:
   rr['closerSelectionBlockers']=dict(blockers)
   # A door whose matching portal wins E remains physically enterable, but is
   # reported explicitly instead of silently called a successful door action.
   if i.get('kind')=='door'and any(k.startswith('portal:')for k in blockers):report['warnings'].append({'region':rid,'instanceId':iid,'reason':'door_E_is_owned_by_portal',**rr})
   else:report['failures'].append({'region':rid,'instanceId':iid,'reason':'always_shadowed_by_closer_interaction',**rr})
  results[iid]=rr
 report['regions'][rid]={'checkedNonClear':len(results),'excludedClearCount':len(excluded),'interactions':results}
 print(json.dumps({'region':rid,'checked':len(results),'excludedClear':len(excluded),'no44':[k for k,v in results.items()if not v.get('reachableWithin44')],'no38':[k for k,v in results.items()if not v.get('reachableWithinActual38')],'notSelectable':[k for k,v in results.items()if not v.get('selectableByE')]},ensure_ascii=False),flush=True)

report['checkedNonClear']=sum(r['checkedNonClear']for r in report['regions'].values());report['excludedClearCount']=sum(r['excludedClearCount']for r in report['regions'].values());report['elapsedSeconds']=round(time.time()-started,3)
(ROOT/'world_assets/qa-world-interactions-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'complete':True,'checkedNonClear':report['checkedNonClear'],'excludedClear':report['excludedClearCount'],'failures':len(report['failures']),'warnings':len(report['warnings']),'seconds':report['elapsedSeconds']},ensure_ascii=False),flush=True)
