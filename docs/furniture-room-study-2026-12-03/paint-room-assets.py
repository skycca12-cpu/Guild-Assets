"""Grid-aligned fixed projection, surface palette and selective pixel finish."""
from pathlib import Path
from PIL import Image, ImageDraw

out=Path(__file__).resolve().parent/"gallery"
out.mkdir(exist_ok=True)
O="#241b1b"; S="#382823"; D="#594032"; B="#73503a"; M="#8d6445"
W="#aa7950"; L="#c18c5a"; H="#d5a776"; GL="#e5bd85"
R0="#48282f"; R1="#683640"; R2="#884956"; R3="#a6656b"; R4="#bf807c"
METAL="#d7ae68"
faces=("down","left","up","right")

def panel(p,points,color): p.polygon(points,fill=color)
def line(p,points,color): p.line(points,fill=color,width=1)
def filled(p,points,color,edge=O): p.polygon(points,fill=color,outline=edge)

def grain(draw,x0,x1,y0,y1,vertical):
    # Varied-length strand clusters follow the exposed board face. Pairs are
    # staggered across joins so the single darkest seam continues to read.
    if vertical:
        ranges=[(.15,.04,.28),(.29,.44,.84),(.56,.13,.49),(.69,.33,.68),(.81,.74,.94)]
    else:
        ranges=[(.16,.05,.28),(.34,.46,.87),(.54,.11,.44),(.74,.26,.67),(.83,.72,.95)]
    tones=(W,H,W,L,W)
    for (t,a,b), color in zip(ranges,tones):
        if vertical:
            x=x0+round((x1-x0)*t)
            y=y0+round((y1-y0)*a); end=y0+round((y1-y0)*b)
            line(draw,[(x,y),(x,end-1),(x+1,end)],color)
        else:
            y=y0+round((y1-y0)*t)
            x=x0+round((x1-x0)*a); end=x0+round((x1-x0)*b)
            line(draw,[(x,y),(end-1,y),(end,y+1)],color)

def table(direction):
    vertical=direction in ("left","right")
    size=(32,72) if vertical else (64,40)
    image=Image.new("RGBA",size); p=ImageDraw.Draw(image)
    a,b=(5,26) if vertical else (4,59)
    y0,y1,foot=(7,55,65) if vertical else (8,22,34)
    # Four tapered feet at support corners; nearest front feet cover the dark
    # far stretchers. Top has a 1px square-grid bevel and a 4px solid apron.
    for x in (a+4,b-5):
        far_y=foot-(12 if vertical else 7)
        filled(p,[(x-2,y0+10),(x+3,y0+10),(x+2,far_y),(x-2,far_y+1)],D)
        line(p,[(x-1,far_y-2),(x-1,far_y)],B)
    filled(p,[(a+5,foot-7),(b-5,foot-7),(b-5,foot-5),(a+5,foot-5)],D)
    for x in (a+3,b-4):
        filled(p,[(x-2,y1+2),(x+4,y1+2),(x+3,foot-1),(x+2,foot),
                  (x,foot),(x-2,foot-1)],B)
        panel(p,[(x-1,y1+4),(x+1,y1+4),(x+1,foot-2),(x,foot-1),(x-1,foot-2)],W)
        line(p,[(x+2,y1+7),(x+2,foot-2)],D)
    filled(p,[(a,y1-1),(b,y1-1),(b-1,y1+5),(a+1,y1+5)],B)
    line(p,[(a+2,y1+3),(b-2,y1+3)],D)
    line(p,[(a+4,y1+1),(b-4,y1+1)],L)
    for x in (a+5,b-6):
        p.point((x,y1+3),fill=METAL)
    filled(p,[(a,y0+2),(a+2,y0),(b-2,y0),(b,y0+2),(b,y1),(b-1,y1+1),
              (a+1,y1+1),(a,y1)],W)
    panel(p,[(a+2,y0+2),(b-2,y0+2),(b-1,y0+3),(b-1,y1-1),(a+1,y1-1),(a+1,y0+3)],"#b68659")
    if vertical:
        j=(a+b)//2
        line(p,[(j,y0+3),(j,y1-1)],B)
        line(p,[(j-1,y0+4),(j-1,y0+12)],H)
    else:
        for y in (y0+6,y0+10):
            line(p,[(a+2,y),(b-2,y)],M)
            line(p,[(a+3,y+1),(a+17,y+1)],H)
    grain(p,a+3,b-3,y0+3,y1-2,vertical)
    line(p,[(a+2,y0+2),(a+7,y0+1),(b-3,y0+1)],H)
    line(p,[(a+2,y1),(a+12,y1),(a+15,y1),(b-2,y1)],H)
    line(p,[(b,y0+4),(b,y1-1)],B)
    if direction in ("up","left"):
        line(p,[(a+3,y1+4),(a+11,y1+4)],M)
    return image

