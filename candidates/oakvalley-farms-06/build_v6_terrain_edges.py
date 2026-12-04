"""Source-pixel preserving terrain boundary adapters for the V6 candidate.

The caller supplies a deep copy of V5. This module never reads or writes a V5
output file. All RGB comes from supplied originals; only technical alpha changes.
"""
from pathlib import Path
from PIL import Image
import base64, copy, hashlib, io, json, math, random
from functools import lru_cache
import numpy as np

FLOOR_REL='building_work/A04/Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png'
FLOOR_SHA='9c30bb02ff1f776ed6a036270af63d9ad2e369c37c68440f28b1a87ad0d44891'
PACK_SHA='d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'
NATIVE_EDGES={'left':(224,32,16,16),'right':(160,32,16,16),'top':(192,64,16,16),'bottom':(192,0,16,16)}
FARM_CORNER_RECTS={'top_left':(208,48,16,16),'top_right':(176,48,16,16),'bottom_left':(208,16,16,16)}
PLOTS=[(272,592,64,64),(520,768,64,64),(928,192,80,64)]
VALID=[0,1,2,3,4,6,7,8,9,11,12,13,14]
PHASES=8

def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def _decode(world,key):return Image.open(io.BytesIO(base64.b64decode(world['images'][key].split(',',1)[1]))).convert('RGBA')
def _floor(root):
    p=Path(root)/FLOOR_REL
    assert _sha(p.read_bytes())==FLOOR_SHA
    return Image.open(p).convert('RGBA')

def _profiles(im):
    result={}
    for side,(x,y,w,h) in NATIVE_EDGES.items():
        a=np.array(im.crop((x,y,x+w,y+h)))[:,:,3]>0;values=[]
        for j in range(16):
            v=a[j,:] if side in ('left','right') else a[:,j]
            if side in ('right','bottom'):v=v[::-1]
            values.append(next((i for i,p in enumerate(v) if p),16))
        result[side]=values
    return result

def _edge_run(profile,length,seed,side):
    rng=random.Random(seed+{'left':11,'right':31,'top':59,'bottom':83}[side]);out=[]
    while len(out)<length:
        start=rng.randrange(16);count=rng.randint(4,8)
        for j in range(count):
            n=profile[(start+j)%16]
            out.append(max(2,min(6,n if side=='left' else n+2)))
    return out[:length]

