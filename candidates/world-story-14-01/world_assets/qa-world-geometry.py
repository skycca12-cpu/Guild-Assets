"""Independent read-only geometry audit of one immutable world bundle snapshot.

No quest flags, portal gates, collected resources or removals are simulated.
The result covers only geometry, exact elevation edges and static guardian
positions. It does not establish browser play, patrol timing or quest success.
"""
from pathlib import Path
from collections import defaultdict,deque
import hashlib,json,math,time,sys

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'world_candidate/bundle.json'
OUT=ROOT/'world_assets/qa-world-geometry-report.json'
SNAPSHOT=SOURCE.read_bytes();WORLD=json.loads(SNAPSHOT)
DIRS={'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}
GRID=8;RADIUS=5;BIN=64

class Geometry:
 def __init__(self,rid,r):
  self.rid=rid;self.r=r;self.d=r['document'];self.tile=self.d['tileSize'];self.cols=self.d['width'];self.rows=self.d['height'];self.w=self.cols*self.tile;self.h=self.rows*self.tile
  self.elev=self.d['elevation'];self.water=self.d['water'];self.path=self.d['path'];self.assets={a['id']:a for a in r['assets']};self.objects={o['instanceId']:o for o in self.d['objects']}
  self.transitions=set();self.transition_errors=[];self.bins=defaultdict(list);self.rects=[];self.cache={};self.edge_cache={};self.observed_cache={};self.guardian_ids={g['instanceId'] for g in r.get('guardians',[])}
  for t in self.d['transitions']:
   dx,dy=DIRS.get(t.get('direction'),(0,0));x=t['cellX'];y=t['cellY'];xx=x+dx;yy=y+dy
   if not(0<=x<self.cols and 0<=y<self.rows and 0<=xx<self.cols and 0<=yy<self.rows):self.transition_errors.append({'id':t['id'],'reason':'out_of_bounds'});continue
   a=y*self.cols+x;b=yy*self.cols+xx
   if self.elev[a]!=t['from'] or self.elev[b]!=t['to'] or not(dx or dy):self.transition_errors.append({'id':t['id'],'reason':'elevation_contract_mismatch','actual':[self.elev[a],self.elev[b]],'declared':[t['from'],t['to']]});continue
   self.transitions.add((a,b));self.transitions.add((b,a))
  for o in self.d['objects']:
   if o.get('solid') is False:continue
   a=self.assets.get(o['assetId']);
   if not a:continue
   cb=a.get('collisionByDirection',{});rects=cb.get(o.get('direction','S'),cb.get('S',[]))
   for b in rects:self.add_rect(o['x']+b['offsetX'],o['y']+b['offsetY'],b['w'],b['h'],o.get('z',0),{'reason':'object','instanceId':o['instanceId'],'assetId':o['assetId'],'state':o.get('state'),'label':o.get('label')})
  for z in r.get('collisionZones',[]):self.add_rect(z['x'],z['y'],z['w'],z['h'],z.get('z'),{'reason':z.get('reason','collision-zone'),'zoneId':z.get('id')})
 def add_rect(self,x,y,w,h,z,info):
  if w<=0 or h<=0:return
  rec=(x,y,x+w,y+h,z,info);self.rects.append(rec)
  for yy in range(math.floor((y-5)/BIN),math.floor((y+h+5)/BIN)+1):
   for xx in range(math.floor((x-5)/BIN),math.floor((x+w+5)/BIN)+1):self.bins[(xx,yy)].append(rec)
 def cell(self,x,y):
  cx=min(self.cols-1,max(0,int(math.floor(x/self.tile))));cy=min(self.rows-1,max(0,int(math.floor(y/self.tile))));return cy*self.cols+cx
 def compatible(self,a,b):
  if self.elev[a]==self.elev[b]:return True
  ax=a%self.cols;ay=a//self.cols;bx=b%self.cols;by=b//self.cols;dx=abs(ax-bx);dy=abs(ay-by)
  if dx+dy==1:return(a,b)in self.transitions
  if dx==1 and dy==1:
   p=by*self.cols+ax;q=ay*self.cols+bx
   def edge(i,j):return self.elev[i]==self.elev[j] or (i,j)in self.transitions
   return (edge(a,p)and edge(p,b))or(edge(a,q)and edge(q,b))
  return False
 def blocked(self,x,y,r=5,ignore=None):
  key=(x,y)
  if r==5 and ignore is None and key in self.cache:return self.cache[key]
  result=self._blocked(x,y,r,ignore)
  if r==5 and ignore is None:self.cache[key]=result
  return result
 def _blocked(self,x,y,r,ignore):
  if x<r+1 or y<r+1 or x>self.w-r-1 or y>self.h-r-1:return {'reason':'bounds'}
  ci=self.cell(x,y);z=self.elev[ci];near=self.bins.get((int(x//BIN),int(y//BIN)),[])
  # Runtime evaluates collision zones before terrain; retain this diagnosis.
  for x0,y0,x1,y1,rz,info in near:
   if 'zoneId' not in info or (rz is not None and rz!=z):continue
   if x+r>x0 and x-r<x1 and y+r>y0 and y-r<y1:return info
  for dx,dy in [(0,0),(-r,-r),(r,-r),(-r,r),(r,r)]:
   ii=self.cell(x+dx,y+dy)
   if self.water[ii]!='none' and self.path[ii] not in ['wood_bridge','stone_bridge']:return {'reason':'water','cell':[ii%self.cols,ii//self.cols],'water':self.water[ii]}
   if not self.compatible(ci,ii):return {'reason':'elevation','cell':[ci%self.cols,ci//self.cols],'footCell':[ii%self.cols,ii//self.cols]}
  for x0,y0,x1,y1,rz,info in near:
   if 'instanceId' not in info or rz!=z or info['instanceId']==ignore:continue
   if x+r>x0 and x-r<x1 and y+r>y0 and y-r<y1:return info
  return None
 def observed(self,x,y):
  key=(x,y)
  if key in self.observed_cache:return self.observed_cache[key]
  z=self.elev[self.cell(x,y)];found=None
  for cfg in self.r.get('guardians',[]):
   o=self.objects.get(cfg['instanceId']);
   if not o or o.get('z',0)!=z or math.hypot(x-o['x'],y-o['y'])>=cfg.get('detectRadius',88):continue
   d=math.hypot(x-o['x'],y-o['y']);n=max(1,math.ceil(d/4));visible=True
   for i in range(1,n):
    px=o['x']+(x-o['x'])*i/n;py=o['y']+(y-o['y'])*i/n
    for x0,y0,x1,y1,rz,info in self.bins.get((int(px//BIN),int(py//BIN)),[]):
     if 'instanceId' not in info or info['instanceId'] in self.guardian_ids or rz!=z:continue
     if x0<px<x1 and y0<py<y1:visible=False;break
    if not visible:break
   if visible:found=cfg['instanceId'];break
  self.observed_cache[key]=found;return found
 def step(self,a,b,r=5,ignore=None,avoid=False):
  x,y=a;xx,yy=b;n=max(1,math.ceil(math.hypot(xx-x,yy-y)/2));previous=self.cell(x,y)
  for i in range(1,n+1):
   px=x+(xx-x)*i/n;py=y+(yy-y)*i/n;ci=self.cell(px,py)
   if not self.compatible(previous,ci):return {'reason':'elevation_edge','at':[px,py]}
   blocked=self.blocked(px,py,r,ignore)
   if blocked:return dict(blocked,at=[px,py])
   if avoid:
    observer=self.observed(px,py)
    if observer:return {'reason':'guardian_static_observation','instanceId':observer,'at':[px,py]}
   previous=ci
  return None
 def edge(self,a,b,avoid=False):
  key=(min(a,b),max(a,b),avoid)
  if key not in self.edge_cache:self.edge_cache[key]=self.step(a,b,avoid=avoid)
  return self.edge_cache[key]
 def seeds_for(self,p,avoid=False):
  if self.blocked(p['x'],p['y']) or(avoid and self.observed(p['x'],p['y'])):return []
  pts=[];cx=round(p['x']/8)*8;cy=round(p['y']/8)*8
  for dy in [-8,0,8]:
   for dx in [-8,0,8]:
    q=(cx+dx,cy+dy)
    if self.blocked(*q)or(avoid and self.observed(*q)):continue
    if not self.step((p['x'],p['y']),q,avoid=avoid):pts.append(q)
  return pts
 def bfs(self,start,avoid=False):
  seeds=self.seeds_for(start,avoid);parents={v:None for v in seeds};queue=deque(seeds)
  while queue:
   a=queue.popleft();x,y=a
   for q in [(x+8,y),(x-8,y),(x,y+8),(x,y-8)]:
    if q in parents or self.blocked(*q) or(avoid and self.observed(*q)):continue
    if self.edge(a,q,avoid):continue
    parents[q]=a;queue.append(q)
  return parents
 def probe(self,p,reachable,avoid=False,radius=None):
  x=p['x'];y=p['y'];block=self.blocked(x,y);found=None
  if radius is not None:
   for q in reachable:
    if self.elev[self.cell(*q)]==self.elev[self.cell(x,y)] and math.hypot(q[0]-x,q[1]-y)<radius:found=q;break
  elif not block:
   for q in self.seeds_for(p,avoid):
    if q in reachable:found=q;break
  result={'point':{'x':x,'y':y},'centerCollision':block,'reachable':found is not None}
  if radius is not None:result['interactionRadiusPx']=radius
  if found:result['reachableSample']=list(found)
  elif not block:result['reason']='disconnected_from_spawn_on_8px_grid'
  return result

started=time.time();reach_by_region={};report={'bundleSha256':hashlib.sha256(SNAPSHOT).hexdigest(),'bundleBytes':len(SNAPSHOT),'snapshotRevision':WORLD.get('revision'),
 'method':'Independent Python cardinal BFS, 8px grid, 5px feet with four corners, 2px segment subdivision, exact directional elevation transitions, static solid-object AABBs and collisionZones.',
 'scope':'Geometry only. Quest/portal gates are not evaluated or bypassed. No objects are removed. Static guardian avoidance is not a timed patrol or successful quest test.',
 'regions':{},'failures':[],'warnings':[]}
for rid,r in WORLD['regions'].items():
 t=time.time();g=Geometry(rid,r);d=r['document'];reach=g.bfs(d['spawn']);reach_by_region[rid]=set(reach);sp=g.blocked(d['spawn']['x'],d['spawn']['y'])
 points={**r.get('qa',{}).get('waypoints',{}),**r.get('qa',{}).get('points',{})};routes={k:g.probe(p,reach)for k,p in points.items()}
 portals={p['id']:g.probe(p,reach,radius=p['radiusPx'])for p in d['portals']}
 trans=[]
 for tr in d['transitions']:
  dx,dy=DIRS.get(tr['direction'],(0,0));a=((tr['cellX']+.5)*g.tile,(tr['cellY']+.5)*g.tile);b=(a[0]+dx*g.tile,a[1]+dy*g.tile)
  trans.append({'id':tr['id'],'low':list(a),'high':list(b),'crossingCollision':g.step(a,b),'reverseCollision':g.step(b,a),'lowReachable':g.probe({'x':a[0],'y':a[1]},reach)['reachable'],'highReachable':g.probe({'x':b[0],'y':b[1]},reach)['reachable']})
 rr={'spawn':d['spawn'],'spawnCollision':sp,'reachableSamples':len(reach),'solidCollisionRects':len(g.rects),'collisionZones':len(r.get('collisionZones',[])),'routes':routes,'portals':portals,'transitionContractErrors':g.transition_errors,'transitions':trans}
 if r.get('guardians'):
  safe=g.bfs(d['spawn'],avoid=True);guard_routes={k:g.probe(p,safe,avoid=True)for k,p in points.items()};patrol=[]
  for cfg in r['guardians']:
   o=g.objects[cfg['instanceId']];pts=[(o['x'],o['y'])]+[(p['x'],p['y'])if isinstance(p,dict)else tuple(p)for p in cfg.get('path',[])]
   for i in range(len(pts)-1):patrol.append({'guardian':cfg['instanceId'],'segment':i,'from':list(pts[i]),'to':list(pts[i+1]),'collision':g.step(pts[i],pts[i+1],r=4,ignore=cfg['instanceId'])})
  rr['staticGuardianAvoidance']={'guardianCount':len(r['guardians']),'reachableSamples':len(safe),'routes':guard_routes,'initialPatrolGeometry':patrol,'notProven':'moving patrol timing, actual frames, casting, enteredViaPortal or quest completion'}
 if sp:report['failures'].append({'region':rid,'kind':'spawn','point':d['spawn'],'collision':sp})
 for k,v in routes.items():
  if not v['reachable']:report['failures'].append({'region':rid,'kind':'qa_waypoint','id':k,**v})
 for k,v in portals.items():
  if not v['reachable']:report['failures'].append({'region':rid,'kind':'portal_interaction_geometry','id':k,**v})
  elif v['centerCollision']:report['warnings'].append({'region':rid,'kind':'portal_center_blocked_but_radius_reachable','id':k,**v})
 for tr in trans:
  if tr['crossingCollision'] or tr['reverseCollision']:report['failures'].append({'region':rid,'kind':'transition_crossing',**tr})
 for err in g.transition_errors:report['failures'].append({'region':rid,'kind':'transition_contract',**err})
 rr['elapsedSeconds']=round(time.time()-t,3);report['regions'][rid]=rr
 print(json.dumps({'region':rid,'seconds':rr['elapsedSeconds'],'reachable':len(reach),'badRoutes':[k for k,v in routes.items()if not v['reachable']],'badPortals':[k for k,v in portals.items()if not v['reachable']],'badTransitionCount':sum(bool(t['crossingCollision']or t['reverseCollision'])for t in trans)},ensure_ascii=False),flush=True)
 OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

# Arrival coordinates are checked on each target map's original geometry.
arrivals=[]
for rid,r in WORLD['regions'].items():
 for p in r['document']['portals']:
  target=p.get('targetRegionId');target_region=WORLD['regions'].get(target)
  if target_region is None:arrivals.append({'fromRegion':rid,'portalId':p['id'],'targetRegionId':target,'error':'missing_region'});continue
  target_doc=target_region['document'];target_portals={q['id']:q for q in target_doc['portals']};tp=p.get('targetPortalId');tg=Geometry(target,target_region)
  pt={'x':p.get('targetSpawnX',target_doc['spawn']['x']),'y':p.get('targetSpawnY',target_doc['spawn']['y'])};c=tg.blocked(pt['x'],pt['y'])
  connected=tg.probe(pt,reach_by_region[target])['reachable']
  a={'fromRegion':rid,'portalId':p['id'],'targetRegionId':target,'targetPortalId':tp,'targetPortalExists':tp in target_portals,'point':pt,'collision':c,'connectedToTargetDefaultSpawn':connected};arrivals.append(a)
  if c or tp not in target_portals or not connected:report['failures'].append({'region':rid,'kind':'portal_arrival',**a})
report['portalArrivals']=arrivals;report['elapsedSeconds']=round(time.time()-started,3);report['regionCount']=len(report['regions']);report['geometryIssueCount']=len(report['failures']);OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'complete':True,'regions':report['regionCount'],'geometryIssues':len(report['failures']),'warnings':len(report['warnings']),'seconds':report['elapsedSeconds'],'report':str(OUT)},ensure_ascii=False),flush=True)
