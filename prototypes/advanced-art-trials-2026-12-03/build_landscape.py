"""Create implicit-surface trees and reusable marching-square terrain tiles."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageColor
from random import Random
P=Path(__file__).parent
legacy=Path(sys.argv[1])
tree=P/'01-trees'
maps=P/'05-maps'
spec=json.loads((legacy/'forest-map.json').read_text())
RGB=lambda s: np.array(ImageColor.getrgb('#'+s))
NEAR=Image.Resampling.NEAREST
leaf={
 'oak-crown': ('26382c 35482f 465633 58683a 6e7840 87934a a1a459',[(48,35,28,26),(30,41,23,20),(66,47,24,22),(46,57,27,21),(26,58,17,16),(65,65,20,14),(46,22,21,16),(62,26,18,16)]),
 'pine-spire':('223730 304738 3d5840 4c6547 63784e 82945b a2aa70',[(34,17,6,13),(34,30,10,13),(31,43,13,14),(37,53,14,14),(31,65,19,14),(38,73,20,12),(30,83,23,12),(40,86,24,13),(29,96,22,9),(44,98,16,9)]),
 'birch-light':('343e2c 445530 566335 6a773b 818746 9d9d50 b2aa5c',[(37,22,16,17),(30,37,19,15),(47,36,18,19),(24,49,14,13),(47,53,20,12),(36,59,18,11),(57,44,14,12),(49,20,13,13)])
}
bark={
 'oak-crown':'2c2825 3b3129 4c3a2d 634734 825b3d a27950 b59165',
 'pine-spire':'2a2925 3e342a 58452f 735239 8f6243 aa8053 be9769',
 'birch-light':'3b3930 565046 706859 98846a b4a384 d4c2a0 e9d4ae'}
controls={
 'oak-crown':([(49,111,8),(49,101,6.1),(48,85,5.4),(45,72,5.0),(45,54,4.5),(47,39,2.2)], [[(48,91,4),(40,80,3),(30,67,2),(23,56,1)],[(46,78,3),(56,72,3),(70,54,1.5)],[(48,107,5),(43,109,3),(36,111,1.2)],[(51,106,4),(58,111,2.2),(62,111,1)]]),
 'pine-spire': ([(34,125,4.3),(34,113,3.8),(34,92,3.0),(33,60,2.1),(34,30,1.1)], [[(34,118,2.3),(30,123,1.7),(26,124,1)],[(36,118,2),(41,124,1.1)]]),
 'birch-light': ([(38,101,4.3),(37,89,3.4),(35,76,3),(35,62,2.8),(39,46,2.2),(39,24,1.0)], [[(36,79,2.3),(45,68,2),(49,53,1.4),(55,42,.9)],[(35,74,2),(29,64,2),(22,53,1.2)],[(38,96,2),(43,100,1.2)]])}
def make(k):
    width,height=spec['spriteSpecs'][k]['sourcePx']; yy,xx=np.mgrid[:height,:width].astype(float)
    # Two scales of bounded smooth noise move contour clusters coherently.
    phase={'oak-crown':1.8,'pine-spire':3.1,'birch-light':5.2}[k]
    r=Random(round(phase*100)); patch=np.zeros_like(xx)
    for _ in range(180):
        ix=r.uniform(1,width-1); iy=r.uniform(4,height*.82)
        ax=r.uniform(1.0,3.2); ay=r.uniform(1.4,3.8)
        patch+=r.uniform(-.85,.88)*np.exp(-.5*(((xx-ix)/ax)**2+((yy-iy)/ay)**2))
    patch+=.20*np.sin(xx*.37+yy*.59+phase)+.10*np.cos(yy*.21-xx*.38)
    patch=np.clip(patch,-1.9,1.9)
    wobble=(np.sin(xx*.73+yy*.63+phase)+.55*np.sin(xx*1.59-yy*.82))*.43
    pal, lobes=leaf[k]
    bodies=[]
    for i,(a,b,rx,ry) in enumerate(lobes):
        q=((xx-a)/rx)**2+((yy-b)/ry)**2
        if k=='pine-spire':
            # Width broadens toward the tips of each drooping whorl.
            q=((xx-a)/(rx*(.75+.37*np.clip((yy-b)/ry,-.9,.9))))**2+((yy-b)/ry)**2
        surface=np.maximum(0,1-q)
        bodies.append(np.where(q<1 + (patch*.081+wobble*.050), np.sqrt(surface)*min(rx,ry)*.72+1.9+.17*(len(lobes)-i), -80))
    layers=np.stack(bodies)
    z=layers.max(axis=0)
    canopy=z>0
    # Quasi-orthographic projection with dominant high-left warm light.
    softened=(z+np.roll(z,1,0)+np.roll(z,-1,0)+np.roll(z,1,1)+np.roll(z,-1,1))/5
    dy,dx=np.gradient(softened)
    light=(.44*dx+.58*dy+.8)/np.sqrt(1+dx**2+dy**2)
    lit=3.05+light*1.96+patch*.82
    lit-=np.clip((yy-max(b for _,b,_,_ in lobes)*.6)*.045,-.42,1.5)
    # Selected connected highlight clusters are coherent islands, not dithering.
    lit+=np.where((patch>.72)&(light>.91)&(xx<width*.72),.65,0)
    # Hold edge hue with local shadow and light, no uniform black stroke.
    leaf_edge=canopy & (~np.roll(canopy,1,0)|~np.roll(canopy,-1,0)|~np.roll(canopy,1,1)|~np.roll(canopy,-1,1))
    lit=np.where(leaf_edge, np.minimum(lit-1.05, np.where((dx>.15)&(dy>.15),4.1,2.85)),lit)
    if k=='pine-spire':
        lit+=np.where((np.sin(yy*.60+np.abs(xx-34)*.24)>.66)&(patch>.17)&(light>.4),.68,-.18)
    if k=='birch-light':
        lit+=np.where((patch>.75)&(yy<51),.58,0)
    img=np.zeros((height,width,4),np.uint8)
    # Smooth curved branch radii and stepped grain, independent from canopy geometry.
    trunk=np.full((height,width),-99.)
    grain=np.zeros((height,width))
    main, branches=controls[k]
    for branch in [main]+branches:
        for (ax,ay,ar),(bx,by,br) in zip(branch,branch[1:]):
            vx,vy=bx-ax,by-ay
            t=np.clip(((xx-ax)*vx+(yy-ay)*vy)/(vx*vx+vy*vy),0,1)
            rx=xx-ax-t*vx; ry=yy-ay-t*vy
            rad=ar+(br-ar)*t
            dist=rad-np.hypot(rx,ry)
            side=rx/np.maximum(rad,1)
            pattern=(np.sin(xx*1.39+yy*.27+np.sin(yy*.158)*1.7)+.50*np.sin(xx*2.13-yy*.21))
            value=4.05-side*2.65+pattern*.62+patch*.17
            if k=='birch-light':
                notch=(np.sin(yy*1.02 + np.sin(xx*.55)*.75)>.69)&(np.sin(yy*.64+xx*.21+phase)>.11)
                value+=.75-np.where(notch,2.45,0)
            value-=np.where(dist<.82,.88,0)
            grain=np.where(dist>trunk,value,grain)
            trunk=np.maximum(trunk,dist)
    def ink(mask,levels,palette):
        shades=np.asarray([RGB(t) for t in palette.split()],np.uint8)
        img[mask,:3]=shades[np.clip(np.round(levels[mask]).astype(int),0,6)]
        img[mask,3]=255
    ink(trunk>0,grain,bark[k]); ink(canopy,lit,pal)
    out=Image.fromarray(img)
    assert img[spec['spriteSpecs'][k]['footOriginSourcePx'][1]-2, width//2,3]
    out.save(tree/(k+'.png'),optimize=True)
    return out

sheet=Image.new('RGB',(432,422),'#394940'); d=ImageDraw.Draw(sheet)
metrics={}
for u,k in enumerate(leaf):
    old=Image.open(legacy/spec['spriteSpecs'][k]['file']).convert('RGBA')
    new=make(k)
    footY=26+130*(u+1)-10
    for v,im in enumerate((old,new)):
        pivot=spec['spriteSpecs'][k]['footOriginSourcePx']
        for zoom,cx in [(1,75),(.5,163)]:
            art=im.resize((int(im.width*zoom),int(im.height*zoom)),NEAR)
            sheet.paste(art,(v*216+cx-int(pivot[0]*zoom),footY-int(pivot[1]*zoom)),art)
    d.text((5,footY+2),k,fill='#e3dabb')
    metrics[k]={'oldColors':len(old.getcolors(65536))-1,'newColors':len(new.getcolors(65536))-1,'canvas':new.size,'floorPivot':spec['spriteSpecs'][k]['footOriginSourcePx']}
for i,tag in enumerate(('Pilot   1x + game scale','Candidate   1x + game scale')):
    d.text((15+i*216,9),tag,fill='#f1e9d0')
sheet.save(tree/'comparison.png',optimize=True)
(tree/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')

# Pixel masks are assembled from tile corner occupancy. North/east borders
# always use the same transition equations for their two shared corners.
cols,rows=26,17
size=32
y,x=np.mgrid[0:size,0:size].astype(float)
u=x/(size-1); v=y/(size-1)
wobble=np.sin(x*np.pi/(size-1))*np.sin(y*np.pi/(size-1))
weights=((1-u)*(1-v),u*(1-v),(1-u)*v,u*v)
def texture(path):
    return np.asarray(Image.open(legacy/'tiles'/path).convert('RGB').resize((32,32),NEAR)).copy()
grade={
 'g':'646e47 687149 6c754c 70794f 747e52',
 'p':'a78f62 ac9467 b39a6b ba9e6f bea473',
 'w':'375e56 3b645a 41695e 456d62 486f65'}
def seamless(kind,variant):
    # Independent octave grids share the same toroidal base edge. Extra
    # mottling fades at the boundary, so tiles may be swapped individually.
    rng=Random({'g':12,'p':18,'w':24}[kind])
    macro=np.zeros_like(x)
    for n,amplitude in ((4,.85),(7,.34),(13,.21)):
        field=np.array([[rng.uniform(-1,1) for _ in range(n)] for _ in range(n)])
        gx=u*n;gy=v*n
        i=np.floor(gx).astype(int)%n;j=np.floor(gy).astype(int)%n
        dx0=gx%1; dy0=gy%1
        dx0=dx0*dx0*(3-2*dx0);dy0=dy0*dy0*(3-2*dy0)
        macro+=amplitude*((1-dx0)*(1-dy0)*field[j,i]+dx0*(1-dy0)*field[j,(i+1)%n]+(1-dx0)*dy0*field[(j+1)%n,i]+dx0*dy0*field[(j+1)%n,(i+1)%n])
    rgb=np.asarray([RGB(c) for c in grade[kind].split()],np.uint8)
    levels=np.clip(np.round(2+1.15*macro+wobble*(.22*np.sin(x*.29+y*.34+variant*3.9))),0,4).astype(int)
    return rgb[levels]
palettes={(k,i):seamless(k,i) for k in grade for i in range(2)}
def mask(code,variant):
    bits=[bool(code&(1<<i)) for i in range(4)]
    alpha=sum(a*b for a,b in zip(weights,bits))
    alpha+=wobble*(.057*np.sin(x*.30+y*.48+variant)+.031*np.cos(x*.71-y*.40))
    return alpha

def make_tile(path,water,variant):
    # Apply both fields in mixed shore/path tiles, so no band is replaced
    # across an edge when a corner touches water in only one of two cells.
    base=palettes['g',variant].copy()
    if path:
        alpha=mask(path,variant)
        target=palettes['p',variant]
        base[alpha>.40]=(126,123,80)
        base[alpha>=.52]=target[alpha>=.52]
    if water:
        alpha=mask(water,variant)
        target=palettes['w',variant]
        base[alpha>.34]=(103,117,80)
        base[alpha>.45]=(139,144,92)
        base[alpha>.51]=(75,116,101)
        base[alpha>.60]=target[alpha>.60]
        glint=(wobble>.10)&(np.sin(x*.23+y*.48+variant)>.94)&(np.sin(x*.41-y*.66)>.42)
        bright=glint&(alpha>.81); base[bright]=np.minimum(base[bright].astype('i')+[7,12,10],255)
    return Image.fromarray(base.astype('uint8'))
tiles={}; arts=[]; tags=[]
def tile_id(path,water,var):
    key=(path,water,var)
    if key not in tiles:
        tiles[key]=len(arts); arts.append(make_tile(path,water,var));tags.append({'path':path,'water':water,'variant':var})
    return tiles[key]
for pth,wt in [(0,0)]+[(j,0) for j in range(1,16)]+[(0,j) for j in range(1,16)]:
    for variant in (0,1):tile_id(pth,wt,variant)
pending=[]

def segmentdist(x,y,A,B):
    a,b=A;c,d=B; ux,uy=c-a,d-b;t=max(0,min(1,((x-a)*ux+(y-b)*uy)/(ux*ux+uy*uy)))
    return math.hypot(x-a-t*ux,y-b-t*uy)
configs=[
 ('birch-crossing', [[(4,17),(7,13),(10,11),(12,8),(12,5),(9,2),(8,0)],[(11,9),(15,8),(17,6),(20,4),(24,3)],[(11,10),(15,12),(19,13),(26,12)]], [(20.6,8.9,3.4,2.15),(22.5,8.5,2.3,1.8)], (12,10), 483),
 ('pond-loop', [[(16,17),(14,14),(11,11),(8,9),(7,5),(9,3),(14,3),(17,5),(17,8),(15,10),(11,11)],[(15,10),(19,12),(22,11),(26,9)],[(9,3),(7,1),(5,0)]], [(12.2,6.6,3.3,2.25),(11,7.3,2.,1.6)], (18,11), 652)]
for name,routes,pond,clearing,seed in configs:
    rr=Random(seed)
    ds=lambda i,j: min(segmentdist(i,j,a,b) for route in routes for a,b in zip(route,route[1:]))
    lake=lambda i,j: min(((i-a)/r)**2+((j-b)/s)**2 for a,b,r,s in pond)<1
    mat=[]
    for j in range(rows):
        row=[]
        for i in range(cols):
            corners=((i,j),(i+1,j),(i,j+1),(i+1,j+1))
            wm=sum(1<<k for k,(a,b) in enumerate(corners) if lake(a,b))
            pm=sum(1<<k for k,(a,b) in enumerate(corners) if ds(a,b)<.75)
            row.append(tile_id(pm&~wm,wm,rr.randrange(2)))
        mat.append(row)
    rocks=['rock-1','rock-2','rock-3']; plants=['grass-tuft-1','grass-tuft-2','grass-tuft-3','berry-ripe','herb-ready']
    positions=[]
    def emit(sprite,i,j):
        positions.append({'id':f'prop-{len(positions)}','sprite':sprite,'foot':[round(16*i),round(16*j)]})
    for _,i,j in [(k,i,j) for i,j in [(1.8,3.4),(4.0,3.6),(3.7,6.9),(2.1,10.5),(4.7,13.5),(5.8,6.3),(7,15.3),(22.5,3.5),(24.7,5.8),(24.5,14.2),(21.8,15.3),(19.4,15.3),(16.7,2.0),(12.1,2.4),(6.7,3.3)] for k in ['']]:
        if ds(i,j)>.95 and not lake(i,j):
            emit(rr.choice(list(leaf)),i,j)
    for _ in range(52):
        i=rr.uniform(1,25);j=rr.uniform(2,16)
        if ds(i,j)<1.1 or lake(i,j) or math.dist((i,j),clearing)<2.05 or any(math.dist((i,j),(p['foot'][0]/16,p['foot'][1]/16))<.7 for p in positions):continue
        emit(rr.choice(plants*3+rocks),i,j)
    for i,j in [(17,5.2),(20,5.2),(15.7,8.6),(8.5,12.1),(6.5,11.2)]:
        if not lake(i,j) and ds(i,j)>1.25:emit('weathered-stele' if len(positions)%2 else 'low-wall-ruin',i,j)
    # Place an actor immediately behind one planted canopy to exercise game y-sorting.
    occluder=next(p for p in positions if p['sprite'] in leaf)
    ox,oy=occluder['foot']
    actors=[dict(spec['actors'][n],foot=[round((clearing[0]+n*.88)*16),round((clearing[1]+(n%2)*.8)*16)]) for n in range(5)]
    actors[1]['foot']=[ox+7,oy-11]
    doc=dict(spec,groundFile=name+'-ground.png',placements=positions,actors=actors,atlasIndices=mat,terrainAtlas='shared-atlas.png',atlasColumns=8,atlasTileCount=0,groundApproach={'mode':'separate path + water masks, with mixed transition tiles; two shared variants','cornerBits':['northwest','northeast','southwest','southeast'],'routeTilePoints':routes,'waterEllipses':pond,'clearingOriginTiles':clearing},harvestFixture={},declaredBlocking=[],baselineTileKinds=[['wood_floor']*cols for _ in range(rows)])
    pending.append((name,doc))
    assert len(positions)>18 and 12<len({v for row in mat for v in row})<80
    print(name,len(positions),'props and',len({v for row in mat for v in row}),'atlas tiles')
atlas=Image.new('RGB',(32*8,32*math.ceil(len(arts)/8)))
for i,img in enumerate(arts):atlas.paste(img,(i%8*32,i//8*32))
atlas.save(maps/'shared-atlas.png',optimize=True)
(maps/'atlas-manifest.json').write_text(json.dumps(tags,separators=(',',':'))+'\n')
for name,doc in pending:
    doc['atlasTileCount']=len(arts)
    art=Image.new('RGB',(cols*32,rows*32))
    for j,row in enumerate(doc['atlasIndices']):
        for i,k in enumerate(row):art.paste(arts[k],(i*32,j*32))
    art.save(maps/(name+'-ground.png'),optimize=True)
    (maps/(name+'.json')).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n')
