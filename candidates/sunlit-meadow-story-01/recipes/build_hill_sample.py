"""Original-source 12x8 logical-tile cliff/stair connection study.

Native32 pixels are composed unchanged. The native384x256 study is rendered
at the stipulated logical192x128. Review-only magnification is nearest-neighbor.
"""
from pathlib import Path
import os,json,hashlib
from PIL import Image,ImageChops

ROOT=Path(os.environ.get('GUILD_MEADOW_WORKSPACE',Path(__file__).resolve().parents[2])).resolve()
OUT=ROOT/'meadow_assets/terrain-study';OUT.mkdir(parents=True,exist_ok=True)
A03=ROOT/'sources/A03/TopDownEnvironments/Tileset.png'
A01=ROOT/'sources/A01/Texture/TX Struct.png'
blue=Image.open(A03).convert('RGBA');stairs=Image.open(A01).convert('RGBA')
EXPECTED={A03:'380e9a4c4ac58193b9f275d52f7050b6cd18e390927de3a9c2db49ff86e9bb52',
          A01:'ef29e2c13d1dc77e2431ee38a9c9a118b420352d3b27c7ac28adbc3224cdb5a8'}
for path,sha in EXPECTED.items():
 if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError(f'Original source SHA mismatch: {path.name}')
rects={
 'grass':(64,32,32,32),
 'grass_on_stone_nw':(128,544,32,32),
 'grass_on_stone_n':(64,608,32,32),
 'grass_on_stone_ne':(160,544,32,32),
 'grass_on_stone_w':(96,576,32,32),
 'grass_on_stone_e':(32,576,32,32),
 'grass_on_stone_sw':(128,576,32,32),
 'grass_on_stone_s':(64,544,32,32),
 'grass_on_stone_se':(160,576,32,32),
 'rock_mask_nw':(224,1120,32,32),
 'rock_mask_n':(192,1152,32,32),
 'rock_mask_ne':(256,1120,32,32),
 'rock_mask_w':(160,1184,32,32),
 'rock_mask_e':(320,1184,32,32),
 'rock_center':(224,1184,32,32),
 'cliff_face_sw':(160,1216,32,32),
 'cliff_face_s':(192,1216,32,32),
 'cliff_face_se':(320,1216,32,32),
 'stairs_s':(32,32,64,96),
 'stairs_s_isolated':(32,32,64,96),
}

def get(key):
 x,y,w,h=rects[key];im=stairs if key.startswith('stairs_s') else blue
 p=im.crop((x,y,x+w,y+h))
 if key=='stairs_s_isolated':
  for py in range(p.height):
   for px in range(p.width):
    r,g,b,a=p.getpixel((px,py))
    if (r,g,b)==(114,117,27):p.putpixel((px,py),(r,g,b,0))
 return p

canvas=Image.new('RGBA',(384,256));parts=[]
def put(key,tx,ty,mask=None):
 p=get(key)
 if mask:
  p.putalpha(ImageChops.multiply(p.getchannel('A'),get(mask).getchannel('A')))
 canvas.alpha_composite(p,(tx*32,ty*32));parts.append({'key':key,'destinationNative':[tx*32,ty*32],'alphaMaskKey':mask})

for y in range(8):
 for x in range(12):put('grass',x,y)
# 8x4 surface at (2,1), plus one native32/logical16 rock face to the south.
for y in range(1,5):
 for x in range(2,10):
  direction=('n' if y==1 else 's' if y==4 else '')+('w' if x==2 else 'e' if x==9 else '')
  key='grass_on_stone_'+direction if direction else 'grass'
  mask='rock_mask_'+direction if direction in ['nw','n','ne','w','e'] else None
  if y==4 and x==2:mask='rock_mask_w'
  if y==4 and x==9:mask='rock_mask_e'
  put(key,x,y,mask)
for x in range(2,10):
 put('cliff_face_sw' if x==2 else 'cliff_face_se' if x==9 else 'cliff_face_s',x,5)
# A 2-tile-wide, 3-tile-long staircase is cut into the plateau, not laid onto
# the wall at an unrelated elevation. Its bottom is exactly at the face foot.
put('stairs_s_isolated',6,3)
canvas.save(OUT/'hill-sample-native.png')
logical=canvas.resize((192,128),Image.Resampling.NEAREST);logical.save(OUT/'hill-sample-logical.png')
logical.resize((1152,768),Image.Resampling.NEAREST).save(OUT/'hill-sample-review.png')

