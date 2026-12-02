"""Build a continuous 16-logical-pixel-grid forest map, then export its 32px tiles."""
import math,json
from pathlib import Path
from random import Random
from collections import defaultdict
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parents[1]
tiles=root/"tiles";tiles.mkdir(exist_ok=True)
W,H,S=416,272,2
routes=[[(101,282),(119,247),(130,223),(150,198),(171,174),(178,148),(163,126),
         (142,108),(109,96),(84,76)],
        [(172,154),(202,144),(221,130),(242,104),(261,83),(289,67),(317,52)],
        [(173,170),(207,173),(230,189),(260,205),(299,217),(356,217),(383,206)]]
path_segments=[]
for index,route in enumerate(routes):
    for k,((ax,ay),(bx,by)) in enumerate(zip(route,route[1:])):
        dx,dy=bx-ax,by-ay
        path_segments.append((ax,ay,dx,dy,1/(dx*dx+dy*dy),8.4-index*.95 +(k%3)*.78))
lake=[(320,149,43,27),(337,142,26,21),(305,160,25,16)]
PAL={
 "g":("#667048","#6c764a","#737c50","#7b8254"),
 "d":("#9c8459","#a88f63","#b19769","#bd9e6a"),
 "w":("#385d58","#406960","#4e776b","#668677"),
}
def gd(x,y):
    wave=(math.sin(x*.073+y*.102)+.53*math.sin(x*.153-y*.166)
          +.25*math.sin(x*.29+y*.29))
    base=1 if wave>=-.36 else 0
    meadow=((x-184)/139)**2+((y-151)/104)**2
    if meadow<1 and wave>.25:base+=1
    if meadow<.65 and wave>1.28:base+=1
    pg=((x-135)/39)**2+((y-180)/24)**2
    if pg<.75+.13*math.sin(x*.19+y*.23):
        base=2+int(math.sin(x*.14-y*.1)>.61)
    return min(3,base)
def distance(x,y):
    best=99999
    for ax,ay,dx,dy,inv,r in path_segments:
        u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)*inv))
        # Small bevels and traversable width are separate properties.
        dd=(x-ax-u*dx)**2+(y-ay-u*dy)**2
        best=min(best, math.sqrt(dd)-r)
    return best
def lake_depth(x,y):
    return min((math.hypot((x-a)/rx,(y-b)/ry)-1)*min(rx,ry) for a,b,rx,ry in lake)
def kind(x,y):
    if lake_depth(x,y)<-.7: return "w"
    return "d" if distance(x,y)<-.3 else "g"

ground=Image.new("RGB",(W*S,H*S));p=ground.load()
classmap=Image.new("L",ground.size);cm=classmap.load()
# Evaluate art in world space. Stair-step quantisation and differing cluster
# lengths prevent isolated square-tile seams and high-frequency dithering.
for yy in range(H*S):
 y=yy/S
 for xx in range(W*S):
    x=xx/S
    jag=(math.sin(x*.46+y*.31)+.55*math.sin(x*.88-y*.49))*.63
    grass=gd(x,y)
    pond=lake_depth(x,y)+jag*.9
    if pond<-1.3:
        z=0 if pond<-10 else 1 if pond<-4 else 2 if pond<-2.4 else 3
        p[xx,yy]=tuple(bytes.fromhex(PAL["w"][z][1:]));cm[xx,yy]=2
        continue
    if pond<.2:
        p[xx,yy]=(108,123,82) if jag>-.18 else (115,128,91)
        cm[xx,yy]=2
        continue
    if pond<1.6:
        p[xx,yy]=(141,133,89) if jag>.14 else (126,126,82)
        cm[xx,yy]=0
        continue
    road=distance(x,y)+jag
    if road<-2.5:
        ri=1+int(math.sin(.105*x+.17*y)>0.38)
        if .8<math.sin(.37*x) and math.sin(.29*y)>.5: ri=min(3,ri+1)
        p[xx,yy]=tuple(bytes.fromhex(PAL["d"][ri][1:]));cm[xx,yy]=1
    elif road<-.35:
        p[xx,yy]=(144,124,82) if road<-1.1 else (133,119,78);cm[xx,yy]=1
    elif road<1.45:
        p[xx,yy]=(122,120,76);cm[xx,yy]=0
    else:
        p[xx,yy]=tuple(bytes.fromhex(PAL["g"][grass][1:]));cm[xx,yy]=0

def line(d,points,color,width=1):
    d.line([(round(x*S),round(y*S)) for x,y in points],fill=color,width=width)

