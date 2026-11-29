"""Extract independently drawn elements from a horizontal reference strip."""
from pathlib import Path
from PIL import Image

def silhouette(image, threshold):
    return image.getchannel("A").point(lambda opacity: 255 if opacity >= threshold else 0)

def extract(path, count, threshold=128):
    with Image.open(path) as file:
        image=file.convert("RGBA")
    alpha=silhouette(image,threshold)
    if alpha.getextrema()!=(0,255):
        raise ValueError("expected a transparent strip")
    strip=alpha.resize((image.width,1),Image.Resampling.BOX)
    runs=[]
    for x in range(image.width):
        if strip.getpixel((x,0))<3:
            continue
        if not runs or x-runs[-1][1]>max(5,image.width//140):
            runs.append([x,x])
        else:
            runs[-1][1]=x
    runs=[(left,right) for left,right in runs if right-left>image.width/(count*5)]
    if len(runs)!=count:
        raise ValueError(f"expected {count} separate drawings, found {len(runs)}")
    parts=[]
    for left,right in runs:
        box=(max(0,left-6),0,min(image.width,right+7),image.height)
        piece=image.crop(box)
        bounds=silhouette(piece,threshold).getbbox()
        if not bounds:
            raise ValueError("empty drawing")
        left=box[0]+bounds[0]
        parts.append((piece.crop(bounds),(left,bounds[1],box[0]+bounds[2],bounds[3])))
    return parts

def resize_pixels(image,size,threshold=128):
    resized=image.resize(size,Image.Resampling.LANCZOS)
    resized.putalpha(silhouette(resized,threshold))
    return resized

def object_icon(image, target=24, native_width=20, native_height=20):
    scale=min(native_width/image.width,native_height/image.height)
    sprite=resize_pixels(image,(round(image.width*scale),round(image.height*scale)))
    canvas=Image.new("RGBA",(target,target))
    canvas.alpha_composite(sprite,((target-sprite.width)//2,target-2-sprite.height))
    return canvas

def display_sheet(items,dest):
    from PIL import ImageDraw
    n=len(items)
    background="#292438"
    out=Image.new("RGB",(170*n,235),background)
    pen=ImageDraw.Draw(out)
    for index,(name, sprite) in enumerate(items):
        x=index*170
        pen.text((x+8,8),name,fill="white")
        zoom=144 if sprite.width==96 else sprite.width*5
        picture=sprite.resize((zoom,zoom),Image.Resampling.NEAREST)
        out.paste(picture,(x+10,28),picture)
        native=sprite.resize((18,18),Image.Resampling.NEAREST)
        out.paste(native,(x+61,184),native)
    out.save(dest)
