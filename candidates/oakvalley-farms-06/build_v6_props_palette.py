#!/usr/bin/env python3
"""Reproduce only the selected V6 timber adaptations in a private workspace.

Inputs: the user's local V5 bundle and licensed A02 source sheet. The two PNGs
and any image-bearing game bundle are private assets, not public git payloads.
Requires Python 3, Pillow and NumPy. No network or image-generation service.

Example:
  python build_v6_props_palette.py --root /path/to/private-workspace
  python build_v6_props_palette.py --root . --bundle local/bundle.json \
      --source-sheet local/A02/Textures/"TX Village Props.png" --output local/v6

No B/stone variant is generated: it was rejected during direct comparison.
"""
import argparse
import base64
import copy
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

WOOD = np.array([[43,25,12],[52,31,18],[74,44,22],[90,54,30],
                 [114,67,32],[125,76,40],[160,97,49],[169,108,63]],dtype=np.uint8)
WEIGHTS = np.array([.2126,.7152,.0722])
CONFIG = {
    'meadow_roofed_well_a02': {
        'newId':'ov6_well_wood_a02', 'instance':'village_well',
        'name':'공동 우물 · 목재 색조 조정 후보',
        'rect':[40,160,80,96], 'logical':[40,48],
        'expectedOriginalPngSha256':'e06890e1f15b0efa458072f5e2b363ed502fd6f642d8a468b9accaffa21218d3',
        'expectedLogicalResultRgbaSha256':'d61baf0991a1768da84bf153a5878179edef8a2aeba74cf7596ba4a7f51e92a0',
    },
    'meadow_notice_a02': {
        'newId':'ov6_notice_wood_a02', 'instance':'village_notice',
        'name':'마을 게시판 · 목재 색조 조정 후보',
        'rect':[184,160,76,64], 'logical':[38,32],
        'expectedOriginalPngSha256':'618ce7cb4e7bccd0c5ba5a631bbf0b2fd1c7dd3376e6a9b93248111854622984',
        'expectedLogicalResultRgbaSha256':'668a8000490df37d79e9e347b9ab85cde68ad560957578442777a5fdad2f10a3',
    },
}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def timber_mask(asset_id,ar):
    mask=ar[:,:,3]>0
    if asset_id=='meadow_roofed_well_a02':
        yy,xx=np.mgrid[:ar.shape[0],:ar.shape[1]]
        mask &= (yy<31)|((yy<44)&(((xx>=6)&(xx<9))|((xx>=31)&(xx<34))))
    return mask

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--bundle',type=Path,default=Path('oakvalley_v5/bundle.json'))
    parser.add_argument('--source-sheet',type=Path,
        default=Path('building_work/A02/Textures/TX Village Props.png'))
    parser.add_argument('--output',type=Path,default=Path('v6_palette_research'))
    args=parser.parse_args()
    root=args.root.resolve()
    def resolved(p):
        return p.resolve() if p.is_absolute() else (root/p).resolve()
    bundle_path,source_path,out=map(resolved,(args.bundle,args.source_sheet,args.output))
    out.mkdir(parents=True,exist_ok=True)
    original_bundle_raw=bundle_path.read_bytes()
    world=json.loads(original_bundle_raw)
    bank={a['id']:a for a in world['regions']['oakvalley_village']['assets']}
    sheet_raw=source_path.read_bytes()
    sheet=Image.open(io.BytesIO(sheet_raw)).convert('RGBA')
    arrays,source_records={},{}
    wood_luma=[]
    def decode(asset_id):
        raw=base64.b64decode(world['images'][bank[asset_id]['source']['url']].split(',',1)[1])
        return Image.open(io.BytesIO(raw)).convert('RGBA'),raw

    for old,cfg in CONFIG.items():
        im,png=decode(old)
        assert digest(png)==cfg['expectedOriginalPngSha256'], 'Unexpected original '+old
        x,y,w,h=cfg['rect'];crop=sheet.crop((x,y,x+w,y+h))
        assert crop.tobytes()==im.tobytes(), 'Original crop/source mismatch '+old
        ar=np.asarray(im.resize(tuple(cfg['logical']),Image.Resampling.NEAREST))
        arrays[old]=ar
        mask=timber_mask(old,ar)
        wood_luma.extend((ar[:,:,:3].astype(float)@WEIGHTS)[mask].tolist())
        source_records[old]={
            'pack':'A02','file':'Textures/TX Village Props.png',
            'archiveSha256':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
            'fileSha256':digest(sheet_raw),'rect':dict(zip(['x','y','w','h'],cfg['rect'])),
            'cropRgbaSha256':digest(crop.tobytes()),'originalRuntimePngSha256':digest(png),
            'originalCropMatchesSourceSheet':True,'woodMaskSha256':digest(mask.astype(np.uint8).tobytes()),
        }

    # All target colors must exist in actual A04 images already in this bundle.
    palette_evidence={tuple(int(v) for v in c):[] for c in WOOD}
    for aid,a in bank.items():
        if not(aid.startswith('ov4_') and a['source']['pack']=='A04'):
            continue
        im,png=decode(aid);ar=np.asarray(im)
        visible_colors=set(map(tuple,ar[:,:,:3][ar[:,:,3]>0]))
        for color,occurrences in palette_evidence.items():
            if color in visible_colors:
                occurrences.append({'assetId':aid,'sourceKey':a['source']['url'],
                    'pngSha256':digest(png),'sourceParts':a.get('sourceParts',[])})
    assert all(palette_evidence.values()), 'An A04 target palette color is not evidenced'
    source_range=[min(wood_luma),max(wood_luma)]
    target_luma=WOOD.astype(float)@WEIGHTS
    mapping='shared source-timber luma min/max -> A04 palette luma min/max, then nearest palette luma; monotonic rank; no dithering/filter/outline/shape invention'
    definitions=[];instances={};checks=[]
    for old,cfg in CONFIG.items():
        original=bank[old];ar=arrays[old];mask=timber_mask(old,ar)
        mapped=ar.copy()
        lum=ar[:,:,:3].astype(float)@WEIGHTS
        desired=target_luma[0]+((lum-source_range[0])/(source_range[1]-source_range[0]))*(target_luma[-1]-target_luma[0])
        rank=np.abs(desired[:,:,None]-target_luma[None,None,:]).argmin(axis=2)
        mapped[:,:,:3][mask]=WOOD[rank[mask]]
        assert np.array_equal(ar[:,:,3],mapped[:,:,3])
        assert np.array_equal(ar[~mask],mapped[~mask])
        assert digest(mapped.tobytes())==cfg['expectedLogicalResultRgbaSha256']
        filename=cfg['newId']+'.png';url='oakv6/props/'+filename
        logical=Image.fromarray(mapped)
        exported=logical.resize((logical.width*2,logical.height*2),Image.Resampling.NEAREST)
        exported.save(out/filename)
        raw=(out/filename).read_bytes()
        a=copy.deepcopy(original)
        a.update({'id':cfg['newId'],'version':1,'name':cfg['name'],'file':filename,
            'height':original.get('height',original['pivot']['y']),
            'approvalStatus':'pending_user_review','implementationStatus':'candidate_existing_prop_palette_adaptation',
            'state':'adapted_candidate','distribution':'private_only','palette_changed':True,
            'rgbRecolored':True,'exactOriginalRGB':False,'adaptedExistingPropCount':1,'newOriginalArtCount':0,
            'pixelScale':{'sourceNativeTilePx':32,'logicalTilePx':16,'exportedTilePx':32,
                'resampling':'nearest logical half-size, then nearest integer 2x export'}})
        a['source']=dict(original['source'],file=filename,url=url,hash=digest(raw))
        a['directionalSprites']={d:dict(v,url=url) for d,v in original['directionalSprites'].items()}
        a['tags']=original.get('tags',[])+['기존 소품 목재 색조 조정','사용자 미승인 후보']
        a['sourceParts']=[dict(source_records[old],originalRgbPreserved=False,
            operation='nearest logical reduction; masked existing A04 wood-palette adaptation; nearest integer 2x export')]
        a['adaptationProvenance']={'originalAssetId':old,'originalAssetMetadata':copy.deepcopy(original),
            'logicalAlphaPreserved':True,'logicalSilhouettePreserved':True,'stonePixelsRetained':True,
            'woodPalette':WOOD.tolist(),'mapping':mapping,'woodInputLumaRange':source_range,
            'originalSourceFilesOverwritten':False}
        a['reviewStatus']={'sourceShape':'verified original sheet crop and runtime logical alpha match',
            'palette':'A04 actual source palette; RGB deliberately changed',
            'visual':'wood-only chosen after local 4x comparison; stone remap rejected',
            'runtime':'pending_v6_scene_checks','user':'pending'}
        for field in ['logicalSize','originalSize','pivot','collisionByDirection','elevationPolicy',
                      'renderPass','layerGroup','functionType','anchorsByDirection']:
            assert a.get(field)==original.get(field),field
        definitions.append(a);instances[cfg['instance']]=cfg['newId']
        checks.append({'assetId':cfg['newId'],'pngSha256':digest(raw),
            'logicalRgbaSha256':digest(mapped.tobytes()),'logicalAlphaIdentical':True,
            'unmaskedStoneAndTransparencyUnchanged':True,'logicalSizePivotCollisionRenderPreserved':True,
            'integer2xExportExact':bool(np.array_equal(np.asarray(exported),np.repeat(np.repeat(mapped,2,axis=0),2,axis=1)))})
    registry={'scope':'WORLD-OAKVALLEY-FARMS-06','assets':definitions,'instanceMappings':instances,
        'adaptedExistingPropCount':2,'newOriginalArtCount':0,'palette_changed':True,'rgbRecolored':True,
        'exactOriginalRGB':False,'originalSourceFilesOverwritten':False,'userApproval':'pending',
        'distribution':'private_only','woodPalette':WOOD.tolist(),'woodInputLumaRange':source_range,
        'mapping':mapping,'selectedTreatment':'A: timber only, original stone preserved',
        'rejectedTreatment':'B: five-color stone adaptation excluded because of stepped stone detail',
        'sittingAnimationImplemented':False,'formalEditorImport':'unverified'}
    write_json(out/'selected-props-registry.json',registry)
    write_json(out/'selected-props-provenance.json',{
        'operation':'existing two-prop material adaptation, no new original art',
        'inputBundleSha256':digest(original_bundle_raw),'inputSourceSheetSha256':digest(sheet_raw),
        'sources':source_records,'woodPalette':WOOD.tolist(),'woodInputLumaRange':source_range,
        'paletteEvidence':[{'rgb':list(c),'actualSourceOccurrences':v} for c,v in palette_evidence.items()],
        'mapping':mapping,'checks':checks,'newOriginalArtCount':0,'adaptedExistingPropCount':2,
        'palette_changed':True,'exactOriginalRGB':False,'distribution':'private_only',
        'licenseEvidence':'project/asset-catalog/ASSET-LICENSES.md A02: modification permitted; raw/derived redistribution prohibited',
        'userApproval':'pending','formalEditorImport':'unverified'})
    assert bundle_path.read_bytes()==original_bundle_raw
    assert source_path.read_bytes()==sheet_raw
    print(json.dumps({'registry':str(out/'selected-props-registry.json'),'checks':checks},ensure_ascii=False))

if __name__=='__main__':
    main()
