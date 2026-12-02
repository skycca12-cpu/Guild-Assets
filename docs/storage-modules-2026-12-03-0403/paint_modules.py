"""Paint interchangeable oak storage modules using the same art scale and palette."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
import json
from hashlib import sha256
from paint_storage import O, SH, B, D, M, W, L, G, HI, P, BR0, BR2, BR3, poly, stroke

root=Path(__file__).resolve().parent
out=root/"modules"
facings=("down","left","up","right")
size=(32,48)
top_y=13

def drawer(p,y,left=3,right=28):
    poly(p,[(left,y),(right,y),(right,y+3),(right-1,y+4),(left,y+4)],SH)
    poly(p,[(left+1,y),(right-1,y),(right-1,y+2),(right-2,y+3),(left+1,y+3)],W)
    stroke(p,[(left+2,y),(left+5,y),(left+7,y+1),(right-3,y+1)],L)
    stroke(p,[(14,y+1),(14,y+2),(18,y+2),(18,y+1)],BR0)
    stroke(p,[(14,y+1),(16,y+1)],BR3)
    p.point((18,y+1),BR2)

def inline_panel(back):
    im=Image.new("RGBA",size); p=ImageDraw.Draw(im)
    # The two outer columns of the cross-section carry exactly the same layers.
    p.rectangle((0,5,31,10),fill=G if back else HI)
    p.rectangle((0,11,31,12),fill=L); p.line((0,13,31,13),fill=D)
    p.rectangle((0,14,31,23),fill=W if not back else M)
    p.rectangle((0,24,31,25),fill=B); p.line((0,26,31,26),fill=O)
    stroke(p,[(2,7),(6,7),(8,6),(13,6),(17,7),(22,7),(27,8),(29,8)],G if not back else L)
    stroke(p,[(4,9),(10,9),(15,9),(17,10),(21,10)],G if not back else L)
    stroke(p,[(11,6),(15,6),(20,6)],P)
    if back:
        poly(p,[(4,15),(27,15),(27,23),(4,23)],D)
        for x in (11,20):
            stroke(p,[(x,16),(x,22)],B)
            p.point((x+1,17),W)
    else:
        drawer(p,16)
    return im

def length_panel(left):
    im=Image.new("RGBA",size); p=ImageDraw.Draw(im)
    p.rectangle((8,4,23,36),fill=G)
    p.line((7,4,7,37),fill=O)
    p.line((24,4,24,37),fill=O)
    p.line((8,4,8,36),fill=L if left else HI)
    p.line((23,4,23,36),fill=HI if left else L)
    poly(p,[(9,6),(11,8),(11,24),(10,26),(10,35),(9,35)],L)
    poly(p,[(15,4),(18,9),(18,18),(17,21),(18,30),(18,36),(15,36),
            (14,27),(15,19),(14,14)],HI)
    stroke(p,[(21,6),(20,8),(20,18),(21,23),(20,32)],L)
    poly(p,[(7,36),(24,36),(24,43),(22,46),(9,46),(7,44)],O)
    poly(p,[(8,36),(24,36),(23,40),(22,43),(9,43),(8,42)],D)
    p.line((9,37,22,37),fill=W)
    p.line((10,42,20,42),fill=B)
    # Rear edge and visible endcap shift with the actual face direction.
    hx=10 if left else 21
    stroke(p,[(hx,40),(hx,42)],BR2)
    p.point((hx+1 if left else hx-1,41),BR3)
    return im

# Orientation is a pair of local openings on the room grid. N/S uses the
# depth-projected top and E/W uses the same y=5..26 cross-section as the straight module.
CORNERS={
    "down": {"port":["north","east"],"top":[(8,0),(24,0),(24,5),(31,5),(31,12),(8,12)],
             "body":[(7,12),(31,12),(31,26),(9,26),(7,24)],"lit":[(10,2),(10,8),(15,9),(28,9)]},
    "left": {"port":["north","west"],"top":[(8,0),(24,0),(24,12),(0,12),(0,5),(8,5)],
             "body":[(0,12),(24,12),(24,24),(22,26),(0,26)],"lit":[(21,2),(21,6),(18,8),(3,8)]},
    "up": {"port":["south","west"],"top":[(0,5),(24,5),(24,36),(8,36),(8,12),(0,12)],
           "body":[(0,12),(8,12),(8,36),(7,36),(7,26),(0,26)],
           "lit":[(3,7),(17,7),(20,11),(20,27),(19,31)]},
    "right": {"port":["south","east"],"top":[(8,5),(31,5),(31,12),(24,12),(24,36),(8,36)],
              "body":[(24,12),(31,12),(31,26),(25,26),(25,36),(24,36)],
              "lit":[(29,7),(17,7),(12,10),(11,19),(11,31)]},
}
def corner(facing):
    rule=CORNERS[facing]
    hinge=Image.new("RGBA",size); p=ImageDraw.Draw(hinge)
    poly(p,rule["body"],W)
    stroke(p,rule["body"]+[rule["body"][0]],O)
    poly(p,rule["top"],G)
    stroke(p,rule["top"]+[rule["top"][0]],D)
    stroke(p,rule["lit"],HI)
    stroke(p,[(12,7),(16,7),(17,8),(19,8)],L)
    stroke(p,[(11,11),(17,10),(20,10)],P)
    line=inline_panel(facing in ("up","left"))
    edge=31 if "east" in rule["port"] else 0
    other=0 if edge==31 else 31
    # Match the unlit face at the cut even when a curved corner is adjacent.
    for y in range(5,27):
        hinge.putpixel((edge,y),line.getpixel((other,y)))
    if "south" in rule["port"]:
        stroke(p,[(9,32),(13,33),(17,33),(22,32)],L)
        next_tile=length_panel(False)
        for x in range(7,25):
            hinge.putpixel((x,36),next_tile.getpixel((x,4)))
    elif facing == "left":
        poly(p,[(3,15),(22,15),(22,23),(3,23)],D)
        stroke(p,[(9,16),(9,22)],B)
        stroke(p,[(16,16),(16,22)],B)
        p.point([(10,17),(17,17)],W)
    else:
        drawer(p,17,10,23)
    return hinge

def sha(p):
    return sha256(p.read_bytes()).hexdigest()

assets={}
for direction in facings:
    links=(inline_panel(direction=="up") if direction in ("up","down") else length_panel(direction=="left"))
    turn=corner(direction)
    for design,im in (("oak-link",links),("oak-corner",turn)):
        file=out/f"{design}-{direction}.png"
        im.save(file)
        assert im.getextrema()[3]==(0,255)
        if design=="oak-corner":
            openings=CORNERS[direction]["port"]
        else:
            openings=["east","west"] if direction in ("down","up") else ["north","south"]
        assets[file.stem]={"file":file.name,"sha256":sha(file),"tileFootprint":[1,1],
            "canvas2x":list(size),"logicalDrawSize":[16,24],"floorPivot2x":[16,30],
            "openGridEdges":openings,"anchorOverTop2x":[16,9] if openings==["east","west"] else [16,16],
            "designStatus":"placement-study"}
for direction in ("down","up"):
    file=out/f"oak-link-{direction}.png"
    panel=Image.open(file)
    assert all(panel.getpixel((0,y))==panel.getpixel((31,y)) for y in range(size[1]))
doc={"assets":assets,"step2x":[32,32],"horizontalIdenticalJoinEdge":True,
     "cornerVerticalJoin":"test candidate only; check occlusion and corner geometry at game integration",
     "gameRuntime":"unverified", "independentReview":"pending",
     "lighting":"top and edge high tones use the drawer candidate oak ramp"}
(out/"modules.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