d=ImageDraw.Draw(ground)
rng=Random(4216)
for i in range(1860):
    x,y=rng.randrange(2,W*2-11)/2,rng.randrange(2,H*2-5)/2
    w=rng.choice((1,1.5,2.5,3,4))
    tt=cm[round(x*S),round(y*S)]
    if not all(cm[round((x+t)*S),round((y+.5)*S)]==tt for t in (0,w)):continue
    if tt==0 and distance(x,y)>1.7 and lake_depth(x,y)>2:
        i0=gd(x,y)
        base=PAL["g"][i0]
        light=["#6e7b4a","#7c8754","#82915d","#929766"][i0]
        shade=["#556447","#627249","#68784e","#707f51"][i0]
        if i%5 in (0,1):
            line(d,[(x,y),(x+.6,y-.45),(x+w,y-.5)],light)
            line(d,[(x+.5,y+.55),(x+w-.55,y+.55)],shade)
        elif i%5==2:
            line(d,[(x,y+.5),(x+.75,y+.3),(x+w,y+.3)],shade)
        elif i%5==4:
            line(d,[(x,y+.7),(x+.6,y+.2),(x+1,y+.1)],light)
    elif tt==1 and distance(x,y)<-2.2 and i%4 in (0,2):
        line(d,[(x,y),(x+1,y-.25),(x+w,y)],"#b79a69" if i%4==2 else "#968056")
        if i%9==0:
            line(d,[(x+1,y+.75),(x+w-.35,y+.75)],"#8f7951")
    elif tt==2 and lake_depth(x,y)<-2 and i%6==2:
        c="#567a69" if lake_depth(x,y)<-7 else "#84917a"
        line(d,[(x,y),(x+1.5,y-.35),(x+w+.7,y-.35)],c)

# Reeds and the edges of calmer areas share the shore palette. All art stays on
# the floor plane, so separate large objects continue to sort with characters.
for x,y,k in [(285,141,3),(306,124,3),(330,122,2),(346,126,4),(356,150,4),
              (339,172,4),(315,177,3),(285,169,2),(288,155,3)]:
    for j in range(k):
        a=x+j*1.15
        line(d,[(a,y),(a-.1,y-2-j*.16),(a-.6,y-3-j*.2)],"#53654b")
        line(d,[(a+.5,y-.1),(a+.7,y-2-j*.1),(a+1.45,y-2.8)],"#879061")
for x,y,width in [(314,139,11),(329,150,8),(338,145,6),(317,163,8),(303,153,5),
                  (345,152,5),(350,142,6),(307,164,4)]:
    line(d,[(x,y),(x+2,y-.5),(x+width-1,y-.5),(x+width,y-1)],"#608579")
    line(d,[(x+2,y+.7),(x+width-2,y+.7)],"#355d55")

ground.save(root/"forest-ground.png",optimize=True)

rows=[]; clips=[]; pure=defaultdict(list); edges=defaultdict(list)
bytes_to_atlas={}; all_tiles=[]
for row in range(17):
    rowmap=[]; rkind=[]
    for col in range(26):
        bounds=(col*32,row*32,col*32+32,row*32+32)
        chunk=ground.crop(bounds)
        key=chunk.tobytes()
        if key not in bytes_to_atlas:
            bytes_to_atlas[key]=len(all_tiles);all_tiles.append(chunk)
        index=bytes_to_atlas[key]
        rowmap.append(index)
        cnt=classmap.crop(bounds).histogram()
        coarse=max(range(3),key=lambda i:cnt[i])
        rkind.append(["grass_meadow","dirt_path","water_river"][coarse])
        if min(sorted(cnt[:3])[-2:])<2:
            pure[coarse].append((col,row,index,cnt[coarse]))
        elif cnt[1]>0 and cnt[0]>0:
            code=str(int(cnt[1]>=512))
            edges["path"].append((col,row,index,abs(cnt[1]-480)))
        elif cnt[2]>0 and cnt[0]>0:
            edges["shore"].append((col,row,index,abs(cnt[2]-490)))
    rows.append(rowmap)
    clips.append(rkind)
