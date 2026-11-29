"""Build the El﻿ena walk cycle by moving separately masked limbs at pixel scale."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance,ImageFont
import argparse
import tempfile
from server import ASSETS,DATA,read,write

DURATIONS=[110,100,90,110,100,90]
POSES=['left-contact','left-load','left-passing','right-contact','right-load','right-passing']
GROUND=92
BACKGROUND='#292438'
NEAR=Image.Resampling.NEAREST
# Small perspective changes are applied separately to the advancing and receding boot.
# Each tuple gives y of the shoe sole, lateral offset at the ankle, and width adjustment.
FRONT=[((92,-2,1),(86,1,-1)),((92,-1,1),(83,2,-2)),((92,0,0),(87,0,-1)),
       ((86,-1,-1),(92,2,1)),((83,-2,-2),(92,1,1)),((87,0,-1),(92,0,0))]
BACK=[((92,-1,0),(85,1,-1)),((92,-1,0),(82,2,-1)),((92,0,0),(86,1,-1)),
      ((85,-1,-1),(92,1,0)),((82,-2,-1),(92,1,0)),((86,-1,-1),(92,0,0))]
PROFILE=[((89,-5,0),(92,5,1)),((86,-5,-1),(92,2,0)),((88,0,-1),(92,0,0)),
         ((92,5,1),(89,-5,0)),((92,2,0),(86,-5,-1)),((92,0,0),(88,0,-1))]


def limb(source, left, right, from_y, floor, offset, width_delta, shade=1):
    raw=source.crop((left,from_y,right,GROUND))
    height=floor-from_y
    assert height>0
    width=raw.width+width_delta
    sample=Image.new('RGBA',(width+8,height))
    texture=raw.resize((width,height),NEAR)
    if shade!=1:
        alpha=texture.getchannel('A')
        texture=ImageEnhance.Brightness(texture.convert('RGB')).enhance(shade).convert('RGBA')
        texture.putalpha(alpha)
    for row in range(height):
        slide=round(offset*row/max(1,height-1))
        line=texture.crop((0,row,width,row+1))
        sample.paste(line,(4+slide,row))
    return sample,(left-4-width_delta//2,from_y)


def body(source, hem, step, profile):
    upper=Image.new('RGBA',source.size)
    # The cut is hidden behind the skirt hem. The head stays unchanged.
    upper.paste(source.crop((0,0,96,hem)),(0,0))
    if step%3==1:
        lower=upper.crop((0,56,96,hem))
        upper.paste((0,0,0,0),(0,56,96,hem))
        upper.paste(lower.resize((96,lower.height+1),NEAR),(0,56))
    if not profile:
        arm_direction=1 if step<3 else -1
        amount=[1,0,1][step%3]
        if amount:
            original=upper.copy()
            for start,end,delta in ((28,39,amount*arm_direction),(59,71,-amount*arm_direction)):
                # Move the visible lower part of each hand and preserve anchored cuffs.
                part=original.crop((start,68,end,71))
                upper.paste((0,0,0,0),(start,68,end,71))
                upper.paste(part,(start,68+delta),part.getchannel('A'))
    return upper


def render_frame(direction, source, step):
    profile=direction in ('left','right')
    if profile:
        # Each side has its own approved artwork. Only stride coordinates reflect.
        source_mirrored=direction=='right'
        specs=PROFILE[step]
        if source_mirrored: specs=tuple((y,-x,w) for y,x,w in specs)
        regions=((39,59),(39,59)) if direction=='left' else ((37,58),(37,58))
        from_y=76
    else:
        specs=(FRONT if direction=='down' else BACK)[step]
        regions=((34,48),(48,65))
        from_y=75
    frame=Image.new('RGBA',(96,96))
    order=sorted(range(2),key=lambda index:specs[index][0])
    for index in order:
        floor,offset,width_delta=specs[index]
        image,position=limb(source,*regions[index],from_y,floor,offset,width_delta,
            .78 if profile and index==0 else 1)
        frame.alpha_composite(image,position)
    frame.alpha_composite(body(source,from_y+2,step,profile))
    return frame


def sample(frame,canvas,xy,scale):
    canvas.alpha_composite(frame.resize((frame.width*scale,frame.height*scale),NEAR),xy)


def build(direction):
    source_path=ASSETS/f'elena-static-{direction}'/f'elena_idle_{direction}.png'
    with Image.open(source_path) as image:
        source=image.convert('RGBA')
    asset=f'elena-walk-{direction}'
    folder=ASSETS/asset
    folder.mkdir(exist_ok=True,parents=True)
    write(folder/'working.json',{'action':'걷기','frame':1})
    with tempfile.TemporaryDirectory(dir=DATA) as temporary:
        tmp=Path(temporary)
        names=[]
        frames=[]
        for step in range(6):
            frame=render_frame(direction,source,step)
            name=f'elena_walk_{direction}_{step+1:02}.png'
            frame.save(tmp/name)
            frames.append(frame)
            names.append(name)
            write(folder/'working.json',{'action':'걷기','frame':step+1})
        assert len({frame.tobytes() for frame in frames})==6
        assert all(frame.getbbox()[3]==GROUND for frame in frames)
        resized=[frame.resize((18,18),NEAR) for frame in frames]
        assert len({frame.tobytes() for frame in resized})>=5
        sheet=Image.new('RGBA',(576,96))
        proof=Image.new('RGBA',(648,186),BACKGROUND)
        pen=ImageDraw.Draw(proof)
        rendered=[]
        for index,(frame,tiny) in enumerate(zip(frames,resized)):
            sheet.alpha_composite(frame,(index*96,0))
            review=Image.new('RGBA',(624,312),BACKGROUND)
            sample(frame,review,(12,12),3)
            sample(tiny,review,(396,84),8)
            rendered.append(review.convert('RGB'))
            sample(frame,proof,(index*108+6,24),1)
            sample(tiny,proof,(index*108+27,124),3)
            pen.text((index*108+8,7),f'{index+1:02}  {DURATIONS[index]} ms',fill='#f2dbc6')
        prefix=f'elena_walk_{direction}'
        sheet_name=prefix+'_sheet.png'
        gif_name=prefix+'_loop.gif'
        preview_name=prefix+'_preview.png'
        source_name=prefix+'_animation.json'
        sheet.save(tmp/sheet_name)
        proof.convert('RGB').save(tmp/preview_name)
        rendered[0].save(tmp/gif_name,save_all=True,append_images=rendered[1:],duration=DURATIONS,loop=0,disposal=2,optimize=False)
        anchor=dict(x=48,y=92)
        write(tmp/source_name,dict(characterId='elena',action='walk',direction=direction,frameSize=dict(width=96,height=96),frameCount=6,
            frameOrder=list(range(6)),frameDurationsMs=DURATIONS,cycleDurationMs=sum(DURATIONS),poses=POSES,footAnchor=anchor,
            propAnchors={},drawSize=18,tileSize=16,sampler='nearest',loop=True,sheet=sheet_name,
            frames=[dict(x=i*96,y=0,width=96,height=96,image=name) for i,name in enumerate(names)]))
        write(tmp/'asset.json',dict(pngs=names,durationsMs=DURATIONS,footAnchor=anchor,sheet=sheet_name,gif=gif_name,
            gifLayout='elena-review',preview=preview_name,sourceMetadata=source_name,notes='고정 좌표에서 반복하는 걷기 에셋 · 이동 속도는 게임에서 연동합니다.'))
        for file in sorted(tmp.iterdir(),key=lambda path:path.name=='asset.json'):
            file.replace(folder/file.name)
        (folder/'working.json').unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('direction',choices=['down','left','up','right'])
    build(parser.parse_args().direction)
