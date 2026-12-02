"""Verify reusable atlas reconstruction and package retained game capture evidence."""
import hashlib,json,re,shutil,sys
from collections import Counter, deque
from itertools import product
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
P=Path(__file__).parent
M=P/'03-dining-motion'
H=sys.argv[1]
pilot=Path(sys.argv[2])
shade=P/'05-maps'
def read(path):return json.loads(path.read_text())
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get(name):return Image.open(P/name)
motion=read(P/'runtime-motion.json')
scene=read(P/'runtime-second.json')
assert not motion['errors'] and not scene['errors']
scene_records=[r for r in scene['records'] if not r.get('contact')]
if (P/'runtime-forest.json').exists():
    forest=read(P/'runtime-forest.json')
    assert not forest['errors']
    scene_records=[r for r in scene_records if not r['file'].startswith('05-maps/')]+forest['records']
    scene['timing']=[r for r in scene['timing'] if r['mode'] not in ('birch-crossing','pond-loop')]+forest['timing']
tags=read(shade/'atlas-manifest.json')
atlas=get('05-maps/shared-atlas.png').convert('RGB')
tile=lambda a,i: a.crop((i%8*32,i//8*32,i%8*32+32,i//8*32+32))
result={}
sets=[]
for name in ('birch-crossing','pond-loop'):
    doc=read(shade/(name+'.json'))
    raster=get('05-maps/'+name+'-ground.png').convert('RGB')
    assert len(doc['atlasIndices'])==17 and all(len(x)==26 for x in doc['atlasIndices'])
    used=set()
    transparent_seams=0
    raw_aligned=0; max_border_delta=0
    for y,row in enumerate(doc['atlasIndices']):
        for x,i in enumerate(row):
            used.add(i);t=tile(atlas,i)
            assert ImageChops.difference(t,raster.crop((x*32,y*32,x*32+32,y*32+32))).getbbox() is None
            for xx,yy,horiz in [(x+1,y,True),(x,y+1,False)]:
                if not (xx<26 and yy<17):continue
                o=tile(atlas,doc['atlasIndices'][yy][xx])
                A=t.crop((31,0,32,32) if horiz else (0,31,32,32)); B=o.crop((0,0,1,32) if horiz else (0,0,32,1))
                mx=max(b for a,b in ImageChops.difference(A,B).getextrema())
                max_border_delta=max(max_border_delta,mx)
                raw_aligned+=int(mx==0)
    # BFS tests the actual atlas: each step crosses a walkable private edge
    # or broad mid-row, independent of the hand-authored route splines.
    def code(i):return (1,tags[i]['path']) if tags[i]['path'] else (0,0)
    road={(x,y) for y,line in enumerate(doc['atlasIndices']) for x,i in enumerate(line) if code(i)[0]==1 and code(i)[1]}
    edges=((1,0,2|8,1|4),(-1,0,1|4,2|8),(0,1,4|8,1|2),(0,-1,1|2,4|8))
    todo=deque([next(iter(road))]); seen=set(todo)
    while todo:
        x,y=todo.popleft();ii=code(doc['atlasIndices'][y][x])[1]
        for dx,dy,a,b in edges:
            X,Y=x+dx,y+dy
            if (X,Y) in road and (X,Y) not in seen and ii&a and code(doc['atlasIndices'][Y][X])[1]&b:
                todo.append((X,Y));seen.add((X,Y))
    row=next(r for r in scene_records if r['file']=='05-maps/'+name+'-game.png')
    order=row['order']; occluder=next(prop for prop in doc['placements'] if prop['sprite'] in ('oak-crown','pine-spire','birch-light'))
    i=order.index(['actor','npc_rec_a']);j=order.index(['prop',occluder['id']])
    assert i<j
    assert len(row['characters'])==5
    assert row['camera']['zoom']==1
    assert len(used)>=35
    assert raw_aligned==841
    result[name]={'totalTiles':442,'uniqueAtlasTiles':len(used),'exactAtlasReconstruction':True,'comparedTileEdges':841,'pixelIdenticalEdges':raw_aligned,'largestEdgeDelta':max_border_delta,'pathTiles':len(road),'connectedPathTiles':len(seen),'engineCanopyAfterElena':True,'occlusionProp':occluder['id'],'camera':row['camera']}
    sets.append(used)
assert len(set.intersection(*sets))>=25
result['sharedAtlasTiles']=len(set.intersection(*sets))
area=Counter()
for name in ('birch-crossing','pond-loop'):
 for a in read(shade/(name+'.json'))['placements']:area[a['sprite']]+=1
for prefix in ('sprites','tiles'):
    (shade/prefix).mkdir(exist_ok=True)
    for src in (pilot/prefix).glob('*.png'):
        if src.stem in ('oak-crown','pine-spire','birch-light'):
            src=P/'01-trees'/src.name
        elif prefix=='tiles' and not src.name.startswith('shadow-'):
            continue
        shutil.copyfile(src,shade/prefix/src.name)
# Standalone map payloads refer only to the included atlas, sprite and shadow images.
write(shade/'validation.json',result)
if (M/'validation.json').exists() and not (M/'left-00.png').exists():
    existing=read(P/'runtime-evidence.json')
    write(P/'runtime-evidence.json',{**scene,'gameCommit':H,'records':scene_records,'motion':existing['motion']})
    print(json.dumps({'maps':result,'motionEvidenceRetained':True}))
    sys.exit(0)
E=Image.new('RGB',(924,476),'#322920');d=ImageDraw.Draw(E)
phases=('approach','sit','eat','end','stand','leave')
tracks={}
for j,direction in enumerate(('left','down','right','up')):
    rows=[r for r in motion['records'] if re.fullmatch(f'03-dining-motion/{direction}-[0-9][0-9].png',r['file'])]
    assert tuple(dict.fromkeys(r['contact']['phase'] for r in rows))==phases
    reports={}
    src=[]
    for i,phase in enumerate(phases):
        matching=[r for r in rows if r['contact']['phase']==phase]
        rep=matching[len(matching)//2]
        original=get(rep['file']).convert('RGB')
        png=M/f'{direction}-{phase}.png'
        original.save(png,optimize=True)
        small=original.resize((151,92),Image.Resampling.NEAREST)
        E.paste(small,(i*154,j*119+18));d.text((i*154+4,j*119+4),direction+' / '+phase,fill='#efd6b2')
        reports[phase]={'frames':len(matching),'signed':sum(r['contact']['animation'] is not None for r in matching),'png':png.name,
                        'fallback':any(c['fallback'] for r in matching for c in r['characters'])}
    for row in rows:
        old=get(row['file']).convert('RGB')
        width=168; height=round(width*old.height/old.width)
        new=old.resize((width,height),Image.Resampling.NEAREST)
        src.append(new.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
    gif=M/f'sophia-{direction}.gif'
    src[0].save(gif,save_all=True,append_images=src[1:],duration=[v['holdMs'] for v in rows],loop=0,optimize=False)
    with Image.open(gif) as check:
        n=check.n_frames
        for i in range(n):check.seek(i);check.load()
        assert n>=12
    z=[r for r in rows if r['contact']['phase'] not in ('approach','leave')]
    assert len({tuple(r['contact']['seat']) for r in z})==1
    assert all(r['contact']['seat']==r['contact']['character'] for r in z)
    source=read(M/'source.json')
    c=z[0]['contact']['seat'];m=source['sit'];sa=m['seatAnchor']
    pelvis=[round(c[0]+((sa['x']-m['anchor'][0])*18/96),2),round(c[1]+((sa['y']-m['anchor'][1])*18/96),2)] if direction=='left' else None
    tracks[direction]={'gif':gif.name,'captures':len(rows),'gifFrames':n,'runtimeStatePhases':reports,
       'seatLogical':c,'leftSettledSeatAnchorLogical':pelvis,'verdict':'dev composite using approved left motions; physical quality pending independent review' if direction=='left' else 'blocked for action art; native trace falls back to idle during use'}
    # Compact archive. The exact stage PNGs remain, and every screenshot
    # is represented by its hash/pixel trace plus a frame in the GIF.
    for row in rows:
         f=P/row['file'];row['sha256']=sha(f);f.unlink()
E.save(M/'four-directions.png',optimize=True)
write(M/'validation.json',tracks)
write(P/'runtime-evidence.json',{**scene,'gameCommit':H,'records':scene_records,'motion':motion})
print(json.dumps({'maps':result,'animationGIFFrames':{k:v['gifFrames'] for k,v in tracks.items()}}))
