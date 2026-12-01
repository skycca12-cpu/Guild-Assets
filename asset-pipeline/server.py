import io
import json
import os
import re
import tempfile
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from threading import Lock
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image
from animation_review import RULESET, validate_motion
from quality import visible_image,stamp,shape_problems,compare_sheet,compare_gif,compare_layers

BASE=Path(__file__).resolve().parent
DATA=BASE/'production'
ASSETS=DATA/'assets'
REVIEWS=DATA/'reviews'
WEB=BASE/'dist'
LOCK=Lock()
ID=re.compile(r'[a-z0-9-]{1,100}')

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as fd:
        json.dump(data,fd,ensure_ascii=False,indent=2)
    os.replace(fd.name,path)

def getfile(folder,name):
    if not isinstance(name,str) or Path(name).name!=name or '/' in name or '\\' in name:
        raise ValueError('잘못된 파일명')
    path=folder/name
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f'{name} 파일 누락')
    return path

@lru_cache(maxsize=4096)
def image_check(path,modified,transparent=True):
    with Image.open(path) as im:
        expected='GIF' if path.suffix.lower()=='.gif' else 'PNG'
        if im.format!=expected: raise ValueError(f'{path.name} 형식 불일치')
        size=im.size
        n=im.n_frames
        for i in range(n):
            im.seek(i)
            rgba=im.convert('RGBA')
            rgba.load()
            if rgba.getchannel('A').getbbox() is None: raise ValueError(f'{path.name}의 {i+1}번 프레임이 비어 있음')
            if transparent and expected=='PNG' and rgba.getchannel('A').getextrema()[0]==255: raise ValueError(f'{path.name} 투명 배경 없음')
        return size,n

def inspect_image(path):
    return image_check(path,path.stat().st_mtime_ns)

def load_occlusion(folder, visibility, base):
    names = visibility.get('layers')
    order = visibility.get('drawOrder')
    if not isinstance(names, dict) or set(names) not in ({'back','front'}, {'back','cover','front'}):
        raise ValueError('가림 레이어 역할 불일치')
    expected = ['back','actor',*(['cover'] if 'cover' in names else []),'front']
    if order != expected:
        raise ValueError('가림 레이어 순서 불일치')
    paths = [getfile(folder,names[role]) for role in expected if role != 'actor']
    if len(set(paths)) != len(paths):
        raise ValueError('가림 레이어 파일명 중복')
    for path in paths:
        if path.suffix.lower() != '.png' or inspect_image(path) != (base.size,1):
            raise ValueError(f'{path.name} 가림 레이어 PNG 규격 불일치')
    compare_layers(base,[visible_image(path) for path in paths])
    return names,paths


def prop_attachment_paths(source, required, frame_size):
    def valid_point(point, size):
        return isinstance(point,dict) and all(
            type(point.get(axis)) is int and 0<=point[axis]<limit
            for axis,limit in zip(('x','y'),size)
        )

    anchors=source.get('propAnchors',{})
    bindings=source.get('propBindings',{})
    if not isinstance(anchors,dict) or not isinstance(bindings,dict):
        raise ValueError('소품 연결 규격 불일치')
    for role,points in anchors.items():
        if role=='convention': continue
        if not isinstance(points,list) or len(points)!=required:
            raise ValueError(f'{role} 소품 좌표와 프레임 수 불일치')
        if any(not valid_point(point,frame_size) for point in points if point is not None):
            raise ValueError(f'{role} 소품 좌표가 프레임 범위를 벗어남')
    paths=[]
    for role,binding in bindings.items():
        key=binding.get('assetId') if isinstance(binding,dict) else None
        if role not in anchors or role=='convention' or not isinstance(key,str) or not ID.fullmatch(key):
            raise ValueError(f'{role} 소품 연결 항목 불일치')
        path=getfile(ASSETS/key,binding.get('png'))
        if path.suffix.lower()!='.png':
            raise ValueError(f'{role} 소품 PNG 필요')
        size,count=inspect_image(path)
        preview=binding.get('previewSize')
        if count!=1 or not valid_point(binding.get('sourcePivot'),size):
            raise ValueError(f'{role} 소품 원점이 PNG 범위를 벗어남')
        if not isinstance(preview,list) or len(preview)!=2 or any(type(n) is not int or n<1 for n in preview):
            raise ValueError(f'{role} 소품 미리보기 규격 불일치')
        paths.append(path)
    return paths


