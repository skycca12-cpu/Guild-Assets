from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageDraw
import json

root=Path(__file__).resolve().parent
out=root/"gallery"
source=root/"dresser"
baseline=json.loads((source/"assets.json").read_text())["dresser"]
facing=("down","left","up","right")
readme={"status":"candidate", "independentReview":"pending","gameRuntime":"pending",
        "source":"docs/furniture-review/assets.json:dresser",
        "assumptions":"보관 가구 외형을 제작했다. 용도·배치·기능 바인딩은 Google 담당.",
        "directions":{},"figures":["modular-storage-comparison.png"]}
bg="#39404a"
sheet=Image.new("RGB",(1000,580),bg)
d=ImageDraw.Draw(sheet)
composed={}
design=("oak-dresser","blank-runner","brass-tray")

def sha(file):
    return sha256(file.read_bytes()).hexdigest()

def find(name,side,size):
    file=out/f"{name}-{side}.png"
    im=Image.open(file)
    assert im.mode=="RGBA" and im.size==size and im.getchannel("A").getextrema()==(0,255)
    assert set(im.getchannel("A").get_flattened_data())=={0,255}
    a,b,c,e=im.getbbox()
    assert 0<a<c<size[0] and 0<b<e<size[1]
    return im,dict(file=file.name,sha256=sha(file),size=list(size),bbox=[a,b,c,e])

def show(im,x,y,scale):
    im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST) if scale>1 else im
    sheet.paste(im,(x,y),im)

for i,side in enumerate(facing):
    base=baseline[side]
    old_file=source/base["file"]
    assert sha(old_file)==base["sha256"]
    old=Image.open(old_file).convert("RGBA")
    cabinet,cab_desc=find(design[0],side,tuple(base["pixelSize"]))
    textile,cl_desc=find(design[1],side,(32,32))
    platter,br_desc=find(design[2],side,(32,32))
    vert=side in ("left","right")
    cloth_pos=(16,27) if vert else (31,8)
    tray_pos=(16,18) if vert else (42,9)
    combined=cabinet.copy()
    combined.alpha_composite(textile,(cloth_pos[0]-16,cloth_pos[1]-16))
    combined.alpha_composite(platter,(tray_pos[0]-16,tray_pos[1]-17))
    for point in (cloth_pos,tray_pos):
        assert cabinet.getpixel(point)[3]==255
    composed[side]=combined
    x=i*248+8
    d.text((x,8),side.upper(),fill="white")
    show(old,x+18,27,2)
    show(cabinet,x+148,27,2)
    d.text((x+16,171),"Original",fill="white")
    d.text((x+146,171),"Proposed",fill="white")
    show(combined,x+21,205,3)
    d.text((x+22,418),"Top-zone composition (3x)",fill="white")
    view_size=tuple(map(int,base["logicalDrawSize"]))
    show(old.resize(view_size,Image.Resampling.NEAREST),x+20,474,1)
    show(cabinet.resize(view_size,Image.Resampling.NEAREST),x+88,474,1)
    show(combined.resize(view_size,Image.Resampling.NEAREST),x+159,474,1)
    d.text((x+20,450),"Same logical size",fill="white")
    combined.save(out/f"surface-test-{side}.png")
    readme["directions"][side]={"cabinet":{**cab_desc,"tileFootprint":base["tileFootprint"],
       "logicalDrawSize":base["logicalDrawSize"],"floorPivot2x":base["floorPivot2x"],
       "drawOffsetLogical":base["drawOffsetLogical"],"originalSHA256":base["sha256"]},
       "textile":{**cl_desc,"propPivot2x":[16,16],"cabinetAnchor2x":cloth_pos},
       "tray":{**br_desc,"propPivot2x":[16,17],"cabinetAnchor2x":tray_pos},
       "composition":f"surface-test-{side}.png"}
# The four views must be different actual authored files.
for name in design:
    assert len({sha(out/f"{name}-{side}.png") for side in facing})==4,name
sheet.save(out/"modular-storage-comparison.png",optimize=True)
(out/"storage-candidate.json").write_text(json.dumps(readme,indent=2,ensure_ascii=False)+"\n")
sheet.resize((950,551),Image.Resampling.NEAREST).save(root/"first-qc.jpg",quality=89)
