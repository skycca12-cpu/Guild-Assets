from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageChops, ImageStat


def visible_image(path):
    with Image.open(path) as source:
        image = source.convert('RGBA')
    clear = Image.new('RGBA', image.size)
    clear.alpha_composite(image)
    return clear


def stamp(paths):
    digest = sha256()
    for path in sorted(set(paths), key=lambda p: p.name):
        digest.update(path.name.encode())
        digest.update(b'\0')
        digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def compare_layers(original, layers):
    composite = Image.new("RGBA", original.size)
    coverage = Image.new("L", original.size)
    for layer in layers:
        if layer.size != original.size:
            raise ValueError("가림 레이어 규격 불일치")
        alpha = layer.getchannel("A").point([0]+[255]*255)
        if ImageChops.multiply(coverage, alpha).getbbox():
            raise ValueError("가림 레이어에 중복 픽셀 있음")
        coverage = ImageChops.lighter(coverage, alpha)
        composite.alpha_composite(layer)
    if composite.tobytes() != original.tobytes():
        raise ValueError("가림 레이어 합성이 원본과 불일치")


def shape_problems(image, anchor=None, isolated_allowed=False, check_ground=False, borders_allowed=False, *, bottom_bleed=False):
    width, height = image.size
    alpha = image.getchannel('A')
    box = alpha.getbbox()
    errors = []
    if box is None:
        return ['빈 프레임']
    if not borders_allowed:
        touches_top_or_side = box[0] == 0 or box[1] == 0 or box[2] == width
        if touches_top_or_side or (box[3] == height and not bottom_bleed):
            errors.append('프레임 가장자리 접촉 · 잘림 가능성')
    if bottom_bleed:
        hem = alpha.crop((width // 3, height - 1, width - width // 3, height))
        if hem.getextrema()[1] < 128:
            errors.append('초상화 중앙 의상이 카드 하단에 이어져야 합니다')
    if anchor:
        x, y = anchor.get('x'), anchor.get('y')
        if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 < y <= height):
            errors.append('기준점이 프레임 범위를 벗어남')
        elif check_ground:
            foot = alpha.crop((0, max(0, y-4), width, y)).getbbox()
            if box[3] != y or not foot or not foot[0]-4 <= x <= foot[2]+4:
                errors.append('발 실루엣과 발 앵커 불일치')
    if not isolated_allowed:
        mask = alpha.tobytes()
        points = {(i % width, i // width) for i, coverage in enumerate(mask) if coverage}
        sizes = []
        while points:
            queue = [points.pop()]
            count = 0
            while queue:
                x, y = queue.pop()
                count += 1
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        point = (x+dx, y+dy)
                        if point in points:
                            points.remove(point)
                            queue.append(point)
            sizes.append(count)
        if len(sizes) > 1 and any(n <= 3 for n in sizes):
            errors.append('외곽과 분리된 배경 픽셀 후보')
    return errors


def compare_sheet(sheet, frames, positions):
    atlas = visible_image(sheet)
    errors=[]
    for number,(frame,(x,y)) in enumerate(zip(frames,positions),1):
        box = (x,y,x+frame.width,y+frame.height)
        if x < 0 or y < 0 or box[2] > atlas.width or box[3] > atlas.height:
            errors.append(f'{number}번 프레임 시트 범위 침범')
        elif frame.tobytes() != atlas.crop(box).tobytes():
            errors.append(f'{number}번 통합 시트와 개별 PNG 픽셀 불일치')
    return errors


def compare_gif(path, frames, durations, layout):
    errors=[]
    with Image.open(path) as gif:
        if gif.n_frames != len(frames):
            return ['GIF와 PNG 프레임 개수 불일치']
        for index, frame in enumerate(frames):
            gif.seek(index)
            if gif.info.get('duration') != durations[index] or gif.info.get('loop', 0) != 0:
                errors.append(f'GIF {index+1}번 재생 시간 또는 반복 설정 불일치')
            actual=gif.convert('RGBA')
            if layout == 'elena-review':
                expected=Image.new('RGBA',(624,312),'#292438')
                near=Image.Resampling.NEAREST
                expected.alpha_composite(frame.resize((288,288),near),(12,12))
                expected.alpha_composite(frame.resize((18,18),near).resize((144,144),near),(396,84))
            else:
                expected=frame
            if actual.size!=expected.size:
                errors.append(f'GIF {index+1}번 표시 규격 불일치')
                continue
            expected_alpha=expected.getchannel('A').point(lambda n:255 if n>=128 else 0)
            actual_alpha=actual.getchannel('A')
            if expected_alpha.tobytes()!=actual_alpha.tobytes():
                errors.append(f'GIF {index+1}번 실루엣 불일치')
                continue
            diff=ImageChops.difference(actual.convert('RGB'),expected.convert('RGB'))
            # GIF palette reduction is allowed. Compare the subject separately so
            # the solid review backdrop cannot conceal a swapped sprite.
            mask=expected_alpha
            if layout=='elena-review':
                mask=Image.new('L',expected.size)
                mask.paste(frame.getchannel('A').resize((288,288),Image.Resampling.NEAREST),(12,12))
            mean=ImageStat.Stat(diff,mask).mean
            if max(mean)>3:
                errors.append(f'GIF {index+1}번 픽셀 구성 불일치')
        if gif.info.get('loop')!=0:
            errors.append('GIF 무한 반복 설정 누락')
    return errors