def report(row):
    key=row['id']
    folder=ASSETS/key
    item={**row,'status':'waiting','files':{},'errors':[],'updated':0,
          'quality':{'filesGenerated':False,'fileCheck':'waiting','visualCheck':'waiting'},'verifiedFrames':0}
    have=folder/'asset.json'
    if folder.is_dir():
        existing=[path for path in folder.iterdir() if path.is_file()]
        item['updated']=max((path.stat().st_mtime_ns for path in existing),default=0)
        item['quality']['filesGenerated']=any(path.suffix.lower() in ('.png','.gif') for path in existing)
        progress=folder/'working.json'
        if progress.is_file():
            try: item['work']=read(progress)
            except (OSError,ValueError): item['work']={}
    if have.is_file():
        files=item['files']
        errors=item['errors']
        try:
            meta=read(have)
            names=meta.get('pngs',[])
            required=row['frames'] or 0
            if not isinstance(names,list) or not all(isinstance(name,str) for name in names): raise ValueError('PNG 프레임 목록 형식 오류')
            files.update(pngs=[],metadata='asset.json')
            frames=[]
            paths=[have]
            anchor=meta.get('footAnchor')
            if row.get('character') and row['kind'] in ('animation','sprite') and anchor!={'x':48,'y':92}:
                errors.append('발 앵커 규격 불일치')
            interaction=meta.get('interaction')
            if row['interaction'] and not isinstance(interaction,dict): errors.append('상호작용 메타데이터 누락')
            backdrop=row['kind']=='portrait-background'
            crop=meta.get('portraitCrop')
            bottom_bleed=row['kind']=='portrait' and crop=='waist-to-bottom-edge'
            if crop is not None and not bottom_bleed:
                errors.append('초상화 구도 메타데이터 불일치')
            if bottom_bleed:
                item['portraitCrop']=crop
            for index in range(required):
                try:
                    if index>=len(names): raise ValueError('프레임 누락')
                    path=getfile(folder,names[index])
                    if path.suffix.lower()!='.png': raise ValueError('PNG 형식 필요')
                    size,count=image_check(path,path.stat().st_mtime_ns,transparent=not backdrop)
                    if count!=1: raise ValueError('개별 PNG에 여러 프레임이 포함됨')
                    if row.get('size') and list(size)!=row['size']: raise ValueError('해상도 불일치')
                    frame=visible_image(path)
                    if backdrop:
                        problems=[] if frame.getchannel('A').getextrema()==(255,255) else ['초상화 배경은 불투명해야 합니다']
                    else:
                        problems=shape_problems(frame,anchor or (interaction or {}).get('anchor'),
                            row.get('separateParticles',False),row.get('action') in ('static','idle'),row.get('edgeTile',False),
                            bottom_bleed=bottom_bleed)
                    errors.extend(f'{index+1}번 {message}' for message in problems)
                    if not problems: item['verifiedFrames']+=1
                    frames.append(frame)
                    paths.append(path)
                    files['pngs'].append(path.name)
                except (ValueError,OSError) as error:
                    errors.append(f'{index+1}번 {error}')
            if len(names)!=required: errors.append(f'프레임 {len(names)}/{required}')
            if len(set(names))!=len(names): errors.append('중복 프레임 경로')
            visibility=(interaction or {}).get('visibility',{})
            if visibility.get('separateOcclusionAsset'):
                if row['kind']!='sprite' or len(frames)!=1:
                    raise ValueError('가림 레이어 원본 단일 PNG 필요')
                files['layers'],occlusion_paths=load_occlusion(folder,visibility,frames[0])
                paths.extend(occlusion_paths)
            timing=meta.get('durationsMs',[])
            valid_timing=isinstance(timing,list) and len(timing)==required and all(type(n) is int and n>0 for n in timing)
            if row['kind']=='animation':
                if not valid_timing: errors.append('프레임 재생 시간 오류')
                else: item['timing']=timing
            source=meta
            if meta.get('sourceMetadata'):
                data_path=getfile(folder,meta['sourceMetadata'])
                source=read(data_path)
                files['metadata']=data_path.name
                paths.append(data_path)
            positions=[(index*frame.width,0) for index,frame in enumerate(frames)]
            if row['kind']=='animation' and meta.get('sourceMetadata'):
                if any(source.get(key)!=val for key,val in {
                    'characterId':row.get('character'),'action':row.get('action'),'direction':row.get('direction'),
                    'frameCount':required,'frameSize':dict(zip(('width','height'),row.get('size',[]))),
                    'frameDurationsMs':timing,'footAnchor':anchor,'loop':meta.get('loop',True),'sheet':meta.get('sheet')}.items()):
                    errors.append('JSON과 애니메이션 규격 불일치')
                paths.extend(prop_attachment_paths(source,required,tuple(row['size'])))
                definitions=source.get('frames',[])
                if len(definitions)!=required or [f.get('image') for f in definitions]!=names or source.get('frameOrder')!=list(range(required)):
                    errors.append('JSON 프레임 순서 또는 경로 불일치')
                else:
                    positions=[(f['x'],f['y']) for f in definitions]
                    sizes=[(f.get('width'),f.get('height')) for f in definitions]
                    if sizes!=[frame.size for frame in frames] or len(set(positions))!=required or any(type(n) is not int for pair in positions for n in pair):
                        errors.append('JSON 프레임 크기 또는 시트 좌표 불일치')
                    elif any((x,y)!=(index*frames[index].width,0) for index,(x,y) in enumerate(positions)):
                        errors.append('JSON 시트 프레임 시작 좌표 불일치')
            elif row.get('action')=='static' and meta.get('sourceMetadata'):
                direction=row['direction']
                direction_data=source.get('animations',{}).get(direction,{})
                spec=direction_data.get('frames',[])
                if source.get('characterId')!=row['character'] or source.get('footAnchor')!=anchor or direction_data.get('image')!=names[0] or source.get('sheet')!=meta.get('sheet') or len(spec)!=1 or (spec[0].get('width'),spec[0].get('height'))!=tuple(row['size']):
                    errors.append('JSON과 정지 스프라이트 규격 불일치')
                else: positions=[(spec[0]['x'],spec[0]['y'])]
            for prop in ('sheet','gif','preview'):
                try:
                    name=meta.get(prop)
                    if not name and not (row['kind']=='animation' and prop in ('sheet','gif')): continue
                    path=getfile(folder,name)
                    expected='.gif' if prop=='gif' else '.png'
                    if path.suffix.lower()!=expected: raise ValueError(f'{prop} 파일 형식 불일치')
                    size,count=image_check(path,path.stat().st_mtime_ns,transparent=prop!='preview')
                    if prop=='sheet' and row['kind']=='animation' and row.get('size') and (row['size'][0]*required,row['size'][1])!=size:
                        raise ValueError('시트 해상도 불일치')
                    if prop=='sheet' and len(frames)==required and len(positions)==required:
                        errors.extend(compare_sheet(path,frames,positions))
                    if prop=='gif' and len(frames)==required and valid_timing:
                        errors.extend(compare_gif(path,frames,timing,meta.get('gifLayout')))
                    files[prop]=path.name
                    paths.append(path)
                except (ValueError,OSError,TypeError) as error: errors.append(str(error))
            if meta.get('notes'): item['notes']=meta['notes']
            visual_path=folder/'visual-review.json'
            motion=row['kind']=='animation'
            item['quality']['fileCheck']='failed' if errors else 'passed'
            if motion:
                evidence_path=folder/'animation-review.json'
                findings=[]
                if evidence_path.is_file():
                    try:
                        findings=validate_motion(read(evidence_path),required)
                        paths.append(evidence_path)
                    except (OSError,ValueError):
                        findings=['동작 설계·검수 JSON을 읽을 수 없음']
                else:
                    findings=validate_motion(None,required)
                if len(frames)==required and len({frame.tobytes() for frame in frames})!=len(frames):
                    findings.append('동일 프레임 발견 · 멈춤 시간으로 표현하고 필요한 포즈만 사용')
                item['quality'].update(motionRuleset=RULESET,motionFindings=findings)
            if not errors:
                signature=stamp(paths)
                item['quality']['signature']=signature
                if visual_path.is_file():
                    visual=read(visual_path)
                    quality=item['quality']
                    quality['visualCheck']='stale'
                    if (
                        visual.get('signature')==signature and visual.get('status') in ('passed','failed') and
                        isinstance(visual.get('notes'),str) and visual['notes'].strip()
                    ):
                        current=visual.get('ruleset')==RULESET
                        if not motion or current and (visual['status']=='failed' or not findings):
                            quality.update(visualCheck=visual['status'],visualNotes=visual['notes'],
                                           visualCheckedAt=visual.get('checkedAt'))
            file_failed=item['quality']['fileCheck']=='failed'
            visual_check=item['quality']['visualCheck']
            if file_failed:
                item['status']='failed'
            elif motion and visual_check in ('stale','failed'):
                item['status']='revision'
            elif visual_check=='failed':
                item['status']='failed'
            elif required and visual_check=='passed':
                item['status']='complete'
            else:
                item['status']='active'
        except (OSError,ValueError,TypeError,AttributeError,IndexError,KeyError) as error:
            item['errors'].append(str(error))
            item['quality']['fileCheck']='failed'
            item['status']='failed'
    elif folder.is_dir() and item['updated']:
        item.update(status='active',errors=['검수용 asset.json 대기'])
    review=REVIEWS/f'{key}.json'
    if review.is_file():
        item['review']=read(review)
        if item['review']['pending']:
            item['status']='revision'
    return item

