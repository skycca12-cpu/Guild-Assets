"""Lossless game-asset repacking. No drawing, body deformation, or recoloring.

Uses existing full frames, retaining RGBA pixels and recording source hashes.
This produces an unapproved trial, not replacement production assets.
"""
from pathlib import Path
from PIL import Image
import base64, hashlib, json, shutil

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent
BASE = WORK / 'source/remote_baseline/docs/assets'
DIRS = ['down', 'left', 'up', 'right']
NAMES = {'elena':'엘레나','sophia':'소피아','lilith':'리리스','belpina':'벨피나',
         'marta':'마르타','bram':'브람','kyle':'카일','ethan':'에단','player':'주인공','karen':'카렌'}
ORDER = list(NAMES)
REF = 'fded79d815bb6bcb940c9b3ca9fd953d07dc9e37'
GAME_REF = 'e5b7c876a08c5a58428c4726bf65336f2a715c2f'
SOURCE_ELENA = WORK / 'source/elena_v2_sheet.png'
assert hashlib.sha256(SOURCE_ELENA.read_bytes()).hexdigest() == '47fe1ff6ce7e89384556e209fa9181b119e01c15add3160fe7909308e7185a4f'

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def rgba_hash(img):
    return hashlib.sha256(img.convert('RGBA').tobytes()).hexdigest()

profile = {
 'id':'humanoid-elena-v2-scale-trial-1','status':'그래픽검수대기','userApproved':False,
 'cellSize':{'width':96,'height':96},'tileSize':16,'drawSize':18,
 'footAnchor':{'x':48,'y':92},'destination':{'x':'worldX - drawSize / 2','y':'worldY + 0.6 - drawSize'},
 'sampler':'pixel_snap_high','sourceInset':0.2,'sourceSpan':95.6,
 'walkFps':9.5,'idleFps':{'down':4.5,'left':4,'up':4,'right':4},
 'collisionRadiusReference':4.6,'productionCollisionChanged':False,
 'sourcePixelTransforms':[],'proceduralBodyCutWalk':False,'perFrameScale':False,
 'missingWalkPolicy':'same-direction static; explicitly not a completed walk animation',
 'reference':{'repository':'skycca12-cpu/Dungeon-Guild-Game','commit':GAME_REF,
              'path':'public/assets/sd_v2/elena_v2_sheet.png',
              'sha256':hashlib.sha256(SOURCE_ELENA.read_bytes()).hexdigest()},
 'notes':['96x96 is a frame canvas, not an 18px-tall opaque body.',
          'Elena visible body height is 15.75–16.69 world px at drawSize 18.',
          'Original proportions and character-specific silhouettes are preserved.',
          'Source timings are preserved in each manifest; trial default uses Elena timing.',
          'All resampling occurs once in the renderer; the PNG pixels are unchanged.',
          'Formal game, saves, multiplayer, furniture actions and approval state are unchanged.']
}
save_json(ROOT/'common-profile.json', profile)
manifest = {'version':'2026-12-04-elena-scale-1','status':'그래픽검수대기','userApproved':False,
 'profile':profile,'order':ORDER,'actors':{},'trialGameBase':'REGION-PILOT-04 attachment; not latest main build',
 'remoteAssetsCommit':REF,'remoteGameCommit':GAME_REF}
audit = {'sourcePreserved':True,'pixelChecks':[],'counts':{'actorsWithWalk':0,'walkFrames':0,'idleFrames':0,'staticFrames':0},
         'statusWarning':'File validation is not visual approval.'}
