from PIL import Image
from pathlib import Path
from collections import deque
import json,hashlib
from source_inputs import workspace_root, prepare_sources
WORKSPACE=workspace_root(__file__)
ROOT=prepare_sources(WORKSPACE)
OUT=WORKSPACE/'candidate/building-assets';OUT.mkdir(exist_ok=True,parents=True)
A04=ROOT/'A04/Pixel Crawler - Free Pack/Environment/Structures/Buildings'
imgs={k:Image.open(A04/(k+'.png')).convert('RGBA') for k in ['Roofs','Walls','Props']}
imgs['village']=Image.open(ROOT/'A02/Textures/TX Village Props.png').convert('RGBA')
items=[]
sha={'A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b','A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59'}
def component(im,seed):
 mask=Image.new('L',im.size,0);q=deque([seed]);seen={seed}
 while q:
  x,y=q.popleft();mask.putpixel((x,y),255)
  for a,b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
   if 0<=a<im.width and 0<=b<im.height and (a,b) not in seen and im.getpixel((a,b))[3]>0:
    seen.add((a,b));q.append((a,b))
 out=im.copy();out.putalpha(mask);return out
roof=component(imgs['Roofs'],(64,10))
print('roof bbox',roof.getbbox())
roof=roof.crop((0,0,128,96))
hall=Image.new('RGBA',(192,162))
parts=[]
def paste(kind,box,x,y,label,im=None):
 src=im if im is not None else imgs[kind]
 piece=src.crop(box)
 hall.alpha_composite(piece,(x,y));parts.append({'pack':'A04','file':f'Pixel Crawler - Free Pack/Environment/Structures/Buildings/{kind}.png','rect':list(box),'destination':[x,y],'label':label})
# Source half-timber wall modules, hidden by a single continuous wide gable roof.
for y in [64,112]:
 for x in range(16,176,32):paste('Walls',(384,192,416,240),x,y,'half_timber_wall_module')
# Slope extension keeps the original one-pixel density and pitch; no resizing/repainting.
paste('Roofs',(0,0,32,96),0,16,'left_slope_extension',roof)
paste('Roofs',(0,0,128,96),32,0,'central_roof',roof)
paste('Roofs',(96,0,128,96),160,16,'right_slope_extension',roof)
# Remove the internal edge seam using matching interior pieces of the same roof plane.
# Clear narrow seam pixels first, then copy adjacent slope texture with the same elevation.
for box,dst in [((32,0,34,96),(32,16)),((94,0,96,96),(158,16))]:
 x,y=dst;clear=Image.new('RGBA',(2,96));hall.paste(clear,(x,y));paste('Roofs',box,x,y,'slope_join',roof)
# Door and shuttered asymmetrical windows, native pixels unchanged.
paste('Props',(32,16,64,64),80,112,'main_door')
paste('Props',(32,96,64,128),40,116,'east_window')
paste('Props',(64,96,96,128),120,116,'west_shuttered_window')
paste('Props',(96,96,128,128),80,72,'attic_lattice')
# Small original sill under the attic and a weathered corner brace.
paste('Props',(16,156,48,170),80,98,'attic_sill')
hall.save(OUT/'guild-hall-a04.png')
items.append({'id':'estate_guild_hall_a04','name':'낡은 길드 본관','file':'guild-hall-a04.png','logicalSize':{'w':192,'h':162},'originalSize':{'w':192,'h':162},'pivot':{'x':96,'y':158},'collisionByDirection':{'S':[{'offsetX':-80,'offsetY':-91,'w':160,'h':91}]},'supportedDirections':['S'],'allowFlipX':False,'renderPass':'ySort','height':112,'functionType':'building','door':{'x':96,'y':158},'status':'candidate','parts':parts,'sourceArchiveSha256':sha['A04'],'note':'Single original native-16-pixel modular building; no image generation or recoloring. Roof is isolated by original alpha connected component. Candidate artwork, user approval pending.'})
# Top-down compatible independent props from Cainos Village Props. Native32 -> logical16 only.
def prop(id,name,box,pivot,collision,kind='decor'):
 piece=imgs['village'].crop(box)
 piece.save(OUT/(id+'.png'))
 w,h=piece.size
 items.append({'id':id,'name':name,'file':id+'.png','logicalSize':{'w':w/2,'h':h/2},'originalSize':{'w':w,'h':h},'pivot':{'x':pivot[0]/2,'y':pivot[1]/2},'collisionByDirection':{'S':[{'offsetX':v[0]/2,'offsetY':v[1]/2,'w':v[2]/2,'h':v[3]/2} for v in collision]},'supportedDirections':['S'],'allowFlipX':True,'renderPass':'ySort','functionType':kind,'status':'candidate','source':{'pack':'A02','file':'Textures/TX Village Props.png','rect':{'x':box[0],'y':box[1],'w':w,'h':h},'archiveSha256':sha['A02']},'note':'Native32 to logical16; no other resampling or recoloring.'})
prop('estate_roofed_well_a02','오래된 돌 우물',(40,160,120,256),(40,92),[(-28,-22,56,22)],'fishing')
prop('estate_notice_board_a02','낡은 게시판',(184,160,260,224),(38,60),[(-34,-10,68,10)])
prop('estate_cart_a02','멈춰 선 손수레',(32,300,128,352),(48,44),[(-43,-20,86,20)])
prop('estate_logs_a02','남겨진 통나무',(160,336,264,388),(52,48),[(-47,-27,94,27)])
prop('estate_barrel_a02','나무통',(192,24,224,66),(16,40),[(-13,-17,26,17)])
prop('estate_sign_a02','마을 방향 표지판',(476,16,516,64),(20,46),[(-8,-8,16,8)])

for it in items:
 it.update({'version':1,'category':'buildings' if it['functionType']=='building' else 'props','licenseStatus':'local_allowed','approvalStatus':'unverified','layerGroup':'structures','elevationPolicy':{'blocksMovement':True},'implementationStatus':'pending'})
 it['sha256']=hashlib.sha256((OUT/it['file']).read_bytes()).hexdigest()
(OUT/'building-assets.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
# Private inspection contact sheet only. Sprite sizes are native logical px, enlarged by an integer for review.
logical=Image.new('RGBA',(512,230),'#797b43')
logical.alpha_composite(hall,(24,24))
positions=[(244,25),(302,25),(358,25),(242,114),(306,114),(350,114)]
for it,(x,y) in zip(items[1:],positions):
 im=Image.open(OUT/it['file']).convert('RGBA');z=it['logicalSize'];im=im.resize((int(z['w']),int(z['h'])),Image.Resampling.NEAREST)
 logical.alpha_composite(im,(x,y))
logical.resize((1024,460),Image.Resampling.NEAREST).save(ROOT/'building-preview.png')
print('done',len(items))
