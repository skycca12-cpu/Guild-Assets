from pathlib import Path
from PIL import Image,ImageDraw
import hashlib,json
from source_inputs import workspace_root, prepare_sources
WORKSPACE=workspace_root(__file__)
R=prepare_sources(WORKSPACE, packs=('A04',));O=WORKSPACE/'candidate/building-assets'
O.mkdir(exist_ok=True,parents=True)
sp=R/'A04/Pixel Crawler - Free Pack/Environment/Structures/Buildings/Shadows.png'
src=Image.open(sp).convert('RGBA');shadow=Image.new('RGBA',(192,168))
parts=[]
# Original bevelled shadow module, 16-native-pixel corners and centre.
# Footprint shifted 14px east and 6px south; almost all of this ground-pass image is hidden by the body.
for gy in range(6):
 for gx in range(10):
  sx=80+(0 if gx==0 else 32 if gx==9 else 16)
  sy=0 if gy==0 else 32 if gy==5 else 16
  box=(sx,sy,sx+16,sy+16);dst=(30+gx*16,70+gy*16)
  shadow.paste(src.crop(box),dst)
  parts.append({'rect':{'x':sx,'y':sy,'w':16,'h':16},'destination':list(dst)})
shadow.save(O/'estate_hall_ground_shadow_a04.png')
item={'id':'estate_hall_ground_shadow_a04','name':'본관 접지 그림자','version':1,'file':'estate_hall_ground_shadow_a04.png','logicalSize':{'w':192,'h':168},'originalSize':{'w':192,'h':168},'pivot':{'x':96,'y':158},'supportedDirections':['S'],'allowFlipX':False,'collisionByDirection':{'S':[]},'renderPass':'ground','layerGroup':'structures','functionType':'decor','elevationPolicy':{'blocksMovement':False},'category':'shadow','licenseStatus':'local_allowed','approvalStatus':'unverified','status':'candidate','implementationStatus':'pending','sha256':hashlib.sha256((O/'estate_hall_ground_shadow_a04.png').read_bytes()).hexdigest(),'source':{'pack':'A04','file':'Pixel Crawler - Free Pack/Environment/Structures/Buildings/Shadows.png','rect':{'x':80,'y':0,'w':48,'h':48},'archiveSha256':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b','moduleParts':parts},'note':'Ground pass only, at exactly the same anchor as estate_guild_hall_a04. Source native 16px modules, no scaling, no alpha reduction, no painted geometry. The 48px original bevelled shadow module is tiled in its centre to the footprint. Existing 124 alpha retained, no double-composited overlap. Wall covers the interior; visible grounding is approximately 14px east and 6px south. Candidate only.'}
(O/'shadow-assets.json').write_text(json.dumps([item],ensure_ascii=False,indent=2),encoding='utf-8')
hall=Image.open(O/'guild-hall-a04.png').convert('RGBA');view=Image.new('RGBA',(480,206),'#797b26')
view.alpha_composite(hall,(20,20));view.alpha_composite(shadow,(260,20));view.alpha_composite(hall,(260,20));d=ImageDraw.Draw(view);d.text((20,187),'Without source shadow',fill='#eee8c7');d.text((260,187),'With source shadow',fill='#eee8c7');view.resize((960,412),Image.Resampling.NEAREST).save(R/'shadow-comparison.png')
qa={'alpha_values':sorted(set(shadow.getchannel('A').getdata())),'nontransparent_rgb':sorted(set(c[:3] for c in shadow.getdata() if c[3])),'same_as_source_alpha':set(shadow.getchannel('A').getdata())<=set(src.getchannel('A').getdata()),'native_module_size':[16,16],'module_overlap':False,'existing_building_unchanged':hashlib.sha256((O/'guild-hall-a04.png').read_bytes()).hexdigest()==json.loads((O/'building-assets.json').read_text(encoding='utf-8'))[0]['sha256']}
(O/'shadow-qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8');print(qa)
