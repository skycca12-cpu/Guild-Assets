"""Private A01 source assembly: a native arch under the existing narrow river bridge.

No masonry RGB repainting, perspective warping or added original artwork. The
contact shadow is a declared alpha adaptation of the assembled source silhouette.
"""
from pathlib import Path
import base64, hashlib, io, json
from PIL import Image
import numpy as np

STRUCT='sources/A01/Texture/TX Struct.png'
STRUCT_SHA='ef29e2c13d1dc77e2431ee38a9c9a118b420352d3b27c7ac28adbc3224cdb5a8'
WALL='sources/A01/Texture/TX Tileset Wall.png'
WALL_SHA='9c32a07a940e23352dd43a92f724480fedf0cd43edd530219d6e29801e9cc2bb'
sha=lambda b:hashlib.sha256(b).hexdigest()

def apply_bridge(world,root:Path,out:Path):
    root,out=Path(root),Path(out)
    raw=(root/STRUCT).read_bytes();assert sha(raw)==STRUCT_SHA
    struct=Image.open(io.BytesIO(raw)).convert('RGBA')
    wall_raw=(root/WALL).read_bytes();assert sha(wall_raw)==WALL_SHA
    wall=Image.open(io.BytesIO(wall_raw)).convert('RGBA')
    r=world['regions']['oakvalley_village'];doc=r['document'];dest=out/'bridge-private';dest.mkdir(parents=True,exist_ok=True)
    # All composition happens at the original 32-pixel source tile scale. The
    # runtime renders at the shared 16 logical px scale, without stretching.
    front=Image.new('RGBA',(320,88))
    course=wall.crop((32,192,160,232))
    for x in range(0,320,128):front.alpha_composite(course,(x,0))
    # Short native masonry wings support the bank edges. One native arch fits
    # the visible water channel; a two-arch draft opened partly onto the bank.
    masonry=wall.crop((32,216,160,256))
    front.alpha_composite(masonry.crop((0,0,32,24)),(64,40))
    front.alpha_composite(masonry.crop((32,0,96,24)),(160,40))
    arch=struct.crop((416,128,480,192))
    # The native arch's cap is shared with the continuous upper bridge band.
    # Preserve the lower arch geometry and both 8px side piers.
    arch_lower=arch.crop((0,16,64,64))
    front.alpha_composite(arch_lower,((1184-1136)*2,40))
    # Contact shadow: original silhouette displaced along the light direction,
    # clipped to real existing water and below the unchanged walkable deck.
    shadow=Image.new('RGBA',(328,100))
    native_mask=front.getchannel('A')
    tinted=Image.new('RGBA',front.size,(29,38,38,0))
    tinted.putalpha(native_mask.point(lambda x:round(x*.22)))
    shadow.alpha_composite(tinted,(4,10))
    arr=np.asarray(shadow).copy()
    for yy in range(arr.shape[0]):
        wy=332+yy//2
        for xx in range(arr.shape[1]):
            wx=1136+xx//2;idx=(wy//16)*doc['width']+(wx//16)
            if wy<352 or not (0<=idx<len(doc['water'])) or doc['water'][idx]=='none':arr[yy,xx,3]=0
    shadow=Image.fromarray(arr)
    # Save independent source-derived PNGs and register hashes, without changing
    # any old image bank key or original source file.
    records=[]
    def save(im,name):
        path=dest/(name+'.png');im.save(path);data=path.read_bytes();key='oakv7/bridge/'+path.name
        assert key not in world['images'];world['images'][key]='data:image/png;base64,'+base64.b64encode(data).decode()
        records.append({'id':name,'file':'bridge-private/'+path.name,'imageKey':key,'sha256':sha(data),'nativeSize':list(im.size),'logicalSize':[im.width/2,im.height/2]})
        return key
    front_key=save(front,'ov7_bridge_stone_front_a01')
    shadow_key=save(shadow,'ov7_bridge_water_contact_shadow')
    removed=[];keep=[]
    for d in r['terrainDraws']:
        if d.get('image')=='oakv2/terrain/cainos-wall.png' and d.get('y')==344 and 1136<=d.get('x',-1)<1296:
            removed.append(d)
        else:keep.append(d)
    assert len(removed)==10
    keep.append({'image':shadow_key,'rect':{'x':0,'y':0,'w':328,'h':100},'x':1136,'y':332,'w':164,'h':50})
    r['terrainDraws']=keep
    aid='ov7_bridge_stone_front_a01'
    asset={'id':aid,'version':1,'name':'돌다리 전면 석축과 통수 아치','category':'environment',
      'tags':['다리','연결 지형','A01 원본 조합','후보'],
      'source':{'pack':'A01','file':'bridge-private/'+aid+'.png','url':front_key,'hash':records[0]['sha256']},
      'licenseStatus':'local_allowed','approvalStatus':'unverified','logicalSize':{'w':160,'h':44},
      'originalSize':{'w':320,'h':88},'pivot':{'x':0,'y':12},'supportedDirections':['S'],
      'allowFlipX':False,'directionalSprites':{'S':{'url':front_key}},'collisionByDirection':{'S':[]},
      'elevationPolicy':{'blocksMovement':False,'minElevation':0,'maxElevation':0},'renderPass':'ySort',
      'layerGroup':'connected_terrain','functionType':'decor','implementationStatus':'candidate_extension',
      'connectionRules':{'orientation':'east-west','deckRect':[1136,304,160,48],
        'pairedExistingCollisionZones':['oakv2_bridge_north_rail','oakv2_bridge_south_rail'],
        'underpassWalkable':False,'requiresFixedYSortBaseline':344}}
    r['assets'].append(asset)
    obj={'instanceId':'oakv7_bridge_front','assetId':aid,'assetVersion':1,'x':1136,'y':344,
      'z':0,'direction':'S','flipX':False,'solid':False,'state':'terrain-connection',
      'label':'기존 돌다리의 석축·통수 아치·물 접점'}
    doc['objects'].append(obj)
    manifest={'sourceFiles':[{'path':STRUCT,'sha256':STRUCT_SHA},{'path':WALL,'sha256':sha(wall_raw)}],
      'sourceRects':[{'file':STRUCT,'rect':[416,128,64,64],'use':'one original arch fitted to the actual visible channel, top cap replaced by same-family continuous masonry course'},
       {'file':WALL,'rect':[32,192,128,40],'use':'continuous upper cap and masonry'},
       {'file':WALL,'rect':[32,216,128,40],'use':'short bank abutment texture'}],
      'pngs':records,'asset':asset,'instance':obj,'removedTerrainDraws':removed,
      'addedTerrainDraws':[keep[-1]],'allowedVisualRects':[{'x':1136,'y':332,'w':164,'h':50}],
      'allowedCollisionRects':[],'changedGroundCells':[],
      'deckRect':{'x':1136,'y':304,'w':160,'h':48},'deckCellsPreserved':30,
      'frontBounds':{'x':1136,'y':332,'w':160,'h':44},'frontInstanceId':obj['instanceId'],
      'archOpenings':[{'x':1192,'y':356,'w':16,'h':20}],
      'nativeArchCount':1,'rejectedTwoArchDraftReason':'right opening overlapped the visible original riverbank despite the broader water collision cells',
      'ySortBaseline':344,'walkableSurfaceZ':0,'railCollisionZonesUnchanged':True,
      'shadowAdaptation':{'rgb':[29,38,38],'opacity':.22,'logicalOffset':[2,5],
        'maskSource':'assembled native stone silhouette','clip':'existing water cells at world y >= 352',
        'declaredTechnicalAdaptation':True,'nativeWaterShadowClaim':False},
      'newOriginalArtCount':0,'originalSourceFilesOverwritten':False,'underpassNavigationImplemented':False,
      'officialEditorCompatibility':'unverified_bridge_extension','userApproval':'pending'}
    (out/'bridge-assembly-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    return manifest