registry={}
for key,rect in rects.items():
 im=get(key);im.save(OUT/(key+'.png'))
 p=A01 if key.startswith('stairs_s') else A03
 registry[key]={'pack':'A01' if key.startswith('stairs_s') else 'A03','file':'Texture/TX Struct.png' if key.startswith('stairs_s') else 'TopDownEnvironments/Tileset.png',
  'archiveSha256':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde' if key.startswith('stairs_s') else 'd9c829c02df3096bdc876e9865d5e95f79593c25b642de47aa869dcf844c5a5f',
  'rect':{'x':rect[0],'y':rect[1],'w':rect[2],'h':rect[3]},'fileSha256':hashlib.sha256(p.read_bytes()).hexdigest(),
  'cropPixelSha256':hashlib.sha256(im.tobytes()).hexdigest(),'nativeTilePx':32,'logicalTilePx':16,
  'logicalSize':{'w':rect[2]/2,'h':rect[3]/2},'licenseStatus':'local_allowed','approvalStatus':'unverified'}
contract={'studyId':'sunlit_meadow_hill_connection','widthTiles':12,'heightTiles':8,'logicalTilePx':16,'nativeTilePx':32,
 'sourceParts':registry,'placements':parts,'heightContract':{
  'worldHeightUnit':'one visible south-face row = 16 logical px','plateauHeight':1,'groundHeight':0,
  'plateauCells':{'x':2,'y':1,'width':8,'height':4},'southFaceCells':{'x':2,'y':5,'width':8,'height':1},
  'stairs':{'x':6,'y':3,'width':2,'height':3,'northLanding':{'x':6,'y':2,'width':2},'southLanding':{'x':6,'y':6,'width':2},'direction':'north up / south down',
   'heightTransition':{'north':1,'south':0,'gridEdge':{'highCells':[[6,5],[7,5]],'lowCells':[[6,6],[7,6]]},'note':'The stair bottom face row is the high landing side of the discrete transition; the following south row is low. Root runtime owns final exact graph binding.'}},
  'blocked':'All west/east/north plateau boundary crossings and all south-face cells except stair corridor. Treat source face as obstacle; do not only inspect bitmap alpha.',
  'rendering':'Terrain and stairs in ground pass. The screen coordinate already includes vertical terrain art; do not add another z*8 sprite displacement.'},
 'visualReview':'inspected_original_source_join','functionalPlayStatus':'unverified','userApprovalStatus':'unverified',
 'knownLimitations':['A03 rock border and A01 stair stone keep their distinct original palettes; no recoloring applied.','This study is a small straight plateau; curved/concave cliff joins require their own local original-source check.']}
(OUT/'hill-source-contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf-8')

# Isolate only the explicitly identified, fully opaque flat background color.
# RGB bytes are preserved for every pixel, including the now-transparent ones.
isolated=get('stairs_s_isolated');raw=get('stairs_s');isolated.save(OUT/'stairs-meadow-isolated.png')
changed=[]
for y in range(raw.height):
 for x in range(raw.width):
  before=raw.getpixel((x,y));after=isolated.getpixel((x,y))
  assert before[:3]==after[:3], 'RGB pixels must remain identical.'
  if before[3]!=after[3]:
   assert before==(114,117,27,255) and after==(114,117,27,0)
   changed.append((x,y))
tileout=OUT/'tiles';tileout.mkdir(exist_ok=True)
cutouts={}
for direction in ['nw','n','ne','w','e','sw','s','se']:
 key='grass_on_stone_'+direction
 mask={'sw':'rock_mask_w','s':'rock_center','se':'rock_mask_e'}.get(direction,'rock_mask_'+direction)
 im=get(key);im.putalpha(ImageChops.multiply(im.getchannel('A'),get(mask).getchannel('A')))
 im.save(tileout/(key+'.png'))
 cutouts[key]={'file':'tiles/'+key+'.png','sourceKey':key,'alphaMaskSourceKey':mask,
               'operation':'multiply_original_alpha_only; original_RGB_unchanged',
               'sha256':hashlib.sha256((tileout/(key+'.png')).read_bytes()).hexdigest(),
               'nativeSize':{'w':32,'h':32},'logicalSize':{'w':16,'h':16}}
provenance={'stairs':{'file':'stairs-meadow-isolated.png','sourceKey':'stairs_s','source':registry['stairs_s'],
   'operation':'Exact flat background color RGB #72751b alpha isolation. This is background removal, not recoloring.',
   'removedOpaqueBackgroundPixels':len(changed),'rgbChangedPixels':0,'nonKeyAlphaChangedPixels':0,
   'nativeSize':{'w':64,'h':96},'logicalSize':{'w':32,'h':48},
   'sha256':hashlib.sha256((OUT/'stairs-meadow-isolated.png').read_bytes()).hexdigest(),
   'note':'Other original edge/shadow colors remain intact. No flood filling, erosion, interpolation or geometry drawing.'},
   'grassOnStoneCutouts':cutouts,'licenseStatus':'local_allowed','distribution':'private_only',
   'approvalStatus':'unverified','functionalPlayStatus':'unverified'}
(OUT/'cutout-provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
print('Created 12x8 tile original-source hill sample and source contract.')
