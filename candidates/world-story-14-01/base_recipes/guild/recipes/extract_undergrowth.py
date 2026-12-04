from PIL import Image,ImageDraw
from pathlib import Path
import json,hashlib
from source_inputs import workspace_root, prepare_sources
WORKSPACE=workspace_root(__file__)
R=prepare_sources(WORKSPACE, packs=('A02', 'A04'));O=WORKSPACE/'candidate/building-assets'
O.mkdir(exist_ok=True,parents=True)
paths={'A02':R/'A02/Textures/TX Village Props.png','A04':R/'A04/Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png'}
ims={k:Image.open(v).convert('RGBA') for k,v in paths.items()}
sha={'A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59','A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b'}
items=[]
def p(id,name,pack,box,scale,anchor,note):
 im=ims[pack].crop(box);im.save(O/(id+'.png'));w,h=im.size
 items.append({'id':id,'name':name,'file':id+'.png','version':1,'category':'nature','logicalSize':{'w':w*scale,'h':h*scale},'originalSize':{'w':w,'h':h},'pivot':{'x':anchor[0]*scale,'y':anchor[1]*scale},'collisionByDirection':{'S':[]},'supportedDirections':['S'],'allowFlipX':True,'renderPass':'ySort','height':h*scale,'layerGroup':'foliage_props','functionType':'decor','elevationPolicy':{'blocksMovement':False},'licenseStatus':'local_allowed','approvalStatus':'unverified','status':'candidate','implementationStatus':'pending','source':{'pack':pack,'file':paths[pack].relative_to(R/pack).as_posix(),'rect':{'x':box[0],'y':box[1],'w':w,'h':h},'archiveSha256':sha[pack]},'sha256':hashlib.sha256((O/(id+'.png')).read_bytes()).hexdigest(),'note':note})
p('estate_fallen_log_a02','쓰러진 오래된 나무','A02',(160,392,256,416),.5,(48,21),'Native32 to logical16. Can be a small ground obstacle; this asset definition is decor only until clearable behavior is connected.')
p('estate_tall_grass_a02','키 큰 들풀','A02',(384,512,416,544),.5,(16,30),'Native32 to logical16. Place irregularly in clusters, not repeated field rows.')
p('estate_forest_bramble_a02','숲 가장자리 덤불','A02',(352,568,416,608),.5,(32,38),'Native32 to logical16. Sprite has a clipped flat bottom inherited from the platformer sheet; place only overlapped into forest edge, not freestanding in open lawn.')
p('estate_broadleaf_a04','넓은 잎 들풀','A04',(80,144,112,176),1,(16,27),'Native16 unchanged. Brighter than Cainos; use sparingly as moist well-side undergrowth.')
p('estate_fern_a04','고사리형 들풀','A04',(96,176,112,192),1,(8,14),'Native16 unchanged. Source plant, not painted or recolored. Keep behind smaller Cainos tufts at visual edges.')
p('estate_wildflower_a04','보랏빛 들꽃','A04',(192,160,208,192),1,(8,30),'Native16 unchanged. Accent only; 2–4 instances near the well/forest pocket, no cultivated rows.')
p('estate_mushroom_a04','작은 숲 버섯','A04',(48,336,64,352),1,(8,13),'Native16 unchanged. Discovery detail near log/tree; no quest or reward implied.')
(O/'undergrowth-assets.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
canvas=Image.new('RGBA',(576,142),'#7a7b26');d=ImageDraw.Draw(canvas)
x=16
for n,it in enumerate(items):
 im=Image.open(O/it['file']).convert('RGBA');s=it['logicalSize'];im=im.resize((int(s['w'])*2,int(s['h'])*2),Image.Resampling.NEAREST)
 canvas.alpha_composite(im,(x,72-im.height))
 d.text((x,83),str(n+1)+' '+it['source']['pack'],fill='#fff2ce')
 x+=im.width+22
canvas.save(R/'undergrowth-preview.png')
print([(it['id'],it['logicalSize']) for it in items])
