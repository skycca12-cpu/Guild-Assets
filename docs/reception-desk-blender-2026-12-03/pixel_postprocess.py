"""Turn the transparent Blender plates into stepped, straight-alpha pixel sprites."""

import argparse
from collections import Counter
import json
from pathlib import Path

from PIL import Image


DIRECTIONS = ("front", "left", "back", "right")

# Deliberately spaced oak values. Warm reddish browns support the panel, and the cooler
# low values hold undercuts. The bright cream appears only on touched edges.
OAK = (
    (38, 27, 25), (51, 35, 31), (65, 43, 34), (79, 52, 38),
    (94, 62, 43), (108, 70, 46), (122, 82, 51), (133, 93, 57),
    (148, 104, 62), (157, 117, 75), (171, 128, 82), (180, 142, 95),
    (195, 155, 109), (205, 169, 123), (221, 184, 140),
    (230, 200, 159), (241, 215, 176),
)
METAL = ((56, 48, 43), (76, 67, 57), (112, 94, 60), (146, 118, 64),
         (179, 145, 76), (210, 177, 111), (237, 209, 140))


def rgb_distance(a, b):
    dr, dg, db = (x-y for x, y in zip(a, b))
    return 2*dr*dr + 3*dg*dg + db*db


def point_luminance(rgb):
    return (2*rgb[0]+6*rgb[1]+rgb[2]) // 9


def quantize(raster):
    colors = raster.copy()
    before = raster.load()
    after = colors.load()
    for y in range(raster.height):
        for x in range(raster.width):
            r, g, b, a = before[x, y]
            if a < 128:
                after[x, y] = (0, 0, 0, 0)
                continue
            # Lower the toasted high values from the renderer slightly so the floor and
            # the furniture do not share one lit plane. Keep the narrow ochre fittings.
            shaded = (round(r*.956), round(g*.921), round(b*.901))
            metal = (r-g <= 35 and g-b >= 27 and g >= 77) or (
                max(r,g,b)-min(r,g,b) <= 14 and 48 <= g <= 113)
            palette = (*OAK, *METAL) if metal else OAK
            chosen = min(palette, key=lambda rgb: rgb_distance(rgb, shaded))
            after[x, y] = (*chosen, 255)
    return colors


def group_fragments(image):
    """Merge weak isolated shades into adjacent clusters while preserving strong joins."""
    out = image.copy()
    p = image.load()
    dst = out.load()
    changes = 0
    for y in range(1, image.height-1):
        for x in range(1, image.width-1):
            center = p[x, y]
            neighbours = (p[x-1, y], p[x+1, y], p[x, y-1], p[x, y+1])
            if not center[3] or not all(n[3] for n in neighbours) or center in neighbours:
                continue
            cluster, count = Counter(neighbours).most_common(1)[0]
            if count >= 3 and abs(point_luminance(cluster)-point_luminance(center)) <= 18:
                dst[x, y] = cluster
                changes += 1
    return out, changes


def edge_finish(image):
    """Taper the stepped side and bottom contours, preserving the lighter cap."""
    out = image.copy()
    p = image.load()
    dst = out.load()
    changes = 0
    for y in range(1, image.height-1):
        for x in range(1, image.width-1):
            src = p[x, y]
            if not src[3] or not p[x,y-1][3]:
                continue
            if p[x,y+1][3] and p[x-1,y][3] and p[x+1,y][3]:
                continue
            # Apply only to medium and dark lower planes. This avoids a black trace
            # around the lit silhouette or an extra uniform parallel highlight.
            if point_luminance(src) > 126:
                continue
            tone = min(OAK, key=lambda c: rgb_distance(c, tuple(round(v*.83) for v in src[:3])))
            if tone != src[:3]:
                dst[x,y] = (*tone,255)
                changes += 1
    return out, changes


# Short, deliberately staggered runs along actual projected worktop seams. Neighbouring
# joins have different step lengths so the marks do not turn into an all-over pattern.
JOINT_RUNS = {
    "joint-1": ((.06,.31),(.40,.79),(.84,.96)),
    "joint-2": ((.13,.43),(.52,.67),(.74,.90)),
    "joint-3": ((.08,.22),(.30,.61),(.72,.95)),
    "joint-4": ((.03,.34),(.43,.58),(.63,.83)),
    "edge-front": ((.04,.14),(.20,.45),(.64,.89)),
    "edge-rear": ((.06,.29),(.46,.62),(.78,.90)),
}