def snapshot():
    rows=read(DATA/'catalog.json')
    items=[report(row) for row in rows]
    counts={}
    for item in items:
        c=counts.setdefault(item['category'],dict(done=0,total=0,framesDone=0,framesTotal=0,unscoped=0,
            generated=0,filePassed=0,visualPassed=0,failed=0,revision=0))
        needed=item['frames'] or 0
        done=item['status']=='complete'
        c['done']+=done
        c['total']+=bool(needed)
        c['framesDone']+=needed if done else 0
        c['framesTotal']+=needed
        c['unscoped']+=not needed
        quality=item['quality']
        c['generated']+=quality['filesGenerated']
        c['filePassed']+=quality['fileCheck']=='passed'
        c['visualPassed']+=quality['visualCheck']=='passed'
        c['failed']+=quality['fileCheck']=='failed' or quality['visualCheck']=='failed'
        c['revision']+=item['status']=='revision'
    ready=[item['id'] for item in items if item['status']=='waiting' and not item.get('hold')]
    waiting=[item['id'] for item in items if item['status']=='waiting' and item.get('hold')]
    active=[item['id'] for item in items if item['status']=='active']
    revisions=[item['id'] for item in items if item['status']=='revision']
    planned=DATA/'work.json'
    work=read(planned) if planned.is_file() else {}
    external=[item['id'] for item in items if item.get('review',{}).get('pending')]
    planned=[key for key in work.get('next',[]) if key in ready or key in revisions or key in active]
    next_work=list(dict.fromkeys([*external,*planned,*revisions,*ready]))[:6]
    coverage={}
    for item in items:
        if not item.get('character'): continue
        c=coverage.setdefault(item['character'],dict(directions={},actionsPending=0))
        if item.get('direction'):
            action=item['action']
            entry=c['directions'].setdefault(action,dict(missing=[],pending=[]))
            if not item['quality']['filesGenerated']: entry['missing'].append(item['direction'])
            elif item['status']!='complete': entry['pending'].append(item['direction'])
        if item['kind']=='animation' and item['status']!='complete': c['actionsPending']+=1
    expansion_path=BASE/'expansion-art.json'
    expansion=read(expansion_path) if expansion_path.is_file() else None
    expansion_scope=None if expansion is None else {
        'status':expansion['scopeStatus'], 'totalAssets':expansion['totalAssets'],
        'registeredAssets':len(expansion['items']),
    }
    return {'items':items,'categories':counts,'totals':{k:sum(c[k] for c in counts.values()) for k in next(iter(counts.values()))},
            'briefing':dict(active=active,revisions=revisions,remaining=[*ready,*waiting],next=next_work,
              history=work.get('history',[]),coverage=coverage,expansionScope=expansion_scope)}

