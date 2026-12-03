from pathlib import Path
from PIL import Image
import hashlib,sys
src,dst=map(Path,sys.argv[1:3])
assert src.resolve()!=dst.resolve()
atlas=Image.open(Path(__file__).with_name("gate-patch-atlas.png")).convert("RGB")
assert atlas.size==(76,19)
assert hashlib.sha256(Path(__file__).with_name("gate-patch-atlas.png").read_bytes()).hexdigest()=="f6c9f902896e896d5cf1b33a278753e8856a43e931f8607e87e1546c9542c030"
hashes=["cd2a56c2a02cdcb657db1c75e977e69246056cb99507764ed0c4a6b844290a87","c9dcc0a52816e47938d1f36b940b84a6619f7754a11e3f0cb01812b7a9db936a","77e6e4c825dac9a6542b9fa0d97a52040803ff449728737fbe2ed659fd4c4caa","70472c6ad91ce35478d9fe83ef5320ea8363127123b72306f336608ab1365ceb"]
for i,s in enumerate(("spring","summer","autumn","winter")):
 p=src/("ground_"+s+".png")
 assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[i]
 im=Image.open(p).convert("RGB")
 assert im.size==(1440,1008)
 im.paste(atlas.crop((i*19,0,(i+1)*19,19)),(477,307))
 dst.mkdir(parents=True,exist_ok=True)
 im.save(dst/p.name,optimize=True)
