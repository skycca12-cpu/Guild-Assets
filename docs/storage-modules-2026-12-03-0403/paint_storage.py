"""Author pixel clusters for an unassigned cabinet and optional top props."""

from pathlib import Path
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parent
out=root/"gallery"

O=(32,24,23,255); SH=(50,33,30,255); B=(72,45,37,255); D=(94,57,42,255)
M=(120,72,49,255); W=(142,87,55,255); L=(165,107,67,255)
G=(187,132,82,255); HI=(211,164,105,255); P=(228,187,130,255)
BR0=(93,65,37,255); BR1=(154,109,52,255); BR2=(207,155,76,255)
BR3=(243,206,129,255)
cloth=((36,44,45,255),(53,66,64,255),(72,87,80,255),(92,110,96,255),
       (115,133,114,255),(152,161,133,255),(191,191,152,255))

def poly(draw, points, color):
    draw.polygon(points,fill=color)

def stroke(draw, points, color):
    draw.line(points,fill=color,width=1)

def top_plane(draw, lowered):
    poly(draw,[(6,7),(10,3),(53,3),(58,6),(58,13),(55,15),(8,15),(5,13)],O)
    poly(draw,[(7,8),(11,4),(52,4),(56,7),(56,11),(9,11)],L if lowered else G)
    poly(draw,[(10,10),(14,8),(19,8),(21,7),(32,7),(37,8),(47,8),(49,9),(53,9),(54,11),(10,11)],
         G if lowered else HI)
    stroke(draw,[(10,7),(13,5),(26,5),(29,6),(42,6)],L)
    stroke(draw,[(11,9),(15,8),(21,8),(23,9),(30,9)],G if lowered else P)
    stroke(draw,[(34,6),(43,6),(45,7),(52,7)],HI)
    stroke(draw,[(51,8),(53,9),(54,10)],L)
    poly(draw,[(6,11),(9,12),(56,12),(57,10),(57,13),(54,14),(9,14),(6,13)],D)
    stroke(draw,[(9,12),(17,12),(19,12),(40,12),(42,12),(54,12)],W)
    stroke(draw,[(11,14),(48,14),(53,13)],SH)
    draw.point([(14,6),(49,5),(29,10),(34,10)],L)

def front(back=False):
    im=Image.new("RGBA",(64,40)); p=ImageDraw.Draw(im)
    poly(p,[(8,10),(55,10),(55,24),(53,25),(53,28),(48,28),(47,26),
            (17,26),(16,28),(10,28),(9,26),(7,25),(7,14)],O)
    poly(p,[(9,13),(53,13),(53,25),(11,25),(9,23)],W)
    poly(p,[(10,15),(12,14),(15,15),(15,24),(14,27),(11,27),(10,25)],L)
    poly(p,[(50,14),(53,14),(53,24),(51,26),(51,27),(48,27),(48,24),(50,23)],D)
    stroke(p,[(11,16),(11,22),(12,24)],G)
    stroke(p,[(51,15),(51,18),(50,20),(50,22)],W)
    if back:
        for left,right in ((15,24),(25,36),(37,49)):
            poly(p,[(left,14),(right,14),(right,24),(left,24)],D)
            stroke(p,[(left,16),(left,22),(left+1,23),(right-1,23)],B)
            stroke(p,[(left+1,15),(right-1,15),(right-1,22)],W)
        stroke(p,[(17,20),(20,19),(22,19)],M)
        stroke(p,[(29,18),(32,18),(34,20)],M)
        stroke(p,[(40,21),(45,21),(47,20)],M)
        for x in (17,28,39,47):
            p.point((x,16),SH)
    else:
        for row,(y,shade) in enumerate(((15,W),(20,M))):
            poly(p,[(15,y),(49,y),(49,y+3),(47,y+4),(16,y+4),(15,y+3)],SH)
            poly(p,[(16,y),(48,y),(48,y+2),(47,y+3),(17,y+3),(16,y+2)],shade)
            stroke(p,[(17,y),(23,y),(24,y+1),(30,y+1)],L)
            stroke(p,[(36,y+1),(42,y+1),(44,y),(47,y)],L if row==0 else W)
            stroke(p,[(17,y+3),(28,y+3),(30,y+3),(46,y+3)],D)
            # Each brass bail is pinned to a dark recess in the drawer face.
            stroke(p,[(24,y+1),(24,y+2),(27,y+2),(27,y+1)],BR0)
            stroke(p,[(24,y+1),(25,y+1)],BR3)
            p.point((27,y+1),BR2)
            stroke(p,[(36,y+1),(36,y+2),(39,y+2),(39,y+1)],BR0)
            stroke(p,[(36,y+1),(37,y+1)],BR2)
            p.point((39,y+1),BR1)
    stroke(p,[(16,25),(48,25)],SH)
    top_plane(p,back)
    return im

