"""Choose visible state locations without changing depth order."""
from pathlib import Path
import json
from PIL import Image,ImageChops

p=Path(__file__).resolve().parents[1]
j=p/"forest-map.json";source=json.loads(j.read_bytes())
stage=source["placements"];spec=source["spriteSpecs"]
masks={k:Image.open(p/v["file"]).getchannel("A") for k,v in spec.items()}
changes={}
def pos(at,key):
    px,py=spec[key]["footOriginSourcePx"]
    return at["foot"][0]*2-px,at["foot"][1]*2-py
def score(sample,new):
    sourceMask=masks[new]; x,y=pos(sample,new)
    visible=Image.new("L",sourceMask.size,0)
    for row in stage:
        if row["sortY"]<=sample["sortY"]:continue
        current=changes.get(row["id"],row["sprite"])
        other=masks[current]; ox,oy=pos(row,current)
        if ox>=x+sourceMask.width or oy>=y+sourceMask.height or ox+other.width<=x or oy+other.height<=y:
            continue
        othermask=Image.new("L",sourceMask.size,0);othermask.paste(other,(ox-x,oy-y))
        visible=ImageChops.lighter(visible,othermask)
    hidden=ImageChops.multiply(visible,sourceMask).histogram()[-1]
    return 1-hidden/sourceMask.histogram()[-1]
comparisons=[("oak-crown","oak-stump"),("pine-spire","pine-stump"),("birch-light","birch-stump"),
 ("berry-ripe","berry-picked"),("herb-ready","herb-removed")]
for before,after in comparisons:
    found=[row for row in stage if row["sprite"]==before]
    chosen=max(found,key=lambda row:(score(row,after),-abs(row["foot"][0]-165)-.8*abs(row["foot"][1]-135)))
    visible=score(chosen,after);assert visible>=.95,(before,visible)
    changes[chosen["id"]]=after
    print(before,chosen["foot"],visible)
source["harvestFixture"]=changes
source["harvestVisibility"]={"testedComparison":"character-free alpha overlap of Y-sorted prop masks; actual camera render saved separately",
                              "minimumUnoccludedFraction":.95}
j.write_text(json.dumps(source,ensure_ascii=False,separators=(",",":"))+"\n")
