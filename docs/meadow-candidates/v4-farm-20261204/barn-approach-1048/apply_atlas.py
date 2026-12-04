from pathlib import Path
from PIL import Image
import hashlib, sys
src,out=map(Path,sys.argv[1:3]); out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
atlas_path=Path(__file__).with_name('barn-approach-atlas.png')
assert sha(atlas_path)=='fe09cfa877efe50bfd1883600b3354df6e30ee0546317733e4350e7303636196'
atlas=Image.open(atlas_path).convert('RGBA'); assert atlas.size==(55,136)
expected=['f3a4e4c3e369054ec428c05e62196c5c12fd420cc4c1762e7ca288efe44b0fab','028f9cf988f463eefdc000947b32ece9479cbb394af2a83739464a5efbeace08','6e7f03583ed0327ece0f9f960e410a8cac4391c7e55e087c53e236043532dcc5','731b1dcc2a9f36277e7a7251b8c0358a32484ff63685a226b9759ab012a0eaac']
for i,s in enumerate(['spring','summer','autumn','winter']):
    p=src/f'ground_{s}.png'; assert sha(p)==expected[i],p
    im=Image.open(p).convert('RGBA'); assert im.size==(1440,1008)
    patch=atlas.crop((0,i*34,55,(i+1)*34)); im.paste(patch,(382,234),patch.getchannel('A')); im.save(out/p.name)
