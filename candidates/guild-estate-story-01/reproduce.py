"""Build this candidate from an existing PRIVATE game source folder into a new folder.

No network, no source modification, and no git publication. Requires Python + Pillow.
Usage: python reproduce.py --project /path/to/unzipped-game --output /path/to/new-work
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, zipfile

p=argparse.ArgumentParser()
p.add_argument('--project',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
args=p.parse_args();source=args.project.resolve();out=args.output.resolve();repo=Path(__file__).resolve().parent
if out.exists():raise SystemExit('Output must be a new folder. Existing files will not be overwritten.')
if out==source or source in out.parents:raise SystemExit('Output must be outside the original project.')
need={
 '1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde':'A01',
 '844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59':'A02',
 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b':'A04',
}
found={}
for f in (source/'local-only').glob('*.zip'):
 digest=hashlib.sha256(f.read_bytes()).hexdigest()
 if digest in need:found[need[digest]]=f
if set(found)!=set(need.values()):raise SystemExit('Missing original source ZIPs: '+','.join(set(need.values())-set(found)))
player=source/'public/assets/sd_sprites/npc_manager.png'
if not player.is_file():raise SystemExit('Existing approved npc_manager.png is missing; no substitute is used.')
out.mkdir(parents=True)
(out/'project/local-only').mkdir(parents=True)
(out/'project/public/assets/sd_sprites').mkdir(parents=True)
shutil.copy2(player,out/'project/public/assets/sd_sprites/npc_manager.png')
for pack,f in found.items():shutil.copy2(f,out/'project/local-only'/f'{pack}.zip')
with zipfile.ZipFile(found['A01']) as z:
 for entry in ['Texture/Extra/TX Plant with Shadow.png','Texture/Extra/TX Props with Shadow.png','Texture/TX Tileset Grass.png']:
  dst=out/'sources/A01'/entry;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(entry))
(out/'candidate').mkdir()
for name in ['runtime.js','index.template.html']:
 src=repo/name if (repo/name).exists() else repo/'candidate'/name
 shutil.copy2(src,out/'candidate'/name)
recipes=repo/'building_work' if (repo/'building_work').exists() else repo/'recipes'
env=dict(os.environ,GUILD_ESTATE_WORKSPACE=str(out))
for script in ['build_assets.py','extract_undergrowth.py','build_shadow.py']:
 subprocess.run([sys.executable,str(recipes/script)],env=env,check=True)
subprocess.run([sys.executable,str(repo/'build_map.py')],env=env,check=True)
print(json.dumps({'output':str(out/'candidate'),'html':str(out/'candidate/Guild-Estate-First-Day.html'),'status':'candidate','originalProjectModified':False}))