def legs(p,top,coords):
    for a,b,foot,far in coords:
        filled(p,[(a,top),(b,top),(b-1,foot-1),(b-2,foot),(a+1,foot),(a,foot-1)],D if far else B)
        line(p,[(a+1,top+3),(a+1,foot-2)],B if far else H)

def chair(direction):
    im=Image.new("RGBA",(32,36)); p=ImageDraw.Draw(im)
    if direction in ("up","down"):
        rear=direction=="up"
        legs(p,21,[(9,13,28,True),(19,23,28,True),(6,11,33,False),(21,26,33,False)])
        line(p,[(11,29),(20,29)],B)
        def backrest(top,low):
            filled(p,[(5,top+4),(6,top+2),(11,top+2),(14,top),(18,top),
                       (21,top+2),(25,top+2),(26,top+4),(25,low),(22,low),
                       (22,top+7),(10,top+7),(10,low),(7,low)],M)
            line(p,[(7,top+4),(11,top+4),(15,top+1),(18,top+1),(21,top+3),(24,top+3)],H)
            for x in (12,16,20):
                filled(p,[(x,top+6),(x+2,top+6),(x+2,low-2),(x,low-2)],W)
            line(p,[(9,low-2),(21,low-2)],B)
            line(p,[(7,top+5),(7,low-2)],H)
        if not rear: backrest(2,24)
        top=11 if rear else 18
        filled(p,[(6,top+1),(8,top),(23,top),(25,top+1),(26,top+6),(24,top+8),
                   (8,top+8),(6,top+7)],B)
        filled(p,[(8,top+1),(23,top+1),(24,top+4),(23,top+5),(9,top+5),(7,top+4)],R2,R0)
        line(p,[(9,top+2),(12,top+1),(19,top+1),(22,top+2)],R4)
        line(p,[(9,top+5),(22,top+5)],R1)
        p.point((9,top+5),fill=METAL); p.point((22,top+5),fill=METAL)
        if rear: backrest(13,29)
    else:
        left=direction=="left"
        # Seat front and its support are nearer the camera on the same grid;
        # sloping upright moves to the back side with the direction.
        legs(p,21,[(10,13,28,True),(18,22,28,True),(8,13,33,False),(21,26,33,False)])
        line(p,[(12,29),(20,29)],B)
        if left:
            posts=[(22,4),(26,3),(27,5),(25,23),(21,24),(22,15)]
            edge=[(23,5),(24,5),(24,16),(23,22)]
            rail=[(17,9),(23,7),(25,9),(24,12),(19,14),(16,14),(16,12)]
        else:
            posts=[(6,5),(7,3),(11,4),(11,15),(12,23),(8,24),(6,18)]
            edge=[(7,5),(8,5),(8,17),(9,22)]
            rail=[(7,9),(12,7),(17,10),(18,12),(17,14),(12,13),(8,12)]
        filled(p,posts,M)
        line(p,edge,H)
        filled(p,rail,W)
        filled(p,[(7,19),(11,17),(22,17),(26,20),(25,24),(23,26),(9,26),(7,23)],M)
        filled(p,[(9,19),(12,18),(22,18),(24,20),(23,23),(10,23),(8,22)],R2,R0)
        line(p,[(10,20),(13,19),(20,19),(22,20)],R4)
        line(p,[(10,24),(23,24)],R0)
        p.point((11 if left else 21,23),fill=METAL)
    return im

for facing in faces:
    for name,make in (("room-table",table),("room-chair",chair)):
        img=make(facing)
        assert img.mode=="RGBA" and img.getchannel("A").getextrema()==(0,255)
        img.save(out/f"{name}-{facing}.png",optimize=True)
