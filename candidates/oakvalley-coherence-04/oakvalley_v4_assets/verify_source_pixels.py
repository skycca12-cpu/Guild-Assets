"""Verify original crop provenance and exact native-to-HD export, not art approval."""
from pathlib import Path
from io import BytesIO
from collections import deque
import hashlib,json,zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'oakvalley_v4_assets'
sha=lambda b:hashlib.sha256(b).hexdigest()
assets=json.loads((OUT/'asset-registry.json').read_text())
receipt=json.loads((OUT/'source-receipt.json').read_text())
paths={sha(p.read_bytes()):p for p in sorted((ROOT/'project/local-only').glob('*.zip'))}
source={}
for key,row in receipt['sources'].items():
 with zipfile.ZipFile(paths[row['archiveSha256']])as z:raw=z.read(row['file'])
 assert sha(raw)==row['fileSha256']
 source[key]=Image.open(BytesIO(raw)).convert('RGBA')

def isolate(im,seed):
 seen={tuple(seed)};q=deque(seen);mask=Image.new('L',im.size)
 while q:
  x,y=q.popleft();mask.putpixel((x,y),im.getpixel((x,y))[3])
  for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
   if 0<=p[0]<im.width and 0<=p[1]<im.height and p not in seen and im.getpixel(p)[3]:seen.add(p);q.append(p)
 out=im.copy();out.putalpha(mask);return out

checks=[]
for a in assets:
 native=Image.open(OUT/'native-private'/(a['id']+'.png')).convert('RGBA')
 reconstruction=Image.new('RGBA',native.size)
 for p in a['sourceParts']:
  im=source[p['key']];r=p['rect'];box=(r['x'],r['y'],r['x']+r['w'],r['y']+r['h'])
  assert sha(im.crop(box).tobytes())==p['sourceCropRgbaSha256']
  if p['alphaComponentSeed']:im=isolate(im,p['alphaComponentSeed'])
  piece=im.crop(box)
  if p['logicalScale']!=1:
   assert p['pack']=='A02' and p['logicalScale']==.5
   piece=piece.resize((piece.width//2,piece.height//2),Image.Resampling.NEAREST)
  reconstruction.alpha_composite(piece,tuple(p['destinationLogical']))
 assert reconstruction.tobytes()==native.tobytes()
 export=Image.open(OUT/a['file']).convert('RGBA')
 expected=native.resize((native.width*2,native.height*2),Image.Resampling.NEAREST)
 assert export.size==expected.size and export.tobytes()==expected.tobytes()
 assert sha((OUT/a['file']).read_bytes())==a['sha256']
 assert export.getchannel('A').resize(native.size,Image.Resampling.NEAREST).tobytes()==native.getchannel('A').tobytes()
 checks.append({'id':a['id'],'sourceParts':len(a['sourceParts']),'sourceCropHashesMatch':True,
  'nativeReconstructionByteIdentical':True,'exactInteger2xExport':True,'nativeAlphaPreserved':True,
  'rgbRecolored':False,'sha256':a['sha256']})
report={'task':'WORLD-OAKVALLEY-COHERENCE-04','passed':True,'checks':checks,'sourceArchivesHashMatched':True,
 'scope':'Original PNG/crop/reconstruction/export bytes only. This is not runtime/visual/user/production approval.',
 'buildingAssemblies':5,'technicalShadows':5,'newOriginalArtCount':0,'visualReview':'contact_sheet_reviewed_candidate',
 'mapRuntimeReview':'unverified','userApproval':'unverified','privateImagesPublished':False}
(OUT/'source-pixel-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'passed':True,'buildingAssemblies':5,'technicalShadows':5,'sourceRgbChanged':False,'export':'exact 2x nearest'},ensure_ascii=False))
