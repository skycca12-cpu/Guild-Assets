from pathlib import Path
from PIL import Image, ImageDraw
import json
root=Path(__file__).resolve().parent
out=root/"modules"
status=json.loads((out/"modules.json").read_text())
board=Image.new("RGB",(960,585),"#39404a")
d=ImageDraw.Draw(board)
cases=[
 ("down","down",(32,0),"left",(0,-32)),
 ("left","up",(-32,0),"left",(0,-32)),
 ("up","up",(-32,0),"right",(0,32)),
 ("right","down",(32,0),"right",(0,32)),
]
for c,(key,h,hxy,v,vxy) in enumerate(cases):
    x=12+c*238
    d.text((x,8),key.upper(),fill="white")
    files=[Image.open(out/f"oak-{kind}-{f}.png").convert("RGBA")
           for kind,f in (("link",key),("corner",key),("link",h),("link",v))]
    for i,im in enumerate(files[:2]):
         enlarged=im.resize((96,144),Image.Resampling.NEAREST)
         board.paste(enlarged,(x+i*106,30),enlarged)
    d.text((x+6,157),"Straight / Corner",fill="white")
    canvas=Image.new("RGBA",(112,124))
    room=ImageDraw.Draw(canvas)
    for row in range(0,124,32):
        for col in range(0,112,32):
            tone="#4a453c" if (row//32+col//32)%2 else "#4c473d"
            room.rectangle((col,row,col+31,row+31),fill=tone)
    pieces=[(hxy,files[2]),(vxy,files[3]),((0,0),files[1])]
    for (px,py),im in sorted(pieces,key=lambda part:part[0][1]):
         canvas.alpha_composite(im,(43+px,40+py))
    canvas.save(out/f"mount-study-{key}.png")
    preview=canvas.resize((224,248),Image.Resampling.NEAREST)
    board.paste(preview,(x,193))
    d.text((x,443),"2x alignment study",fill="white")
    native=canvas.resize((56,62),Image.Resampling.NEAREST)
    board.paste(native,(x+83,463))
    d.text((x,526),"Native display scale",fill="white")
    # Always show the bank of horizontal neighboring cross-sections close up.
    line=Image.open(out/f"oak-link-{h}.png")
    horizontal=Image.new("RGBA",(64,48))
    horizontal.alpha_composite(line,(0,0))
    horizontal.alpha_composite(line,(32,0))
    for y in range(line.height):
         assert horizontal.getpixel((31,y))==horizontal.getpixel((32,y))
    sliver=horizontal.crop((0,3,64,29)).resize((128,52),Image.Resampling.NEAREST)
    board.paste(sliver,(x+53,533),sliver)
board.save(out/"join-comparison.png",optimize=True)
board.save(root/"join-view.jpg",quality=89)