def side(left):
    im=Image.new("RGBA",(32,68)); p=ImageDraw.Draw(im)
    poly(p,[(8,11),(22,11),(26,14),(26,42),(24,43),(23,52),(21,53),
            (21,55),(18,55),(17,53),(12,53),(11,55),(8,55),(8,52),(6,51),(6,14)],O)
    poly(p,[(7,15),(10,12),(22,12),(25,15),(25,41),(22,43),(8,43),(7,42)],L)
    poly(p,[(8,15),(11,13),(14,13),(13,22),(12,23),(12,33),(11,34),(11,40),(8,41)],G)
    poly(p,[(20,14),(24,15),(24,40),(21,41),(20,36),(21,30),(20,26)],W)
    stroke(p,[(11,15),(11,21),(10,22),(10,31),(9,33),(9,40)],HI)
    stroke(p,[(15,14),(14,22),(14,34),(13,35),(13,40)],W)
    stroke(p,[(19,17),(19,22),(18,24),(18,36),(19,39)],G)
    stroke(p,[(23,16),(23,30),(22,34),(22,40)],G)
    p.point([(17,18),(16,20),(17,32),(12,36)],M)
    poly(p,[(8,42),(24,42),(23,44),(22,51),(21,53),(9,53),(7,51),(7,43)],D)
    poly(p,[(10,44),(21,44),(21,48),(20,50),(10,50),(9,48)],W)
    stroke(p,[(10,45),(11,44),(17,44),(19,45)],L)
    stroke(p,[(9,50),(13,51),(20,51)],SH)
    stroke(p,[(9,44),(9,50),(10,51),(10,53)],M)
    stroke(p,[(21,44),(22,45),(22,49),(21,52),(19,53)],B)
    # Pins and front lip are relocated with the object's facing.
    if left:
        stroke(p,[(8,42),(11,43),(20,43)],G)
        p.point([(10,46),(20,47)],BR1)
        stroke(p,[(7,15),(7,35),(8,38)],W)
    else:
        stroke(p,[(11,43),(22,43),(24,41)],G)
        p.point([(11,47),(21,46)],BR1)
        stroke(p,[(24,16),(24,34),(23,39)],M)
    return im

def runner(vertical, facing):
    im=Image.new("RGBA",(32,32)); p=ImageDraw.Draw(im)
    if not vertical:
        poly(p,[(4,11),(27,11),(29,13),(28,17),(26,19),(22,18),(8,18),(5,19),(3,17)],cloth[0])
        poly(p,[(5,12),(27,12),(28,13),(26,17),(8,17),(5,18),(4,15)],cloth[2])
        poly(p,[(8,12),(24,12),(25,13),(24,15),(8,15),(7,14)],cloth[3])
        stroke(p,[(5,13),(5,15),(6,16)],cloth[4])
        stroke(p,[(26,13),(26,15),(25,16)],cloth[5])
        stroke(p,[(8,17),(11,16),(14,16)],cloth[1])
        stroke(p,[(20,16),(23,17),(25,17)],cloth[1])
        stroke(p,[(5,17),(6,17)],cloth[6])
        stroke(p,[(26,17),(28,16)],cloth[4])
        p.point((8 if facing=='down' else 24,13),cloth[4])
    else:
        poly(p,[(11,4),(20,4),(21,6),(21,24),(19,27),(12,27),(10,25),(11,22)],cloth[0])
        poly(p,[(12,5),(19,5),(20,7),(20,24),(18,26),(12,26),(11,24),(12,21)],cloth[2])
        poly(p,[(13,8),(18,8),(19,11),(18,23),(13,24),(12,22)],cloth[3])
        stroke(p,[(12,7),(15,7),(18,6)],cloth[5])
        stroke(p,[(12,24),(14,25),(17,24),(19,24)],cloth[4])
        stroke(p,[(19 if facing=='right' else 13,11),(19 if facing=='right' else 13,19)],cloth[4])
    return im

def tray(narrow,facing):
    im=Image.new("RGBA",(32,32)); p=ImageDraw.Draw(im)
    if narrow:
        poly(p,[(12,7),(19,7),(22,10),(22,20),(20,23),(11,23),(9,21),(9,11)],O)
        poly(p,[(12,8),(19,8),(21,11),(21,19),(19,22),(12,22),(10,20),(10,11)],BR1)
        poly(p,[(13,10),(18,10),(19,12),(19,19),(18,20),(13,20),(12,19),(12,12)],B)
        stroke(p,[(11,12),(11,17),(12,19)],BR2)
        stroke(p,[(12,9),(16,9),(18,9),(20,11)],BR3)
        stroke(p,[(14,12),(16,11),(18,12)],W)
        stroke(p,[(14,19),(17,19)],BR0)
        p.point((20 if facing=='right' else 11,21),BR2)
    else:
        poly(p,[(7,12),(10,9),(21,9),(25,12),(25,16),(22,20),(9,20),(6,17),(6,14)],O)
        poly(p,[(8,12),(10,10),(21,10),(24,12),(24,16),(21,19),(9,19),(7,17),(7,14)],BR1)
        poly(p,[(10,12),(12,11),(20,11),(22,13),(22,16),(20,17),(10,17),(9,16),(9,14)],B)
        stroke(p,[(8,13),(10,11),(16,10),(20,10)],BR3)
        stroke(p,[(8,16),(10,18),(14,18),(16,19),(20,18),(24,15)],BR2)
        stroke(p,[(11,13),(13,12),(17,12),(19,13)],W)
        stroke(p,[(11,17),(14,17),(19,16)],BR0)
        p.point((22 if facing=='down' else 9,17),BR3)
    return im

if __name__=="__main__":
    for direction in ("down","left","up","right"):
        vertical=direction in ("left","right")
        panel=side(direction=="left") if vertical else front(direction=="up")
        panel.save(out/f"oak-dresser-{direction}.png")
        runner(vertical,direction).save(out/f"blank-runner-{direction}.png")
        tray(vertical,direction).save(out/f"brass-tray-{direction}.png")
