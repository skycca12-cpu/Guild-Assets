"""Exercise terminal selection, rotations, accessory anchors and side cue redraw."""
import sys, json, shutil
from pathlib import Path
from itertools import permutations
from PIL import Image,ImageDraw,ImageChops
P=Path(__file__).parent
old,split=map(Path,sys.argv[1:])
out=P/'04-storage'; corrections=P/'06-fix'
load=lambda p:Image.open(p).convert('RGBA')
files={}
def mark(path,key=None):
    key=key or path.stem
    files[key]='04-storage/'+key+'.png'
    if path!=out/(key+'.png'):
        shutil.copyfile(path,out/(key+'.png'))
    return key
def vertical(direction,role):
    key=f'vertical-{direction}-{role}'
    dest=out/(key+'.png')
    if not dest.exists():
        base=load(split/f'oak-base-{direction}.png')
        if role!='corner':
            base.alpha_composite(load(split/f'oak-{role}-{direction}.png'))
        base.save(dest,optimize=True)
    return mark(dest)
def module(kind,direction):return mark(old/'modules'/f'oak-{kind}-{direction}.png')
tex=mark(old/'gallery'/'blank-runner-down.png','storage-cloth')
metal=mark(old/'gallery'/'brass-tray-down.png','storage-tray')
def plan(name,coords,hints,top=None):
    rows=[]
    for i,(img,x,y) in enumerate(coords):
        p={'id':f'{name}-{i}','sprite':img,'foot':[x,y],'pivot':[16,30]}
        if top and i in top:
            prop=top[i]
            p['top']={'sprite':prop,'foot':[x,y-10.5],'pivot':[16,16 if prop==tex else 17]}
        rows.append(p)
    assert len({tuple(r['foot']) for r in rows})==len(rows)
    return {'rows':rows,'approach':[{'point':[x,y],'facing':d} for x,y,d in hints]}
down=module('link','down'); up=module('link','up')
plans={
'straight': plan('straight',[(down,168+i*16,119) for i in range(5)],[(200,137,'up')],{1:tex,3:metal}),
'elbow':plan('elbow',[(vertical('left','join'),176,87),(vertical('left','corner'),176,103),(module('corner','down'),176,119),(down,192,119),(down,208,119)],[(192,138,'up'),(158,103,'right')],{3:tex,4:metal}),
'wrap':plan('wrap',[(vertical('left','join'),168,87),(vertical('left','corner'),168,103),(module('corner','down'),168,119),(down,184,119),(down,200,119),(down,216,119),(module('corner','left'),232,119),(vertical('left','corner'),232,103),(vertical('left','join'),232,87)],[(200,138,'up'),(152,100,'right'),(249,100,'left')],{3:tex,5:metal}),
}
def mount(rows,order,prop=False):
    im=Image.new('RGBA',(272,142))
    for i in order:
        r=rows[i]; art=load(P/files[r['sprite']])
        tx=(r['foot'][0]-157)*2-r['pivot'][0];ty=(r['foot'][1]-77)*2-r['pivot'][1]+20
        im.alpha_composite(art,(tx,ty))
    if prop:
        for r in rows:
            if 'top' not in r:continue
            o=r['top']; art=load(P/files[o['sprite']])
            tx=round((o['foot'][0]-157)*2-o['pivot'][0]);ty=round((o['foot'][1]-77)*2-o['pivot'][1]+20)
            im.alpha_composite(art,(tx,ty))
    return im
proof={}
for k,v in plans.items():
    rows=v['rows']; order=sorted(range(len(rows)),key=lambda i:rows[i]['foot'][1])
    raw=mount(rows,order); re=mount(rows,list(reversed(order)))
    affected=sum(a!=b for a,b in zip(raw.get_flattened_data(),re.get_flattened_data()))
    bearings=[]
    occupied={tuple(r['foot']) for r in rows}
    for point in v['approach']:
        x,y=point['point']; d,minf=min(((x-cx)**2+(y-cy)**2,(cx,cy)) for cx,cy in occupied)
        bearings.append({'target':minf,'logicalDistance':round(d**.5,2),'approachTileFree':(x,y) not in occupied})
    mount(rows,order,True).save(out/(k+'-configuration.png'),optimize=True)
    proof[k]={'reversedPixelDifferences':affected,'moduleCount':len(rows),'storageTargets':bearings,'staticAnchorOnly':True}
# Update the published side candidates by hand. Preserve the alpha and floor.
for facing in ('left','right'):
    original=load(old/'gallery'/f'oak-dresser-{facing}.png')
    im=original.copy();d=ImageDraw.Draw(im)
    # End of the fascia runs toward the active side, two tiny copper pull ends
    # and a dark shoulder recessed below the top plane. The hidden rear has
    # one darker end-grain board and no hardware.
    front=10 if facing=='left' else 28
    step=1 if facing=='left' else -1
    rail_end=front+step*5
    d.line([(front,15),(front,42)],fill='#6d4935')
    d.line([(front+step,17),(front+step,39)],fill='#a17048')
    d.line([(front,42),(rail_end,46)],fill='#5b3b2f')
    d.line([(front,47),(rail_end,48)],fill='#593b2d')
    d.line([(front,51),(rail_end,52)],fill='#604031')
    for y in (45,50):
        d.line([(front+step*2,y),(front+step*3,y)],fill='#8f733f')
        d.point((front+step*2,y-1),fill='#d0a45d')
    back=27 if facing=='left' else 11
    d.line([(back,16),(back,39)],fill='#8b5838')
    d.line([(back,43),(back,53)],fill='#6d4938')
    # Mask writes against source silhouette; transparent regions stay pristine.
    isolated=Image.new('RGBA',im.size); isolated.paste(im,(0,0),original.getchannel('A'))
    assert isolated.getchannel('A').tobytes()==original.getchannel('A').tobytes()
    isolated.save(corrections/f'oak-dresser-side-{facing}.png',optimize=True)
    original.save(corrections/f'prior-side-{facing}.png',optimize=True)
sheet=Image.new('RGB',(450,360),'#463b32')
d=ImageDraw.Draw(sheet)
for col,label in enumerate(('Previous sleeve','Recessed drawer end')):
    d.text((20+col*224,7),label,fill='#eadcc3')
for i,facing in enumerate(('left','right')):
    d.text((13,46+i*170),facing,fill='#e1c4a1')
    for j,file in enumerate((f'prior-side-{facing}',f'oak-dresser-side-{facing}')):
        im=load(corrections/(file+'.png'))
        zm=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST)
        sm=im.resize((im.width//2,im.height//2),Image.Resampling.NEAREST)
        sheet.paste(zm,(72+j*224,25+i*171),zm)
        sheet.paste(sm,(161+j*224,75+i*171),sm)
sheet.save(corrections/'side-before-after.png',optimize=True)
(out/'layout.json').write_text(json.dumps({'files':files,'plans':plans,'proof':proof,
    'limitations':'Approach points are visual test coordinates. Collision, use actions and prop ownership are not production bindings.'},indent=2)+'\n')
print(json.dumps(proof))