def _trim_tile(original,mask,phase,profiles):
    """Nibble inward from actual original alpha, not merely from tile bounds."""
    old=np.array(original)>0;new=old.copy()
    if mask==0:return original.copy()
    runs={s:_edge_run(p,16,phase*271+mask*17,s) for s,p in profiles.items()}
    for y in range(16):
        xs=np.flatnonzero(old[y,:])
        if not len(xs):continue
        lo,hi=int(xs[0]),int(xs[-1]);cap=max(0,(hi-lo+1)//3)
        left=(mask&9)==9 or (lo>0 and ((y<8 and mask&1) or (y>=8 and mask&8)))
        right=(mask&6)==6 or (hi<15 and ((y<8 and mask&2) or (y>=8 and mask&4)))
        if left:new[y,lo:lo+min(cap,runs['left'][y])]=False
        if right:new[y,hi-min(cap,runs['right'][y])+1:hi+1]=False
    for x in range(16):
        ys=np.flatnonzero(old[:,x])
        if not len(ys):continue
        lo,hi=int(ys[0]),int(ys[-1]);cap=max(0,(hi-lo+1)//3)
        top=(mask&3)==3 or (lo>0 and ((x<8 and mask&1) or (x>=8 and mask&2)))
        bottom=(mask&12)==12 or (hi<15 and ((x<8 and mask&8) or (x>=8 and mask&4)))
        if top:new[lo:lo+min(cap,runs['top'][x]),x]=False
        if bottom:new[hi-min(cap,runs['bottom'][x])+1:hi+1,x]=False
    assert not np.any(new & ~old)
    return Image.fromarray(new.astype('uint8')*255)

@lru_cache(maxsize=128)
def _world_knots(side,band,profile):
    """A continuous world-space contour; never restart at a 16px tile join."""
    code={'left':11,'right':31,'top':59,'bottom':83}[side]
    rng=random.Random(606127+code*131+band*1009)
    low,high=min(profile),max(profile)
    levels=sorted({round((v-low)*6/(high-low or 1)) for v in profile})
    if len(levels)<2:levels=[0,6]
    x=-64;value=rng.choice(levels);knots=[(x,value)]
    while x<1600:
        x+=rng.randint(32,64)
        choices=[q for q in levels if abs(q-value)>=3] or [q for q in levels if q!=value]
        value=rng.choice(choices);knots.append((x,value))
    return tuple(knots)

def _world_run(side,x,y,profiles):
    vertical=side in ('left','right')
    start=y if vertical else x;band=(x if vertical else y)//128
    knots=_world_knots(side,band,tuple(profiles[side]));values=[]
    for pos in range(start,start+16):
        for (a,va),(b,vb) in zip(knots,knots[1:]):
            if a<=pos<=b:
                t=(pos-a)/(b-a);t=t*t*(3-2*t)
                values.append(round(va+(vb-va)*t));break
    assert len(values)==16
    return values

def _trim_world_tile(original,mask,x,y,profiles):
    old=np.array(original)>0;new=old.copy()
    if mask==0:return original.copy()
    runs={s:_world_run(s,x,y,profiles) for s in profiles}
    for yy in range(16):
        xs=np.flatnonzero(old[yy,:])
        if not len(xs):continue
        lo,hi=int(xs[0]),int(xs[-1]);cap=max(0,hi-lo-1)
        left=(mask&9)==9 or (lo>0 and ((yy<8 and mask&1) or (yy>=8 and mask&8)))
        right=(mask&6)==6 or (hi<15 and ((yy<8 and mask&2) or (yy>=8 and mask&4)))
        if left:new[yy,lo:lo+min(cap,runs['left'][yy])]=False
        if right:new[yy,hi-min(cap,runs['right'][yy])+1:hi+1]=False
    for xx in range(16):
        ys=np.flatnonzero(old[:,xx])
        if not len(ys):continue
        lo,hi=int(ys[0]),int(ys[-1]);cap=max(0,hi-lo-1)
        top=(mask&3)==3 or (lo>0 and ((xx<8 and mask&1) or (xx>=8 and mask&2)))
        bottom=(mask&12)==12 or (hi<15 and ((xx<8 and mask&8) or (xx>=8 and mask&4)))
        if top:new[lo:lo+min(cap,runs['top'][xx]),xx]=False
        if bottom:new[hi-min(cap,runs['bottom'][xx])+1:hi+1,xx]=False
    assert not np.any(new & ~old)
    return Image.fromarray(new.astype('uint8')*255)

def _farm_broad_run(profile,length,seed,side):
    """One or two mild bends across a whole bed, independent of crop row pitch."""
    rng=random.Random(seed+{'left':11,'right':31,'top':59,'bottom':83}[side])
    low,high=min(profile),max(profile)
    levels=sorted({2+round((v-low)*2/(high-low or 1))for v in profile})
    a,b=levels[0],levels[-1];middle=min(levels,key=lambda n:abs(n-(a+b)/2))
    knots=[(0,rng.choice([a,middle])),(round(length*rng.uniform(.28,.40)),b),
           (round(length*rng.uniform(.66,.82)),a),(length-1,rng.choice([middle,b]))]
    if rng.random()<.5:knots=[(x,a+b-v)for x,v in knots]
    result=[]
    for p in range(length):
        for (a,va),(b,vb) in zip(knots,knots[1:]):
            if a<=p<=b:
                t=(p-a)/(b-a or 1);t=t*t*(3-2*t);result.append(round(va+(vb-va)*t));break
    assert len(result)==length and min(result)>=2 and max(result)<=4
    return result

def _farm_native_corners(mask,floor,plot_index):
    """Intersect native corner alpha with broad contours; never alter soil RGB.

    Four unequal shallow corner regions avoid both square patch corners and a
    repeated rounded-rectangle silhouette. Alpha geometry alone is adapted;
    nearest sampling retains the original hard pixel transitions.
    """
    height,width=mask.shape
    extents=[[(14,12),(13,15),(13,13),(15,13)],
             [(15,14),(16,12),(15,12),(13,15)],
             [(13,15),(14,14),(14,15),(16,12)]][plot_index]
    specs=[('top_left','top_left',False),('top_right','top_right',False),
           ('bottom_left','bottom_left',False),('bottom_right','top_right',True)]
    details=[]
    for (corner,source_name,flip_y),(w,h) in zip(specs,extents):
        x,y,sw,sh=FARM_CORNER_RECTS[source_name]
        a=floor.crop((x,y,x+sw,y+sh)).getchannel('A')
        if flip_y:a=a.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        a=np.array(a.resize((w,h),Image.Resampling.NEAREST))>0
        xx=0 if corner.endswith('left') else width-w
        yy=0 if corner.startswith('top') else height-h
        mask[yy:yy+h,xx:xx+w]&=a
        details.append({'corner':corner,'sourceRect':dict(zip(('x','y','w','h'),(x,y,sw,sh))),
                        'sourceAlphaOnly':True,'flipAlphaY':flip_y,
                        'logicalMaskRegion':{'x':xx,'y':yy,'w':w,'h':h},
                        'sampling':'nearest alpha geometry only; unchanged original soil RGB'})
    return mask,details

def _register(world,out,aid,im,registry,source_parts,connection):
    folder=Path(out)/'terrain-private';folder.mkdir(parents=True,exist_ok=True)
    p=folder/(aid+'.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(p)
    key='oakv6/terrain/'+p.name
    assert key not in world['images']
    raw=p.read_bytes();world['images'][key]='data:image/png;base64,'+base64.b64encode(raw).decode()
    registry.append({'id':aid,'version':1,'category':'terrain','source':{'pack':'A04','file':p.name,'url':key,'hash':_sha(raw)},
        'logicalSize':{'w':im.width,'h':im.height},'originalSize':{'w':im.width*2,'h':im.height*2},
        'pivot':{'x':0,'y':0},'pixelScale':{'sourceNativeTilePx':16,'logicalTilePx':16,'exportedTilePx':32,'resampling':'nearest_integer_2x_only'},
        'supportedDirections':['S'],'allowFlipX':False,'directionalSprites':{'S':{'url':key}},'collisionByDirection':{'S':[]},
        'height':0,'renderPass':'ground','layerGroup':'ground','ySort':False,'foreground':False,
        'elevationPolicy':{'blocksMovement':False},'connectionRules':connection,'sourceParts':source_parts,
        'newOriginalArtCount':0,'rgbRecolored':False,'status':'candidate_technical_alpha_adapter','approvalStatus':'pending',
        'distribution':'private_only','licenseStatus':'local_allowed'})
    return key

def _part(rect,role='RGB and original alpha'):
    return {'pack':'A04','archiveSha256':PACK_SHA,'file':'Environment/Tilesets/Floors_Tiles.png','fileSha256':FLOOR_SHA,
            'rect':dict(zip(('x','y','w','h'),rect)),'role':role,'rgbRecolored':False}

def apply_terrain_edges(world,root:Path,out:Path):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=True)
    r=world['regions']['oakvalley_village'];doc=r['document'];before=copy.deepcopy(r['terrainDraws'])
    old_images=dict(world['images']);floor=_floor(root);profiles=_profiles(floor)
    registry=[];allowed=[];changes=[];soil_atlases=[];road_masks={};road_slots={};road_slot_counts=[]
    def allow(d):allowed.append({'x':d['x'],'y':d['y'],'w':d['w'],'h':d['h']})
    def record(kind,index,old,new):
        changes.append({'kind':kind,'originalDrawIndex':index,'old':old,'new':new});allow(old)
        if new:allow(new)
    # Contours are sampled continuously in world space over 32--64px spans.
    # Store only the distinct resulting alpha tiles; do not restart phase at
    # every tile. Unmasked m=0 deliberately keeps its original draw record.
    for variant in range(3):
        oldkey=f'oakv5/terrain/ov5_connected_soil_{variant}.png'
        atlas_old=_decode(world,oldkey).resize((240,16),Image.Resampling.NEAREST)
        tiles=[];by_digest={}
        for index,d in enumerate(before):
            if d['image']!=oldkey:continue
            mask=d['rect']['x']//32;tile=atlas_old.crop((mask*16,0,mask*16+16,16))
            alpha=_trim_world_tile(tile.getchannel('A'),mask,d['x'],d['y'],profiles);road_masks[index]=alpha
            if not mask:continue
            tile.putalpha(alpha);digest=_sha(tile.tobytes())
            if digest not in by_digest:by_digest[digest]=len(tiles);tiles.append(tile)
            road_slots[index]=by_digest[digest]
        atlas=Image.new('RGBA',(240,16*max(1,math.ceil(len(tiles)/15))))
        for i,tile in enumerate(tiles):atlas.alpha_composite(tile,((i%15)*16,(i//15)*16))
        road_slot_counts.append(len(tiles))
        key=_register(world,out,f'ov6_road_edges_{variant}',atlas,registry,
            [_part((176+variant*16,160,16,16),'unchanged soil RGB')]+[_part(z,'native alpha profile')for z in NATIVE_EDGES.values()],
            {'tileLogicalPx':16,'tilePngPx':32,'mask':'1 NW + 2 NE + 4 SE + 8 SW outside path','validMasks':VALID,
             'slotColumns':15,'slotCount':len(tiles),'worldContinuous':True,'contourSpanPx':[32,64],'inwardRangePx':[0,6],
             'rule':'old alpha intersect source-derived broad inward contour; no outward path expansion','height':0})
        soil_atlases.append(key)

    # The original 52 farm tiles retain their RGB. Four shallow edge profiles
    # change all long boundaries, while preserving crop-root anchor pixels.
    farm_slots=[];farm_masks={};root_checks=[];farm_corner_details=[]
    for pi,(px,py,pw,ph) in enumerate(PLOTS):
        mask=np.ones((ph,pw),dtype=bool)
        L=_farm_broad_run(profiles['left'],ph,60500+pi*101,'left');R=_farm_broad_run(profiles['right'],ph,60500+pi*101,'right')
        U=_farm_broad_run(profiles['top'],pw,60500+pi*101,'top');D=_farm_broad_run(profiles['bottom'],pw,60500+pi*101,'bottom')
        for y in range(ph):mask[y,:L[y]]=False;mask[y,pw-R[y]:]=False
        for x in range(pw):mask[:U[x],x]=False;mask[ph-D[x]:,x]=False
        mask,corner_details=_farm_native_corners(mask,floor,pi)
        farm_corner_details.append({'plotIndex':pi,'corners':corner_details})
        roots=[o for o in doc['objects'] if o['assetId'] in ('meadow_carrot_a04','meadow_beet_a04','meadow_cabbage_a04') and px<=o['x']<px+pw and py<=o['y']<py+ph]
        for o in roots:
            x,y=round(o['x']-px),round(o['y']+3-py)
            assert 1<=x<pw-1 and 1<=y<ph-1
            mask[y-1:y+2,x-1:x+2]=True
            root_checks.append({'instanceId':o['instanceId'],'worldRoot':[o['x'],o['y']+3],'soilProtected':bool(mask[y-1:y+2,x-1:x+2].all())})
        farm_masks[pi]=mask
        for yy in range(0,ph,16):
            for xx in range(0,pw,16):farm_slots.append((pi,px+xx,py+yy,Image.fromarray(mask[yy:yy+16,xx:xx+16].astype('uint8')*255)))
    assert len(farm_slots)==52 and len(root_checks)==39
    farm_atlas=Image.new('RGBA',(13*16,4*16));farm_slot_by_position={}
    farm_rgb=floor.crop((176,176,192,192))
    for i,(pi,x,y,alpha) in enumerate(farm_slots):
        q=farm_rgb.copy();q.putalpha(alpha);sx=(i%13)*16;sy=(i//13)*16;farm_atlas.alpha_composite(q,(sx,sy));farm_slot_by_position[(x,y)]=(sx,sy)
    farm_key=_register(world,out,'ov6_farm_edges',farm_atlas,registry,
        [_part((176,176,16,16),'unchanged farm RGB')]+[_part(z,'native alpha profile')for z in NATIVE_EDGES.values()]+[_part(z,'native corner alpha only')for z in FARM_CORNER_RECTS.values()],
        {'tileLogicalPx':16,'tilePngPx':32,'slotColumns':13,'slotRows':4,'slots':52,
         'rule':'broad inward side contours intersect unequal native corner alpha; crop-root 3x3 protection; unchanged agricultural footprint','height':0})

    # Bridge ends reuse actual cobble edge RGBA, never roughen the core/rails.
    bridge_atlas=Image.new('RGBA',(32,16));bridge_atlas.alpha_composite(floor.crop((144,32,160,48)),(0,0));bridge_atlas.alpha_composite(floor.crop((80,32,96,48)),(16,0))
    bridge_key=_register(world,out,'ov6_bridge_native_ends',bridge_atlas,registry,
        [_part((144,32,16,16)),_part((80,32,16,16))],
        {'tileLogicalPx':16,'tilePngPx':32,'slots':['left landing','right landing'],'rule':'source RGBA only; structural core and rails unchanged','height':0})

    new=[];soil_mask=np.zeros((1008,1440),dtype=bool);bridge_ends=[];farm_changed=0;road_changed=0
    old_floor='oakv4/terrain/a04-floors-original.png'
    for index,d in enumerate(before):
        nd=copy.deepcopy(d);key=d['image'];rect=d.get('rect',{})
        if key.startswith('oakv5/terrain/ov5_connected_soil_'):
            variant=int(key.rsplit('_',1)[1].split('.')[0]);mask=rect['x']//32
            alpha=road_masks[index]
            if mask:
                slot=road_slots[index];nd['image']=soil_atlases[variant];nd['rect']={'x':(slot%15)*32,'y':(slot//15)*32,'w':32,'h':32};record('road_edge_alpha',index,d,nd);road_changed+=1
            x,y=int(d['x']),int(d['y']);soil_mask[y:y+16,x:x+16]|=np.array(alpha)>0
        elif key==old_floor and rect=={'x':176,'y':176,'w':16,'h':16} and (d['x'],d['y']) in farm_slot_by_position:
            sx,sy=farm_slot_by_position[(d['x'],d['y'])];nd['image']=farm_key;nd['rect']={'x':sx*2,'y':sy*2,'w':32,'h':32};record('farm_edge_alpha',index,d,nd);farm_changed+=1
        elif key==old_floor and rect=={'x':96,'y':160,'w':16,'h':16} and d['x'] in (1136,1280) and d['y'] in (304,320,336):
            tx,ty=int(d['x']//16),int(d['y']//16);land=doc['water'][ty*90+tx]=='none'
            if land:
                under=copy.deepcopy(d);under['rect']={'x':176+((ty+tx)%3)*16,'y':160,'w':16,'h':16};new.append(under);changes.append({'kind':'bridge_land_underlay','originalDrawIndex':index,'old':None,'new':under});allow(under)
            nd['image']=bridge_key;nd['rect']={'x':0 if d['x']==1136 else 32,'y':0,'w':32,'h':32};record('bridge_native_end',index,d,nd)
            bridge_ends.append({'x':d['x'],'y':d['y'],'landOnlyUnderlay':land,'waterCellUnchanged':True})
        new.append(nd)
    assert farm_changed==52 and len(bridge_ends)==6

    # Do not cut the stone artwork in half. An edge stone whose original alpha
    # leaves the revised earth is removed as a complete placement.
    removed=[];filtered=[]
    for d in new:
        is_grain=d['image'].startswith('oakv5/terrain/ov5_') and any(s in d['image'] for s in ('/ov5_rock_','/ov5_grit_'))
        if is_grain:
            im=_decode(world,d['image']);z=d.get('rect');im=im.crop((z['x'],z['y'],z['x']+z['w'],z['y']+z['h'])) if z else im
            im=im.resize((d['w'],d['h']),Image.Resampling.NEAREST);a=np.array(im)[:,:,3]>0;x,y=d['x'],d['y']
            if not np.all(soil_mask[y:y+d['h'],x:x+d['w']][a]):
                removed.append(copy.deepcopy(d));allow(d);continue
        filtered.append(d)
    r['terrainDraws']=filtered
    core_before=[d for d in before if d['image']==old_floor and d.get('rect')=={'x':96,'y':160,'w':16,'h':16} and 1152<=d['x']<1280 and 304<=d['y']<352]
    core_after=[d for d in filtered if d['image']==old_floor and d.get('rect')=={'x':96,'y':160,'w':16,'h':16} and 1152<=d['x']<1280 and 304<=d['y']<352]
    assert len(core_before)==24 and core_before==core_after
    rail_before=[d for d in before if d['image']=='oakv2/terrain/cainos-wall.png'];rail_after=[d for d in filtered if d['image']=='oakv2/terrain/cainos-wall.png'];assert rail_before==rail_after
    assert all(world['images'][k]==v for k,v in old_images.items())
    source={'sourcePng':FLOOR_REL,'sourcePngSha256':FLOOR_SHA,'sourceArchiveSha256':PACK_SHA,
        'sourceAlphaProfiles':profiles,'nativeEdgeRects':NATIVE_EDGES,'nativeTilePx':16,'exportTilePx':32,'rgbRecolored':False,
        'newOriginalArtCount':0,'oldImageKeysPreserved':len(old_images),'farmTileCount':52,'farmRootChecks':root_checks,
        'roadEdgeDrawCount':road_changed,'fullyInsideRoadDrawsPreserved':True,'noRoadFootprintExpansion':True,
        'roadContourSpace':'continuous world coordinates','roadContourSpanPx':[32,64],'roadInwardRangePx':[0,6],
        'roadUniqueAdapterSlotCounts':road_slot_counts,'farmContour':'one or two broad bends per side; 2--4px inward; unequal native-alpha corner cutbacks; independent of crop rows',
        'farmNativeAlphaCorners':farm_corner_details,
        'removedWholeGravelPlacements':removed,'removedWholeGravelCount':len(removed),'bridgeEnds':bridge_ends,
        'bridgeCore24TilesPreserved':True,'bridgeRailsPreserved':True,'groundPathWaterElevationModified':False,
        'visualReview':'pending','userApproval':'pending','actualBrowserVerified':False}
    unique={tuple(d[k] for k in ('x','y','w','h')):d for d in allowed}
    result={'allowedVisualRects':list(unique.values()),'sourceProvenance':source,'changedDraws':changes,
            'bridgeDeckPreserved':{'coreTiles':24,'coreUnchanged':True,'railsUnchanged':True,'landingTilesChanged':6},
            'soilAtlasKeys':soil_atlases,'soilAtlasContract':{'tileLogicalPx':16,'tilePngPx':32,'maskConvention':'1 NW + 2 NE + 4 SE + 8 SW outside path','phaseRows':None,'validMasks':VALID,
                'slotColumns':15,'slotCounts':road_slot_counts,'worldContinuous':True,'lookup':'changedDraws rect; slots are not mask indices'},
            'removedGravelPlacements':removed,'assetRegistry':registry}
    _write(out/'terrain-edge-source-report.json',source);_write(out/'terrain-edge-asset-registry.json',{'assets':registry,'newOriginalArtCount':0,'status':'candidate_technical_adapters'})
    _write(out/'terrain-edge-change-manifest.json',result)
    return result


def add_soil_patch(world,root:Path,out:Path,points,seed=60600,name='rest_alcove'):
    """Small original-soil polygon, clipped to existing land and water visuals.

    Returns a patch's changed logical cells and explicit visual rect. The caller
    chooses its location, handles furniture and incorporates it in final QA.
    """
    from PIL import ImageDraw
    root,out=Path(root),Path(out);floor=_floor(root);r=world['regions']['oakvalley_village'];doc=r['document']
    x0=max(0,math.floor(min(p[0]for p in points)/16)*16);y0=max(0,math.floor(min(p[1]for p in points)/16)*16)
    x1=min(1440,math.ceil(max(p[0]for p in points)/16)*16);y1=min(1008,math.ceil(max(p[1]for p in points)/16)*16)
    assert x1>x0 and y1>y0
    mask=Image.new('L',(x1-x0,y1-y0));ImageDraw.Draw(mask).polygon([(x-x0,y-y0)for x,y in points],fill=255)
    a=np.array(mask)>0;profiles=_profiles(floor)
    # Sample source boundary offsets along each contour, only eroding the
    # authored polygon. There is no blur, RGB interpolation or outward fill.
    original=a.copy()
    runs={s:_edge_run(p,a.shape[0] if s in ('left','right') else a.shape[1],seed,s) for s,p in profiles.items()}
    for yy in range(a.shape[0]):
        xx=np.flatnonzero(original[yy]);
        if not len(xx):continue
        lo,hi=int(xx[0]),int(xx[-1]);n=min(6,(hi-lo+1)//4)
        a[yy,lo:lo+min(n,runs['left'][yy])]=False
        a[yy,hi-min(n,runs['right'][yy])+1:hi+1]=False
    for xx in range(a.shape[1]):
        yy=np.flatnonzero(original[:,xx])
        if not len(yy):continue
        lo,hi=int(yy[0]),int(yy[-1]);n=min(6,(hi-lo+1)//4)
        a[lo:lo+min(n,runs['top'][xx]),xx]=False
        a[hi-min(n,runs['bottom'][xx])+1:hi+1,xx]=False
    for ty in range(y0//16,y1//16):
        for tx in range(x0//16,x1//16):
            if doc['water'][ty*90+tx]!='none' or doc['elevation'][ty*90+tx]!=0:a[(ty*16-y0):(ty*16-y0+16),(tx*16-x0):(tx*16-x0+16)]=False
    for d in r['terrainDraws']:
        if d['image']=='oakv4/terrain/a04-water-original.png':
            xa=max(x0,d['x']);ya=max(y0,d['y']);xb=min(x1,d['x']+d['w']);yb=min(y1,d['y']+d['h'])
            if xa<xb and ya<yb:a[ya-y0:yb-y0,xa-x0:xb-x0]=False
    im=Image.new('RGBA',(x1-x0,y1-y0));rng=random.Random(seed)
    for yy in range(0,im.height,16):
        for xx in range(0,im.width,16):
            sx=176+rng.randrange(3)*16;q=floor.crop((sx,160,sx+16,176));im.alpha_composite(q,(xx,yy))
    im.putalpha(Image.fromarray(a.astype('uint8')*255));registry=[]
    key=_register(world,out,'ov6_'+name,im,registry,[_part((x,160,16,16),'unchanged source soil RGB')for x in (176,192,208)],
        {'type':'small authored earth clearing','landOnly':True,'sourceDerivedInwardAlpha':True,'tileLogicalPx':16,'height':0})
    draw={'image':key,'rect':{'x':0,'y':0,'w':im.width*2,'h':im.height*2},'x':x0,'y':y0,'w':im.width,'h':im.height}
    # Place after existing terrain but before actors; water pixels were excluded.
    r['terrainDraws'].append(draw);cells=[]
    for yy in range(0,im.height,16):
        for xx in range(0,im.width,16):
            if a[yy:yy+16,xx:xx+16].any():
                i=((y0+yy)//16)*90+(x0+xx)//16
                if doc['ground'][i]=='meadow_grass':doc['ground'][i]='dirt';cells.append(i)
    return {'allowedVisualRects':[{'x':x0,'y':y0,'w':im.width,'h':im.height}],
            'changedGroundCells':cells,'draw':draw,'assetRegistry':registry,'sourcePngSha256':FLOOR_SHA,'newOriginalArtCount':0}
