"""Candidate-only environment palette for the lived-in Oakvalley scene.

Source PNGs are immutable inputs. This changes RGB in separate derivatives, never
sprite geometry, alpha, pixel density, protected characters or existing scenes.
It is one material-coherence pass, not extra asset variants for a production count.
"""
import colorsys
from functools import lru_cache
from PIL import Image

STYLE_ID='guild-oakvalley-warm-spring-v1'
STYLE_SPEC={
 'id':STYLE_ID,
 'status':'unapproved_candidate',
 'intent':'warm timber, cream plaster, leaf-green canopy, muted teal roof and clear water',
 'method':'material-aware per-color RGB lookup; exact original alpha and raster size',
 'protected':'all player/NPC image bytes, original source files, previous scene images',
 'newArtCount':0,
 'changes':['olive foliage shifted toward warm leaf green','brown wood saturation softened',
            'near-black environment outlines softened to dark warm brown',
            'water contrast reduced while retaining all original ripple pixels'],
}

@lru_cache(maxsize=131072)
def color(c,material='environment'):
    r,g,b,a=c
    if a<240:return c
    h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255);h*=360
    if material=='water' and 110<h<210 and s>.18:
        # Continuous source water and the edge atlas get exactly the same mapping.
        h=176+(h-166)*.18;s=s*.72;v=.49+(v-.49)*.58
    elif 42<h<120 and g>=r*.95 and g>b*1.25:
        h=min(118,h+20);s*=.78;v=min(1,v*1.15+.020)
    elif 12<h<55 and r>g*1.10 and g>b*1.08:
        h=min(55,h+2);s*=.84;v=min(1,v*1.025+.014)
    elif 145<h<210 and s>.25:
        h=h*.65+171*.35;s*=.84;v=min(1,v*1.025)
    elif 270<h<350 and s>.3:
        s*=.76;v=min(1,v*1.015)
    rr,gg,bb=colorsys.hsv_to_rgb(h/360,max(0,min(1,s)),max(0,min(1,v)))
    rr,gg,bb=[round(q*255) for q in (rr,gg,bb)]
    luminance=.2126*r+.7152*g+.0722*b
    if luminance<42:
        t=(42-luminance)/42
        rr=round(rr+(48-rr)*t*.72)
        gg=round(gg+(41-gg)*t*.72)
        bb=round(bb+(32-bb)*t*.72)
    return rr,gg,bb,a

def apply(im,material='environment'):
    im=im.convert('RGBA');out=Image.new('RGBA',im.size)
    out.putdata([color(c,material) for c in im.getdata()])
    assert out.getchannel('A').tobytes()==im.getchannel('A').tobytes()
    return out