cols=24
atlas=Image.new("RGB",(cols*32,math.ceil(len(all_tiles)/cols)*32))
for i,img in enumerate(all_tiles):atlas.paste(img,((i%cols)*32,(i//cols)*32))
atlas.save(tiles/"terrain-atlas.png",optimize=True)
sample_info={}
for family,k,coords in (("grass",0,[(5,10),(11,8),(16,11)]),("path",1,[(8,14),(16,13)]),("pond",2,[(20,9)])):
    candidates=pure[k] if pure[k] else [(x,y,t,1024) for y,r in enumerate(rows) for x,t in enumerate(r) if clips[y][x]==["grass_meadow","dirt_path","water_river"][k]]
    used=set()
    for i,(x,y) in enumerate(coords,1):
        c=min((sc for sc in candidates if sc[2] not in used),key=lambda sc:abs(x-sc[0])+abs(y-sc[1]))
        used.add(c[2])
        name=f"{family}-{i}"
        all_tiles[c[2]].save(tiles/(name+".png"),optimize=True)
        sample_info[name]=dict(atlasId=c[2],mapCell=c[:2],kind=family)
for family,coords in (("path",[(8,11),(11,10),(13,10),(7,15)]),
                      ("shore",[(20,7),(22,9),(20,11),(17,9)])):
    candidates=edges[family];used=set()
    for i,(x,y) in enumerate(coords,1):
        c=min((sc for sc in candidates if sc[2] not in used),key=lambda sc:100*(abs(x-sc[0])+abs(y-sc[1]))+sc[3])
        used.add(c[2])
        name=f"{family}-edge-{i}"
        all_tiles[c[2]].save(tiles/(name+".png"),optimize=True)
        sample_info[name]=dict(atlasId=c[2],mapCell=c[:2],kind="transition")

placements=[
 ("pine-spire",26,72),("birch-light",52,67),("oak-crown",87,57),("pine-spire",126,69),
 ("oak-crown",193,58),("birch-light",229,81),("pine-spire",270,72),
 ("birch-light",304,87),("oak-crown",344,62),("pine-spire",391,84),
 ("oak-crown",30,105),("pine-spire",22,171),("birch-light",50,189),("oak-crown",26,239),
 ("pine-spire",62,261),("birch-light",82,237),("pine-spire",148,263),
 ("oak-crown",190,267),("birch-light",267,267),("pine-spire",306,249),("oak-crown",362,265),
 ("birch-light",396,240),("pine-spire",398,183),("oak-crown",383,123),
 ("oak-stump",123,91),("pine-stump",240,205),("birch-stump",365,188),("old-stump",53,145),
 ("weathered-stele",66,99),("low-wall-ruin",70,84),("rock-1",107,82),
 ("rock-2",269,159),("rock-3",345,190),("rock-1",63,211),
 ("rock-2",370,109),("rock-3",224,67),
 ("grass-tuft-1",40,127),("grass-tuft-2",106,156),("grass-tuft-3",147,145),
 ("grass-tuft-3",276,129),("grass-tuft-1",344,117),("grass-tuft-2",365,176),
 ("grass-tuft-2",238,165),("grass-tuft-1",273,228),("grass-tuft-3",82,180),
 ("grass-tuft-1",206,224),("grass-tuft-3",158,228),
 ("berry-ripe",108,121),("berry-picked",262,119),("berry-ripe",93,216),
 ("herb-ready",144,158),("herb-removed",235,185),("herb-ready",276,101)
]
actors=[
 {"key":"manager","kind":"staff","foot":[185,185],"facing":"right"},
 {"key":"receptionist_a","kind":"staff","foot":[152,180],"facing":"down"},
 {"key":"receptionist_b","kind":"staff","foot":[207,155],"facing":"left"},
 {"key":"slime","kind":"monster","foot":[229,101],"facing":"down"},
 {"key":"goblin","kind":"monster","foot":[271,207],"facing":"left"},
]
sprite_sizes={}
for path in sorted((root/"sprites").glob("*.png")):
    art=Image.open(path)
    a,b,c,d=art.getbbox()
    sprite_sizes[path.stem]={"file":"sprites/"+path.name,
      "sourcePx":list(art.size),"logicalDrawPx":[v/2 for v in art.size],
      "footOriginSourcePx":[art.width//2,d-1],
      "visibleBounds":[a,b,c,d]}
tx=[]
for i,(key,x,y) in enumerate(placements):
    have=sprite_sizes[key]
    tx.append({"id":f"forest-qa-{i:02d}","sprite":key,"foot":[x,y],
               "sourcePivot":have["footOriginSourcePx"],"sortY":y})
assembly={
  "status":"outdoor art pilot","tileCount":[26,17],"logicalTilePx":16,"sourceTilePx":32,
  "logicalMapPx":[W,H],"groundFile":"forest-ground.png","terrainAtlas":"tiles/terrain-atlas.png",
  "atlasColumns":cols,"atlasTileCount":len(all_tiles),"atlasIndices":rows,"baselineTileKinds":clips,
  "paintedRegionSamples":sample_info,"placements":tx,"actors":actors,"spriteSpecs":sprite_sizes,
  "origin":"top-left; positions use world logical pixels; Y-sort uses foot",
  "interactionArt":{
     "oak":{"standing":"oak-crown","felled":"oak-stump"},
     "pine":{"standing":"pine-spire","felled":"pine-stump"},
     "birch":{"standing":"birch-light","felled":"birch-stump"},
     "berry":{"ripe":"berry-ripe","picked":"berry-picked"},
     "herb":{"available":"herb-ready","removed":"herb-removed"}
  },
  "declaredBlocking":"pond cells water_river; trunk/rock/blocker placement and passability remain handoff",
  "clearing":{"center":[135,180],"approximateLogicalRadii":[39,24],
              "source":"connected lower-west grass beside the central trail"},
  "interactionImplementation":False,
  "groundApproach":"seam-continuous field and authored clusters, exported as independently usable atlas cells"
}
(root/"forest-map.json").write_text(json.dumps(assembly,ensure_ascii=False,separators=(",",":"))+"\n")
print("Created",len(all_tiles),"atlas cells",len(sample_info),"tile sample PNGs",len(placements),"prop placements")
