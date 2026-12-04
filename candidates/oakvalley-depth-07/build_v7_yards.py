"""Private V7 house-side greenery. Original RGB; technical grass alpha only."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import base64, copy, hashlib, io, json, math, random
import numpy as np

FLOOR='building_work/A04/Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png'
FLOOR_SHA='9c30bb02ff1f776ed6a036270af63d9ad2e369c37c68440f28b1a87ad0d44891'
PACK_SHA='d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'
ALPHA_RECTS={'left':(64,112,16,16),'right':(0,112,16,16),'top':(32,144,16,16),'bottom':(32,80,16,16)}
PLOTS=[(272,592,64,64),(520,768,64,64),(928,192,80,64)]
APPROACHES=[(544,376,408),(768,376,408),(944,632,664),(400,632,664),(640,776,808)]
ISLANDS=[
 ('inn_side',[(378,218),(402,192),(436,194),(460,220),(458,262),(446,310),(432,334),(396,326),(382,284)]),
 ('shop_side',[(590,234),(610,214),(642,222),(656,252),(650,288),(646,324),(610,332),(588,308)]),
 ('west_garden',[(252,500),(270,486),(300,490),(316,512),(310,548),(298,572),(264,570),(250,546)]),
 ('south_garden',[(680,668),(710,654),(744,670),(752,706),(768,732),(754,758),(712,764),(678,742)]),
 ('workshop_back',[(1038,452),(1064,444),(1086,462),(1090,494),(1076,522),(1048,530),(1032,506)])]

def _sha(b):return hashlib.sha256(b).hexdigest()
def _decode(world,key):return Image.open(io.BytesIO(base64.b64decode(world['images'][key].split(',',1)[1]))).convert('RGBA')
def _rect(o,a):return {'x':o['x']-a['pivot']['x'],'y':o['y']-a['pivot']['y'],'w':a['logicalSize']['w'],'h':a['logicalSize']['h']}
def _boxes(o,a):
    if o.get('solid') is False:return []
    return [{'x':o['x']+b['offsetX'],'y':o['y']+b['offsetY'],'w':b['w'],'h':b['h']} for b in a.get('collisionByDirection',{}).get(o.get('direction','S'),[])]
def _overlap(a,b,pad=0):return a['x']<b['x']+b['w']+pad and a['x']+a['w']+pad>b['x'] and a['y']<b['y']+b['h']+pad and a['y']+a['h']+pad>b['y']
def _paint_rect(mask,r,value,pad=0):
    h,w=mask.shape;x0=max(0,math.floor(r['x']-pad));y0=max(0,math.floor(r['y']-pad));x1=min(w,math.ceil(r['x']+r['w']+pad));y1=min(h,math.ceil(r['y']+r['h']+pad));mask[y0:y1,x0:x1]=value
def _distance_grid(shape,points):
    yy,xx=np.indices(shape);best=np.full(shape,np.inf)
    for (ax,ay),(bx,by) in zip(points,points[1:]):
        dx,dy=bx-ax,by-ay;t=np.clip(((xx+.5-ax)*dx+(yy+.5-ay)*dy)/(dx*dx+dy*dy or 1),0,1)
        best=np.minimum(best,np.hypot(xx+.5-ax-t*dx,yy+.5-ay-t*dy))
    return best

def apply_yards(world,root:Path,out:Path):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=True)
    region=world['regions']['oakvalley_village'];doc=region['document'];before=copy.deepcopy(doc);old_images=dict(world['images'])
    floor_file=root/FLOOR;assert _sha(floor_file.read_bytes())==FLOOR_SHA
    floor=Image.open(floor_file).convert('RGBA');assets={a['id']:a for a in region['assets']}
    h,w=doc['height']*doc['tileSize'],doc['width']*doc['tileSize'];assert (w,h)==(1440,1008)
    tile=doc['tileSize'];ground=np.array(doc['ground']).reshape(doc['height'],doc['width']);water=np.array(doc['water']).reshape(ground.shape);path=np.array(doc['path']).reshape(ground.shape)
    permitted=np.repeat(np.repeat((ground=='meadow_grass')&(water=='none')&(path=='none'),tile,0),tile,1)
    # The six authored public routes and all five door return approaches are
    # protected for visible foliage as well as colliders.
    corridors=json.loads((root/'oakvalley_v6/layout-change-manifest.json').read_text())['corridors']
    protected=[]
    for c in corridors:
        permitted[_distance_grid((h,w),c['points'])<c['halfWidth']+4]=False
        protected.append({'id':c['id'],'points':c['points'],'halfWidth':c['halfWidth']+4})
    for x,ya,yb in APPROACHES:
        _paint_rect(permitted,{'x':x-9,'y':ya-3,'w':18,'h':yb-ya+6},False)
    for x,y,pw,ph in PLOTS:_paint_rect(permitted,{'x':x,'y':y,'w':pw,'h':ph},False,6)
    # Ground arrays are coarse. Also exclude the actual alpha of visible
    # non-base terrain so no dark island can paint across a road boundary.
    cache={}
    for d in region['terrainDraws']:
        key=d['image'];rect=d.get('rect',{})
        is_base=key=='oakv4/terrain/a04-floors-original.png' and rect=={'x':16,'y':160,'w':16,'h':16}
        if is_base:continue
        if key not in cache:cache[key]=_decode(world,key)
        im=cache[key];q=im.crop((rect['x'],rect['y'],rect['x']+rect['w'],rect['y']+rect['h'])) if rect else im
        q=q.resize((int(d['w']),int(d['h'])),Image.Resampling.NEAREST);a=np.array(q)[:,:,3]>0
        x,y=int(d['x']),int(d['y']);x0=max(0,x);y0=max(0,y);x1=min(w,x+a.shape[1]);y1=min(h,y+a.shape[0])
        if x1>x0 and y1>y0:permitted[y0:y1,x0:x1]&=~a[y0-y:y1-y,x0-x:x1-x]
    allowed=[];collision_allowed=[];deltas=[];registry=[];patch_masks={};patch_info=[]
    profiles={}
    for side,(x,y,sw,sh) in ALPHA_RECTS.items():
        a=np.array(floor.crop((x,y,x+sw,y+sh)))[:,:,3]>0;vals=[]
        for n in range(16):
            line=a[n,:] if side in ('left','right') else a[:,n]
            if side in ('right','bottom'):line=line[::-1]
            v=next((i for i,z in enumerate(line) if z),16);vals.append(min(4,max(0,v)))
        profiles[side]=vals
    # Only an existing source texture is selected. These are not recoloured
    # variants and are not counted as newly authored graphics.
    source_tiles=[floor.crop((x,176,x+16,192)) for x in (16,32,48)]
    for pi,(name,points) in enumerate(ISLANDS):
        x0=math.floor((min(x for x,y in points)-8)/16)*16;y0=math.floor((min(y for x,y in points)-8)/16)*16
        x1=math.ceil((max(x for x,y in points)+8)/16)*16;y1=math.ceil((max(y for x,y in points)+8)/16)*16
        iw,ih=x1-x0,y1-y0;mask_image=Image.new('L',(iw,ih));ImageDraw.Draw(mask_image).polygon([(x-x0,y-y0) for x,y in points],fill=255)
        initial=np.array(mask_image)>0;mask=initial.copy()
        # Native grass-edge silhouettes cut inward from the authored contour.
        # Phase is deterministic and differs between the long side spans.
        for y in range(ih):
            xs=np.flatnonzero(initial[y]);
            if not len(xs):continue
            phase=(y+y0+pi*5+(y//32)*7)%16;left=profiles['left'][phase];right=profiles['right'][(phase+5)%16]
            mask[y,xs[0]:xs[0]+left]=False;mask[y,xs[-1]-right+1:xs[-1]+1]=False
        for x in range(iw):
            ys=np.flatnonzero(initial[:,x]);
            if not len(ys):continue
            phase=(x+x0+pi*3+(x//32)*5)%16;top=profiles['top'][phase];bottom=profiles['bottom'][(phase+9)%16]
            mask[ys[0]:ys[0]+top,x]=False;mask[ys[-1]-bottom+1:ys[-1]+1,x]=False
        mask&=permitted[y0:y1,x0:x1];patch_masks[name]=(x0,y0,mask)
        image=Image.new('RGBA',(iw,ih))
        for yy in range(0,ih,16):
            for xx in range(0,iw,16):image.alpha_composite(source_tiles[((xx//16)*17+(yy//16)*31+pi*7)%3],(xx,yy))
        image.putalpha(Image.fromarray(mask.astype('uint8')*255));folder=out/'yards-private';folder.mkdir(exist_ok=True)
        png=folder/('ov7_yard_grass_'+name+'.png');image.resize((iw*2,ih*2),Image.Resampling.NEAREST).save(png);raw=png.read_bytes();key='oakv7/yards/'+png.name;assert key not in world['images'];world['images'][key]='data:image/png;base64,'+base64.b64encode(raw).decode()
        draw={'image':key,'rect':{'x':0,'y':0,'w':iw*2,'h':ih*2},'x':x0,'y':y0,'w':iw,'h':ih}
        region['terrainDraws'].append(draw);allowed.append({'x':x0,'y':y0,'w':iw,'h':ih})
        asset={'id':'ov7_yard_grass_'+name,'source':{'pack':'A04','file':png.name,'url':key,'hash':_sha(raw)},'logicalSize':{'w':iw,'h':ih},'originalSize':{'w':iw*2,'h':ih*2},'pivot':{'x':0,'y':0},'collisionByDirection':{'S':[]},'supportedDirections':['S'],'height':0,'renderPass':'ground','ySort':False,'foreground':False,'sourceParts':[{'pack':'A04','file':FLOOR,'fileSha256':FLOOR_SHA,'rect':{'x':sx,'y':176,'w':16,'h':16},'role':'unchanged original darker-grass RGB'} for sx in (16,32,48)]+[{'pack':'A04','file':FLOOR,'fileSha256':FLOOR_SHA,'rect':dict(zip(('x','y','w','h'),r)),'role':'native grass alpha profile only'} for r in ALPHA_RECTS.values()],'technicalAlpha':'Authored nonrectangular garden contour intersect native grass edge profiles and actual allowed grass pixels; no RGB modification','pixelScale':{'nativeTilePx':16,'logicalTilePx':16,'exportedTilePx':32},'newOriginalArtCount':0,'rgbRecolored':False,'status':'candidate_private_terrain_adapter','userApproval':'pending','connectionRules':{'noRoadWaterOrFarmExpansion':True,'sourceEdgeProfiles':profiles,'shape':points}}
        registry.append(asset);patch_info.append({'id':asset['id'],'bounds':allowed[-1],'visiblePixels':int(mask.sum()),'terrainDraw':draw})
    # Preserve flower pots. Remove only the repeated floor-flower strips,
    # retaining two small accent placements.
    keep_flower={'ov4_ov4_pink_flower_a04_463','ov4_ov4_pink_flower_a04_466'};kept=[]
    for o in doc['objects']:
        if o['assetId']=='ov4_pink_flower_a04' and o['instanceId'] not in keep_flower:
            deltas.append({'operation':'remove','reason':'reduce repeated purple ground flower strips','old':copy.deepcopy(o),'new':None});allowed.append(_rect(o,assets[o['assetId']]))
        else:kept.append(o)
    doc['objects']=kept
    # The fern is already registered in the frozen V6 input. No extra registry
    # or original sprite extraction is required for this revision.
    imported_assets=[]
    assert 'ov4_fern_a04' in assets
    assert assets['ov4_fern_a04']['source']['url'] in world['images']
    scenery_allowed=permitted.copy();existing_boxes=[]
    for o in doc['objects']:
        a=assets[o['assetId']];existing_boxes+=_boxes(o,a)
        if a.get('category')=='architecture':
            # The workshop PNG includes empty space above its attached furnace.
            # Protect real masonry/roof pixels, not that transparent rectangle.
            spec=a.get('directionalSprites',{}).get(o.get('direction','S'),a['source']);im=_decode(world,spec.get('url',a['source']['url']))
            rc=spec.get('rect',a['source'].get('rect'))
            if rc:im=im.crop((rc['x'],rc['y'],rc['x']+rc['w'],rc['y']+rc['h']))
            im=im.resize((round(a['logicalSize']['w']),round(a['logicalSize']['h'])),Image.Resampling.NEAREST)
            alpha=im.getchannel('A').filter(ImageFilter.MaxFilter(5));solid_alpha=np.array(alpha)>0;box=_rect(o,a);bx,by=round(box['x']),round(box['y']);hh,ww=solid_alpha.shape
            scenery_allowed[by:by+hh,bx:bx+ww]&=~solid_alpha
    placed=[];skipped=[];sprite_cache={}
    def add(aid,x,y,label,solid,zone,ordinal):
        a=assets[aid];mask=patch_masks[zone];accepted=None
        if aid not in sprite_cache:
            spec=a.get('directionalSprites',{}).get('S',a['source']);key=spec.get('url',a['source']['url']);im=_decode(world,key);rc=spec.get('rect',a['source'].get('rect'))
            if rc:im=im.crop((rc['x'],rc['y'],rc['x']+rc['w'],rc['y']+rc['h']))
            sprite_cache[aid]=np.array(im.resize((round(a['logicalSize']['w']),round(a['logicalSize']['h'])),Image.Resampling.NEAREST))[:,:,3]>0
        opaque=sprite_cache[aid]
        for ox,oy in [(0,0),(-8,0),(8,0),(0,-8),(0,8),(-12,-8),(12,-8),(-12,8),(12,8)]:
            nx,ny=int(x+ox),int(y+oy);px,py,m=mask
            if not(0<=nx-px<m.shape[1] and 0<=ny-py<m.shape[0] and m[ny-py,nx-px]):continue
            o={'instanceId':f'ov7_yard_{zone}_{label}_{ordinal:03d}','assetId':aid,'assetVersion':a.get('version',1),'x':nx,'y':ny,'z':0,'direction':'S','layerGroup':a.get('layerGroup','foliage_props'),'label':a.get('name',label),'solid':solid,'state':'candidate_static_original'}
            box=_rect(o,a);bx,by=round(box['x']),round(box['y']);hh,ww=opaque.shape
            if bx<0 or by<0 or bx+ww>w or by+hh>h:continue
            if not scenery_allowed[by:by+hh,bx:bx+ww][opaque].all():continue
            cs=_boxes(o,a)
            if any(_overlap(c,b,2)for c in cs for b in existing_boxes):continue
            # Non-solid leaves can group, but their roots must not sit inside
            # an existing trunk/furniture collider.
            if not solid and any(b['x']-2<=nx<=b['x']+b['w']+2 and b['y']-2<=ny<=b['y']+b['h']+2 for b in existing_boxes):continue
            accepted=(o,box,cs);break
        if accepted is None:skipped.append({'assetId':aid,'requested':[x,y],'zone':zone,'reason':'protected terrain, architecture, source-alpha or collider exclusion'});return
        o,box,cs=accepted;doc['objects'].append(o);existing_boxes.extend(cs);deltas.append({'operation':'add','reason':'house-side grouped greenery','old':None,'new':copy.deepcopy(o)});allowed.append(box);collision_allowed.extend(cs);placed.append({'instanceId':o['instanceId'],'assetId':aid,'x':o['x'],'y':o['y'],'solid':solid,'visibleAlphaExcludedFromPaths':True,'zone':zone})
    ordinal=0
    groups={'inn_side':[(404,250),(432,278),(412,312)],'shop_side':[(610,254),(636,282),(618,310)],'west_garden':[(278,514),(286,548)],'south_garden':[(702,692),(736,718),(712,746)],'workshop_back':[(1060,480),(1068,512)]}
    for zone,points in groups.items():
        for n,(x,y) in enumerate(points):ordinal+=1;add('ov4_low_bush_a04' if n%2==0 else 'ov4_round_bush_a04',x,y,'bush',True,zone,ordinal)
    for zone,points in {'inn_side':[(398,320),(426,320)],'shop_side':[(608,324),(636,324)],'south_garden':[(702,752),(730,752)]}.items():
        for x,y in points:ordinal+=1;add('oak_fence_rail_a02',x,y,'short_fence',True,zone,ordinal)
    # Clusters use varied original fern/sprig silhouettes, not isolated rows.
    rng=random.Random(712054)
    for zone,(px,py,mask) in patch_masks.items():
        ys,xs=np.where(mask);candidates=list(zip(xs.tolist(),ys.tolist()));rng.shuffle(candidates);made=0
        for xx,yy in candidates:
            x,y=px+xx,py+yy
            if any((x-p['x'])**2+(y-p['y'])**2<11**2 for p in placed if p['zone']==zone and not p['solid']):continue
            ordinal+=1;n=len(placed);add('ov4_fern_a04' if made%5==0 else 'ov4_small_sprig_a04',x,y,'ground_plant',False,zone,ordinal)
            if len(placed)>n:made+=1
            if made>=9:break
    assert all(world['images'][k]==v for k,v in old_images.items())
    for field in ['ground','water','path','elevation','portals','transitions','spawn']:
        assert doc[field]==before[field],field
    protected_assets={'meadow_carrot_a04','meadow_cabbage_a04','meadow_beet_a04','ov4_wood_bench_a04','oak_flower_floor_pot_a04'}
    assert [o for o in before['objects'] if o['assetId'] in protected_assets]==[o for o in doc['objects'] if o['assetId'] in protected_assets]
    req=doc.get('requiredAssetVersions')
    if isinstance(req,dict):
        for a in imported_assets:req[a['id']]=a.get('version',1)
    result={'scope':'V7 original grass layers and grouped house-side greenery only','objectDeltas':deltas,'allowedVisualRects':allowed,'allowedCollisionRects':collision_allowed,'changedGroundCells':[],'assetRegistry':registry,'reusedAssetRegistrations':imported_assets,'patches':patch_info,'placedObjects':placed,'skippedPlacements':skipped,'protectedCorridors':protected,'doorApproaches':APPROACHES,'farmBuffers':[dict(zip(('x','y','w','h'),p))for p in PLOTS],'oldImageKeysPreserved':len(old_images),'sourcePng':FLOOR,'sourcePngSha256':FLOOR_SHA,'sourceArchiveSha256':PACK_SHA,'newOriginalArtCount':0,'rgbRecolored':False,'userApproval':'pending','visualReview':'pending','runtimeReview':'pending','browserVerified':False}
    result['terrainDraws']=[p['terrainDraw'] for p in patch_info]
    result['opaqueExclusionRule']='New patch alpha is zero outside original meadow_grass/path none/water none cells, actual non-base terrain alpha, six corridors with4px margin, five door approaches and three farm6px buffers. Every added object opaque pixel must pass the same grass/corridor checks plus actual architecture alpha with2px clearance.'
    result['frozenV6BundleSha256']=_sha((root/'oakvalley_v6/bundle.json').read_bytes())
    (out/'yards-change-manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result