def finish_worktop(image, guides, crop, facing, multiplier):
    """Reinforce selected projected joints with material-specific two-tone clusters."""
    out = image.copy()
    px = out.load()
    edits = set()
    joint_side = "edge-rear" if facing == "back" else "edge-front"
    for name, endpoints in guides.items():
        edge = name.startswith("edge")
        if edge and name != joint_side:
            continue
        if multiplier == 1 and name in ("joint-2", "joint-4"):
            continue
        p, q = [((x*1024-crop[0])/(crop[2]-crop[0])*out.width,
                 (y*1024-crop[1])/(crop[3]-crop[1])*out.height) for x,y in endpoints]
        steps = round(max(abs(q[0]-p[0]),abs(q[1]-p[1])))
        for start, end in JOINT_RUNS[name]:
            for n in range(round(steps*start), round(steps*end)+1):
                t = n/max(1,steps)
                x,y = (int(a+(b-a)*t) for a,b in zip(p,q))
                if not 1 <= x < out.width-1 or not 1 <= y < out.height-1:
                    continue
                color = px[x,y]
                if color[3] != 255 or color[:3] not in OAK or (x,y) in edits:
                    continue
                idx = OAK.index(color[:3])
                if idx < 10:
                    continue
                new = OAK[min(len(OAK)-1, idx+1) if edge else max(0,idx-1)]
                if new != color[:3]:
                    px[x,y] = (*new,255)
                    edits.add((x,y))
    return out, len(edits)

def bounds(image):
    return image.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()


def colored_count(image):
    return len({p for p in image.get_flattened_data() if p[3]})


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--renders", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sources = {key: Image.open(args.renders / f"render-{key}.png").convert("RGBA")
               for key in DIRECTIONS}
    boxes = {key: bounds(src) for key, src in sources.items()}
    # Common horizontal scale. Each camera pair shares its vertical extraction,
    # keeping the outer physical foot boundary in the same bottom pixel band.
    # Front/back use the current 3×1 box. Side views are review-only.
    half_width = max(512 - min(b[0] for b in boxes.values()),
                     max(b[2] for b in boxes.values()) - 512) + 22
    crops = {}
    for views in (("front","back"),("left","right")):
        crop = (512-half_width, min(boxes[v][1] for v in views)-23,
                512+half_width, min(1024,max(boxes[v][3] for v in views)+15))
        assert 0 <= crop[0] < crop[2] <= 1024 and 0 <= crop[1] < crop[3] <= 1024
        for view in views:
            crops[view] = crop
    directions = json.loads((args.renders / "blender-all.json").read_text())["passes"]
    certificate = dict(cropPxByView=crops, logicalDrawBoxPx=[48,16], fixedCanvas=True, variants={},
                       dither=False, alpha="binary straight alpha", paletteRGB={"oak":OAK,"metal":METAL})
    for key, img in sources.items():
        crop = crops[key]
        guides = directions[f"render-{key}.png"]["guides"]
        for multiplier in (1, 2, 4):
            side = 48 * multiplier
            layout_size = (side, 16 * multiplier)
            base = img.crop(crop).resize(layout_size, Image.Resampling.BOX)
            image = quantize(base)
            image, grouped = group_fragments(image)
            image, finished = edge_finish(image)
            image, worktop = finish_worktop(image, guides, crop, key, multiplier)
            assert image.getextrema()[3] == (0,255)
            square = image.resize((side,side), Image.Resampling.NEAREST)
            assert square.resize(layout_size, Image.Resampling.NEAREST).tobytes() == image.tobytes()
            image.save(args.output / f"layout-{key}-{side}.png", optimize=True)
            name = f"{key}-{side}.png"
            square.save(args.output / name, optimize=True)
            rect = image.getbbox()
            assert 0 < rect[0] < rect[2] < side
            certificate["variants"][name] = dict(layoutSize=layout_size, rgbaSize=[side,side],
                visibleLayoutBounds=rect, colors=colored_count(image), clusterMerges=grouped,
                finishedContourPixels=finished, guidedWorktopPixels=worktop, alphaBins=[0,255])
    (args.output / "pixel.json").write_text(json.dumps(certificate, indent=2) + "\n")


if __name__ == "__main__":
    main()
