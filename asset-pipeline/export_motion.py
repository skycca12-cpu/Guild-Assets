"""Package independently authored PNG frames without modifying their artwork."""
from pathlib import Path
import tempfile
from PIL import Image,ImageDraw
from server import ASSETS,DATA,write

NEAR=Image.Resampling.NEAREST
BG='#292438'
ANCHOR={'x':48,'y':92}

def sampled(frame, target, xy, width, height):
    target.alpha_composite(frame.resize((width,height),NEAR),xy)

def export(folder_id,character,action,direction,source_paths,durations,poses,loop,evidence,seat=None):
    count=len(source_paths)
    if count!=len(durations) or count!=len(poses):
        raise ValueError("frame, timing and pose counts disagree")
    frames=[]
    for path in source_paths:
        with Image.open(path) as source:
            frames.append(source.convert('RGBA'))
    if any(frame.size!=(96,96) for frame in frames):
        raise ValueError("expected 96×96 frames")
    directory=ASSETS/folder_id
    directory.mkdir(exist_ok=True,parents=True)
    prefix=f'{character}_{action}_{direction}' if action in ('walk','idle') else f'{character}_{action}'
    names=[f'{prefix}_{i+1:02}.png' for i in range(count)]
    with tempfile.TemporaryDirectory(dir=DATA) as temporary:
        scratch=Path(temporary)
        atlas=Image.new('RGBA',(96*count,96))
        overview=Image.new('RGBA',(160*count,205),BG)
        title=ImageDraw.Draw(overview)
        gif=[]
        for i,(frame,name) in enumerate(zip(frames,names)):
            frame.save(scratch/name)
            atlas.alpha_composite(frame,(96*i,0))
            native=frame.resize((18,18),NEAR)
            plate=Image.new('RGBA',(624,312),BG)
            sampled(frame,plate,(12,12),288,288)
            sampled(native,plate,(396,84),144,144)
            gif.append(plate.convert('RGB'))
            sampled(frame,overview,(160*i+8,22),144,144)
            overview.alpha_composite(native,(160*i+64,172))
            title.text((160*i+8,6),f'{i+1:02}  {durations[i]} ms',fill='white')
        png_name=prefix+'_sheet.png'
        gif_name=prefix+'_loop.gif'
        preview_name=prefix+'_preview.png'
        info_name=prefix+'_animation.json'
        atlas.save(scratch/png_name)
        overview.convert('RGB').save(scratch/preview_name)
        gif[0].save(scratch/gif_name,save_all=True,append_images=gif[1:],duration=durations,loop=0,disposal=2,optimize=False)
        meta=dict(characterId=character,action=action,direction=direction,frameSize=dict(width=96,height=96),
            frameCount=count,frameOrder=list(range(count)),frameDurationsMs=durations,cycleDurationMs=sum(durations),
            poses=poses,footAnchor=ANCHOR,propAnchors={},drawSize=18,tileSize=16,sampler='nearest',
            loop=loop,sheet=png_name,frames=[dict(x=i*96,y=0,width=96,height=96,image=name) for i,name in enumerate(names)])
        if seat is not None:
            meta['seatAnchor']=seat
        write(scratch/info_name,meta)
        write(scratch/'animation-review.json',evidence)
        write(scratch/'asset.json',dict(pngs=names,durationsMs=durations,footAnchor=ANCHOR,sheet=png_name,gif=gif_name,
            gifLayout='elena-review',preview=preview_name,sourceMetadata=info_name,loop=loop,
            notes='게임 내 의자·충돌 영역과의 결합은 미확인입니다. GIF는 검수 편의를 위해 반복합니다.'))
        for path in sorted(scratch.iterdir(),key=lambda s:s.name=='asset.json'):
            path.replace(directory/path.name)
    return directory
