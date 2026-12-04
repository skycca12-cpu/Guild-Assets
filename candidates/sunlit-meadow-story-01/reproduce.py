"""Reproduce the private meadow candidate into a NEW local workspace.

Usage: python reproduce.py --project /path/to/unzipped-game --output /path/to/new-work
Requires Python and Pillow. No download, paid API, source modification or Git push.
The review HTML itself needs no Python, package installation or web server.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, zipfile

p=argparse.ArgumentParser()
p.add_argument('--project',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
args=p.parse_args();source=args.project.resolve();out=args.output.resolve();repo=Path(__file__).resolve().parent
if out.exists():raise SystemExit('Output must be a new folder. Existing files will not be overwritten.')
if out==source or source in out.parents:raise SystemExit('Output must be outside the original project.')
pack_hashes={
 'A01':'1307ddf193b5d6b1f0ff93c78dce2d793b4fa471d805eaa2164d072ce449afde',
 'A02':'844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
 'A03':'d9c829c02df3096bdc876e9865d5e95f79593c25b642de47aa869dcf844c5a5f',
 'A04':'d704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b',
}
by_hash={v:k for k,v in pack_hashes.items()};found={}
for f in (source/'local-only').glob('*.zip'):
    h=hashlib.sha256(f.read_bytes()).hexdigest()
    if h in by_hash:found[by_hash[h]]=f
if set(found)!=set(pack_hashes):raise SystemExit('Verified original ZIPs missing: '+','.join(sorted(set(pack_hashes)-set(found))))
required_images={
 'public/assets/sd_sprites/npc_manager.png':'c0e39073955a85825d7ef5b28735d9aea96e99bdad1496c4d56a36990422bd37',
 'public/assets/gpt_regions/nature_v2/berry_spring.png':'7178716b5d2aafc10d65f5a09daac72d2c13eb88c161a5bc489ec60443b4eb9f',
}
for name,h in required_images.items():
    f=source/name
    if not f.is_file()or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise SystemExit('Existing project image missing/changed: '+name+'; no substitute will be generated.')
out.mkdir(parents=True);(out/'project/local-only').mkdir(parents=True);(out/'meadow_candidate').mkdir();(out/'meadow_assets/terrain-study').mkdir(parents=True)
for name in required_images:
    dst=out/'project'/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/name,dst)
for pack,f in found.items():shutil.copy2(f,out/'project/local-only'/f'{pack}.zip')
members={
 'A01':['Texture/Extra/TX Plant with Shadow.png','Texture/Extra/TX Props with Shadow.png','Texture/TX Struct.png'],
 'A02':['Textures/TX Village Props.png'],
 'A03':['TopDownEnvironments/Tileset.png','TopDownEnvironments/Decorations.png'],
 'A04':['Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png','Pixel Crawler - Free Pack/Environment/Tilesets/Floors_Tiles.png'],
}
for pack,names in members.items():
    base=out/('sources'if pack in ['A01','A03']else'building_work')/pack
    with zipfile.ZipFile(found[pack])as z:
        for name in names:
            dst=base/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(name))
for name in ['runtime.js','index.template.html']:
    src=repo/name if(repo/name).exists()else repo/'meadow_candidate'/name
    shutil.copy2(src,out/'meadow_candidate'/name)
recipes=repo/'recipes'if(repo/'recipes').is_dir()else repo/'meadow_assets'
env=dict(os.environ,GUILD_MEADOW_WORKSPACE=str(out))
subprocess.run([sys.executable,str(recipes/'build_structures.py')],env=env,check=True)
hill=recipes/'build_hill_sample.py'if(recipes/'build_hill_sample.py').is_file()else recipes/'terrain-study/build_hill_sample.py'
subprocess.run([sys.executable,str(hill)],env=env,check=True)
subprocess.run([sys.executable,str(repo/'build_meadow.py')],env=env,check=True)
print(json.dumps({'output':str(out/'meadow_candidate'),'html':str(out/'meadow_candidate/Sunlit-Meadow-Two-Hills.html'),'status':'candidate','originalProjectModified':False}))
