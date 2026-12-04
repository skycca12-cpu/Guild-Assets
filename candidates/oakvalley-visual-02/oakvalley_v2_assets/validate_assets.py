"""Check exact private source rectangles and native PNG composition evidence."""
from pathlib import Path
from PIL import Image
import hashlib, io, json, os, zipfile

ROOT=Path(os.environ.get('OAKVALLEY_V2_WORKSPACE',Path(__file__).resolve().parents[1])).resolve()
OUT=ROOT/'oakvalley_v2_assets'
def sha(b):return hashlib.sha256(b).hexdigest()
archives={sha(p.read_bytes()):p for p in (ROOT/'project/local-only').glob('*.zip')}
registry=json.loads((OUT/'asset-registry.json').read_text())
cache={};results=[]
for a in registry['assets']:
 png=Image.open(OUT/a['file']).convert('RGBA'); rebuilt=Image.new('RGBA',png.size);checks=[]
 colors=set()
 for p in a['sourceParts']:
  key=(p['archiveSha256'],p['file'])
  if key not in cache:
   with zipfile.ZipFile(archives[key[0]])as z:data=z.read(key[1])
   cache[key]=(Image.open(io.BytesIO(data)).convert('RGBA'),sha(data))
  im,digest=cache[key];r=p['rect'];box=(r['x'],r['y'],r['x']+r['w'],r['y']+r['h'])
  assert 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height
  q=im.crop(box);checks.append(digest==p['fileSha256'] and sha(q.tobytes())==p['cropPixelSha256'])
  colors.update(c for c in q.get_flattened_data() if c[3])
  rebuilt.paste(q,tuple(p['destination']),q.getchannel('A').point(lambda a:255 if a else 0))
 # Direct crops keep invisible RGB; compare visible values and exact alpha.
 equal_alpha=png.getchannel('A').tobytes()==rebuilt.getchannel('A').tobytes()
 visible_equal=all(x==y for x,y in zip(png.get_flattened_data(),rebuilt.get_flattened_data()) if x[3] or y[3])
 source_color_preserved=all(c in colors for c in png.get_flattened_data() if c[3])
 correct_scale=(a['logicalSize']['w']*a['pixelScale']['nativeTilePx']/16==png.width and a['logicalSize']['h']*a['pixelScale']['nativeTilePx']/16==png.height)
 correct_hash=sha((OUT/a['file']).read_bytes())==a['source']['hash']==a['sha256']
 passed=all(checks)and equal_alpha and visible_equal and source_color_preserved and correct_scale and correct_hash
 results.append({'id':a['id'],'passed':passed,'sourcePartChecks':len(checks),'sourceCropHashesMatch':all(checks),'alphaReconstructionExact':equal_alpha,'visibleRGBAReconstructionExact':visible_equal,'visibleColorsAllFromOriginalSource':source_color_preserved,'nativeLogicalScaleExact':correct_scale,'pngHashMatches':correct_hash,'visualInspection':'contact sheet reviewed; map composition still requires review','runtime':'unverified','userApproval':'unapproved'})
report={'scope':'Source bytes, rectangles, native scale and visible original colors only. Not gameplay/user approval.','assetCount':len(results),'passed':all(x['passed']for x in results),'assets':results}
(OUT/'source-pixel-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({'assets':len(results),'passed':report['passed'],'failed':[x['id']for x in results if not x['passed']]},ensure_ascii=False))
if not report['passed']:raise SystemExit(1)
