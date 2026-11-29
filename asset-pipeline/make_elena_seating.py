"""Animate a seated profile using a separately redrawn skirt, knee and boot."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageEnhance
import tempfile
from server import ASSETS,DATA,read,write
from make_elena_walk import sample,NEAR,GROUND,BACKGROUND

SOURCE=ASSETS/'elena-static-left'/'elena_idle_left.png'
OUTLINE='#30201f'
SKIRT='#663537'
HEM='#492c2e'
SKIRT_LIGHT='#864648'
SKIN='#f9bc9e'
SKIN_SHADE='#d18570'


def mask_crop(source,box,vertices):
    mask=Image.new('L',source.size)
    ImageDraw.Draw(mask).polygon(vertices,fill=255)
    output=Image.new('RGBA',source.size)
    output.paste(source,(0,0),mask)
    return output.crop(box)


def draw_bent(source,depth,slide,knee,breathe=0):
    result=Image.new('RGBA',(96,96))
    cut=67
    # Lower the pelvis, keep the proportions of the upper body, and place the
    # knees in front of the hips. A small silhouette of the rear boot peeks out.
    upper=source.crop((0,0,96,cut+breathe))
    thigh_y=74+depth//3
    hip_y=cut+depth-2
    low_hem=thigh_y+3
    back_x=58+slide
    near_boot=source.crop((39,80,56,92))
    far_boot=near_boot.copy()
    dim=ImageEnhance.Brightness(far_boot.convert('RGB')).enhance(.68).convert('RGBA')
    dim.putalpha(far_boot.getchannel('A'))
    shoe_x=knee-4
    result.alpha_composite(dim,(shoe_x+4,79))
    pen=ImageDraw.Draw(result)
    pen.polygon([(knee-2,thigh_y),(knee+5,thigh_y-1),(knee+7,80),(knee+6,85),(knee,84),(knee-2,81)],fill=SKIN,outline=OUTLINE)
    pen.line([(knee,81),(knee+4,82),(knee+6,81)],fill=SKIN_SHADE,width=1)
    result.alpha_composite(near_boot,(shoe_x,80))
    pen.polygon([(42+slide,hip_y-5),(54+slide,hip_y-5),(back_x,hip_y-1),(back_x+2,hip_y+3),
                 (back_x,low_hem-1),(50+slide,low_hem),(knee+2,low_hem),
                 (knee-3,low_hem-1),(knee-3,thigh_y-2),(knee,thigh_y-4),(41+slide,hip_y-2)],
                fill=SKIRT,outline=OUTLINE)
    pen.line([(knee,thigh_y-3),(knee+7,thigh_y-3),(49+slide,hip_y-1)],fill=SKIRT_LIGHT,width=1)
    pen.line([(knee-2,low_hem-2),(knee+6,low_hem-1),(back_x-1,low_hem-2)],fill=HEM,width=1)
    for n in range(3):
        pen.point((knee+3+n,thigh_y-1+(n%2)),fill='#a36f47')
    result.alpha_composite(upper,(slide,depth))
    cuff=mask_crop(source,(46,63,57,74),[(46,64),(51,63),(55,66),(56,70),(54,73),(48,73),(46,71)])
    # That arm rests forward on the lap as the hip settles.
    result.alpha_composite(cuff,(45+slide-max(0,depth-7),62+depth))
    return result


def build(folder,action,frames,durations,poses,loop):
    asset=f'elena-{action}'
    folder.mkdir(exist_ok=True,parents=True)
    write(folder/'working.json',{'action':action,'frame':1})
    assert len({frame.tobytes() for frame in frames})==4
    assert all(frame.getbbox()[3]==GROUND for frame in frames)
    tiny=[frame.resize((18,18),NEAR) for frame in frames]
    assert len({frame.tobytes() for frame in tiny})>=2
    names=[f'elena_{action}_{i+1:02}.png' for i in range(4)]
    with tempfile.TemporaryDirectory(dir=DATA) as scratch:
        scratch=Path(scratch)
        sheet=Image.new('RGBA',(384,96))
        preview=Image.new('RGBA',(440,186),BACKGROUND)
        pen=ImageDraw.Draw(preview)
        gifs=[]
        for i,(frame,small,name) in enumerate(zip(frames,tiny,names)):
            frame.save(scratch/name)
            sheet.alpha_composite(frame,(i*96,0))
            plate=Image.new('RGBA',(624,312),BACKGROUND)
            sample(frame,plate,(12,12),3)
            sample(small,plate,(396,84),8)
            gifs.append(plate.convert('RGB'))
            sample(frame,preview,(i*110+7,23),1)
            sample(small,preview,(i*110+28,122),3)
            pen.text((i*110+10,7),f'{i+1:02}  {durations[i]} ms',fill='#f2dbc6')
            write(folder/'working.json',{'action':action,'frame':i+1})
        base='elena_'+action
        sheet_name=base+'_sheet.png'
        gif_name=base+'_loop.gif'
        preview_name=base+'_preview.png'
        anim_name=base+'_animation.json'
        sheet.save(scratch/sheet_name)
        preview.convert('RGB').save(scratch/preview_name)
        gifs[0].save(scratch/gif_name,save_all=True,append_images=gifs[1:],loop=0,duration=durations,disposal=2)
        anchor=dict(x=48,y=92)
        seat=dict(x=56,y=77)
        write(scratch/anim_name,dict(characterId='elena',action=action,direction='left',frameSize=dict(width=96,height=96),frameCount=4,
            frameOrder=list(range(4)),frameDurationsMs=durations,cycleDurationMs=sum(durations),poses=poses,footAnchor=anchor,seatAnchor=seat,
            propAnchors={},drawSize=18,tileSize=16,sampler='nearest',loop=loop,sheet=sheet_name, frames=[
                dict(x=i*96,y=0,width=96,height=96,image=name) for i,name in enumerate(names)]))
        write(scratch/'asset.json',dict(pngs=names,durationsMs=durations,footAnchor=anchor,sheet=sheet_name,gif=gif_name,
            gifLayout='elena-review',preview=preview_name,sourceMetadata=anim_name,loop=loop,
            notes='왼쪽을 보는 의자 동작. 의자 이미지와 게임 배치 검수는 별도입니다.'))
        for path in sorted(scratch.iterdir(),key=lambda p:p.name=='asset.json'):
            path.replace(folder/path.name)
        (folder/'working.json').unlink(missing_ok=True)


if __name__=='__main__':
    with Image.open(SOURCE) as image:
        base=image.convert('RGBA')
    bend=draw_bent(base,4,1,39)
    lower=draw_bent(base,8,3,36)
    seated=draw_bent(base,10,4,34)
    breathe_a=draw_bent(base,10,4,34,1)
    breathe_b=draw_bent(base,9,4,34,1)
    breathe_c=draw_bent(base,9,4,34,0)
    build(ASSETS/'elena-sit','sit',[base,bend,lower,seated],[140,120,130,210],['standing','bend','lower','settle'],False)
    build(ASSETS/'elena-seated','seated',[seated,breathe_a,breathe_b,breathe_c],[440,170,450,170],['rest','inhale','hold','exhale'],True)
    build(ASSETS/'elena-stand','stand',[seated,lower,bend,base],[100,110,140,220],['seated','push','rise','standing'],False)