class Handler(BaseHTTPRequestHandler):
    def send(self,payload,kind='application/json; charset=utf-8',code=200,headers=()):
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        for k,v in headers: self.send_header(k,v)
        self.end_headers()
        self.wfile.write(payload)
    def json(self,data,code=200):
        self.send(json.dumps(data,ensure_ascii=False).encode(),code=code)
    def do_GET(self):
        path=unquote(urlsplit(self.path).path)
        try:
            if path=='/api/state': return self.json(snapshot())
            if path=='/api/export':
                buf=io.BytesIO()
                with ZipFile(buf,'w',ZIP_DEFLATED) as out:
                    for item in snapshot()['items']:
                        if item['status']!='complete': continue
                        folder=ASSETS/item['id']
                        for file in folder.iterdir():
                            if file.is_file(): out.write(file,file.relative_to(DATA))
                return self.send(buf.getvalue(),'application/zip',headers=[('Content-Disposition','attachment; filename="Dungeon-Verified-Assets.zip"')])
            if path.startswith('/assets/'):
                _,_,key,name=path.split('/')
                if not ID.fullmatch(key): raise ValueError('잘못된 경로')
                file=getfile(ASSETS/key,name)
            else:
                file=getfile(WEB, 'index.html' if path=='/' else path.removeprefix('/'))
            self.send(file.read_bytes(),guess_type(file)[0] or 'application/octet-stream')
        except (FileNotFoundError,ValueError): self.json({'error':'파일 없음'},404)
    def do_POST(self):
        if urlsplit(self.path).path!='/api/review': return self.json({'error':'경로 없음'},404)
        origin=self.headers.get('Origin','')
        if urlsplit(origin).netloc!=self.headers.get('Host','') or urlsplit(origin).scheme not in ('http','https'):
            return self.json({'error':'같은 현황판에서 요청해 주세요.'},403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=12000: raise ValueError('요청 크기 제한')
            payload=json.loads(self.rfile.read(size))
            key=payload['id']
            note=payload['note'].strip()
            pending=payload['pending']
            if not ID.fullmatch(key) or not any(a['id']==key for a in read(DATA/'catalog.json')) or len(note)>2000 or type(pending) is not bool or (pending and not note):
                raise ValueError('항목 및 요청 내용을 확인해 주세요.')
            with LOCK:
                file=REVIEWS/(key+'.json')
                old=read(file) if file.is_file() else {}
                history=old.get('history',[])
                from datetime import datetime, timezone
                update=dict(pending=pending,note=note,at=datetime.now(timezone.utc).isoformat())
                write(file,{**update,'history':[*history,update]})
            return self.json({'ok':True})
        except (KeyError,ValueError,TypeError,AttributeError) as error:
            self.json({'error':str(error)},400)

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('--host',default='127.0.0.1')
    cli.add_argument('--port',type=int,default=int(os.environ.get('PORT','8765')))
    cli.add_argument('--strictPort',action='store_true')
    args=cli.parse_args()
    port=args.port
    server=ThreadingHTTPServer((args.host,port),Handler)
    print(f'Asset board listening on port {port}',flush=True)
    server.serve_forever()
