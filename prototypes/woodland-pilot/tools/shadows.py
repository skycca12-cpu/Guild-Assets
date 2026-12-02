from pathlib import Path
from PIL import Image,ImageDraw
import json

root=Path(__file__).resolve().parents[1]
out=root/"tiles"
config={
 "shadow-tree":(50,15,[
  ([(2,9),(6,6),(15,4),(25,3),(32,4),(39,5),(47,9),(47,11),(41,13),(32,14),(16,14),(8,13)],33),
  ([(2,9),(10,7),(20,5),(29,5),(34,7),(37,10),(30,12),(18,13),(10,12)],54),
  ([(3,10),(9,8),(15,8),(18,10),(16,12),(8,12)],86)]),
 "shadow-low":(30,10,[
  ([(1,5),(6,3),(17,3),(26,4),(29,6),(27,8),(19,9),(8,9),(2,7)],38),
  ([(3,6),(9,5),(16,5),(22,6),(20,8),(9,8),(4,7)],70)]),
}
metadata={}
for name,(w,h,planes) in config.items():
 im=Image.new("RGBA",(w*2,h*2)); d=ImageDraw.Draw(im)
 for positions,alpha in planes:d.polygon([(x*2,min(y*2,h*2-1)) for x,y in positions],fill=(46,45,34,alpha))
 f=out/(name+".png");im.save(f,optimize=True)
 metadata[name]={"file":"tiles/"+f.name,"logicalSize":[w,h],"offsetFromFoot":[-9,-8] if name.endswith("tree") else [-9,-5],
                 "light":"upper-left; shadows extend right on the floor plane"}
p=root/"forest-map.json"; result=json.loads(p.read_bytes())
result["shadowLayers"]=metadata
result["shadowBindings"]={
  **dict.fromkeys(("oak-crown","pine-spire","birch-light"),"shadow-tree"),
  **dict.fromkeys(("oak-stump","pine-stump","birch-stump","old-stump","berry-ripe","berry-picked",
                  "rock-1","rock-2","rock-3","weathered-stele","low-wall-ruin"),"shadow-low"),
}
p.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n")
