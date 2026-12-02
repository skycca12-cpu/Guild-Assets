"""Package only signed source frames and compose screenshot GIF motion evidence."""
import sys,json,urllib.request,concurrent.futures
from pathlib import Path
from PIL import Image
P=Path(__file__).parent/'03-dining-motion'
base='https://raw.githubusercontent.com/skycca12-cpu/Guild-Assets/'+sys.argv[1]+'/docs/assets/'
actions=['walk-'+d for d in ['down','left','right','up']]+['sit','seated','eat','stand']
source=P/'frames';source.mkdir(exist_ok=True)
def grab(route):
    with urllib.request.urlopen(base+route,timeout=12) as remote:return remote.read()
def read(action):
    folder='sophia-'+action+'/'
    meta=json.loads(grab(folder+'asset.json'))
    desc=json.loads(grab(folder+meta['sourceMetadata']))
    review=json.loads(grab(folder+'animation-review.json'))
    assert review['ruleset']=='motion-v1' and desc['drawSize']==18
    pngs=[]
    for f in meta['pngs']:
        path=source/f
        if not path.exists():path.write_bytes(grab(folder+f))
        im=Image.open(path)
        assert im.size==(96,96) and im.mode=='RGBA'
        pngs.append(str(path.relative_to(P.parent)))
    return action,{'images':pngs,'duration':meta['durationsMs'],'direction':desc['direction'],'anchor':[meta['footAnchor'][v] for v in 'xy'],'seatAnchor':desc.get('seatAnchor'),'drawSize':desc['drawSize'],'source':'docs/assets/'+folder}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e: data=dict(e.map(read,actions))
(P/'source.json').write_text(json.dumps(data,indent=2)+'\n')