elena = Image.open(SOURCE_ELENA).convert('RGBA')
for actor in ORDER:
    out = ROOT/'actors'/actor
    (out/'frames').mkdir(parents=True,exist_ok=True)
    atlas = Image.new('RGBA',(576,768),(0,0,0,0))
    static = Image.new('RGBA',(384,96),(0,0,0,0))
    entry = {'id':actor,'nameKo':NAMES[actor],'profileId':profile['id'],
             'status':'수정필요' if actor in ['lilith','marta','ethan'] else '그래픽검수대기',
             'userApproved':False,'newArt':False,'atlas':f'actors/{actor}/atlas.png',
             'staticSheet':f'actors/{actor}/static.png','clips':{},'sources':[],
             'blockedDirections':{'walk':{'lilith':['down','up'],'marta':['up'],'ethan':['down','up']}.get(actor,[])}}
    if actor=='karen':
        src=WORK/'source/extracted/playtest/assets/sd_sprites/npc_scouter.png'
        source_static=Image.open(src).convert('RGBA')
        entry['status']='제작중'
        entry['limitations']=['Existing 4-direction static only; no source walk. No synthetic walking created.']
    elif actor=='elena':
        entry['limitations']=['Right walk is exact mirror of left; transition/lighting needs movement review.',
                              'Back walk has limited foot separation; actual moving foot slip is unverified.',
                              'Side/back idle contains intentional repeated slots; preserved exactly.']
    else:
        entry['limitations']=['Repacked existing frames, not newly drawn frames. Browser movement still unverified.']
        if actor in ['lilith','marta','ethan']:
            entry['limitations'].append('Known source silhouette drift in some walking directions; excluded by default in game trial.')
    for di,d in enumerate(DIRS):
        if actor=='elena':
            sf=elena.crop((0,di*96,96,(di+1)*96))
        elif actor=='karen':
            sf=source_static.crop((di*96,0,(di+1)*96,96))
        else:
            src=BASE/f'{actor}-static-{d}/{actor}-static-{d}.png'
            sf=Image.open(src).convert('RGBA')
            entry['sources'].append({'path':str(src.relative_to(BASE.parent.parent)),
                                     'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'ref':REF})
        assert sf.size==(96,96)
        static.paste(sf,(di*96,0)); sf.save(out/'frames'/f'static_{d}.png')
        audit['counts']['staticFrames']+=1
        entry['clips'][f'static_{d}']={'sheet':'static','row':0,'columns':[di],'frameCount':1,
                                      'frameDurationsMs':[1000],'loop':True,'visualApproved':False}
        if actor=='karen': continue
        for action,frame_count,row in [('idle',4,di),('walk',6,di+4)]:
            fps=profile['walkFps'] if action=='walk' else profile['idleFps'][d]
            source_meta=None
            if actor=='elena':
                frames=[elena.crop((i*96,row*96,(i+1)*96,(row+1)*96)) for i in range(frame_count)]
                source_durations=[1000/fps]*frame_count
                source_path='public/assets/sd_v2/elena_v2_sheet.png'
            else:
                src=BASE/f'{actor}-{action}-{d}/{actor}_{action}_{d}_sheet.png'
                sheet=Image.open(src).convert('RGBA')
                assert sheet.size==(96*frame_count,96),(src,sheet.size)
                frames=[sheet.crop((i*96,0,(i+1)*96,96)) for i in range(frame_count)]
                source_meta=json.loads((src.parent/f'{actor}_{action}_{d}_animation.json').read_text())
                source_durations=source_meta['frameDurationsMs']
                source_path=str(src.relative_to(BASE.parent.parent))
                entry['sources'].append({'path':source_path,'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'ref':REF})
            hashes=[]; bboxes=[]
            for fi,frame in enumerate(frames):
                atlas.paste(frame,(fi*96,row*96))
                frame.save(out/'frames'/f'{action}_{d}_{fi+1:02}.png')
                packed=atlas.crop((fi*96,row*96,(fi+1)*96,(row+1)*96))
                original_hash=rgba_hash(frame); assert rgba_hash(packed)==original_hash
                hashes.append(original_hash);bboxes.append(list(frame.getbbox()))
                audit['pixelChecks'].append({'actor':actor,'action':action,'direction':d,'frame':fi,
                    'rgbaUnchanged':True,'rgbaSha256':original_hash,'bounds':list(frame.getbbox())})
            entry['clips'][f'{action}_{d}']={'sheet':'atlas','row':row,'columns':list(range(frame_count)),
                'frameCount':frame_count,'frameDurationsMs':[1000/fps]*frame_count,
                'sourceFrameDurationsMs':source_durations,'sourceCycleMs':sum(source_durations),
                'cycleMs':1000*frame_count/fps,'loop':True,'visualApproved':False,
                'uniquePixelFrames':len(set(hashes)),'bounds':bboxes,'sourcePath':source_path,
                'knownSourceDefect':action=='walk' and d in entry['blockedDirections']['walk']}
            audit['counts'][action+'Frames']+=frame_count
    static.save(out/'static.png',optimize=True)
    if actor!='karen':
        atlas.save(out/'atlas.png',optimize=True)
        audit['counts']['actorsWithWalk']+=1
    else: entry['atlas']=None
    save_json(out/'manifest.json',entry);manifest['actors'][actor]=entry
save_json(ROOT/'manifest.json',manifest)
save_json(ROOT/'qa/pixel-preservation.json',audit)
embedded={'manifest':manifest,'images':{}}
for actor,entry in manifest['actors'].items():
    for key in ['atlas','staticSheet']:
        path=entry[key]
        if path:embedded['images'][path]='data:image/png;base64,'+base64.b64encode((ROOT/path).read_bytes()).decode()
(ROOT/'src').mkdir(exist_ok=True)
(ROOT/'src/embedded-assets.js').write_text('globalThis.CHARACTER_TRIAL_DATA = '+json.dumps(embedded,ensure_ascii=False,separators=(',',':'))+';\n')
print(json.dumps({'output':str(ROOT),'counts':audit['counts'],'rgbaFramesVerified':len(audit['pixelChecks']),
                  'sourceElenaSha256':hashlib.sha256(SOURCE_ELENA.read_bytes()).hexdigest()},ensure_ascii=False))
