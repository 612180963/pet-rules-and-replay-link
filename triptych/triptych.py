"""Conservative triptych suggestions and explicit labeled exports."""
from io import BytesIO

from PIL import Image


def equal_boxes(width, height):
    return [(round(i * width / 3), 0, round((i + 1) * width / 3), height) for i in range(3)]


def crop_png(image, box):
    with BytesIO() as buffer:
        image.crop(box).save(buffer, format="PNG")
        return buffer.getvalue()


def suggest(image):
    probe = image.convert("RGBA")
    probe.thumbnail((640, 320), Image.Resampling.NEAREST)
    width, height = probe.size
    if width <= height or width < 30:
        return None
    corners = [probe.getpixel(point) for point in
               ((0, 0), (width-1, 0), (0, height-1), (width-1, height-1))]
    background = corners[0]

    def foreground(pixel):
        if background[3] < 24:
            return pixel[3] >= 24
        return pixel[3] >= 24 and max(abs(a-b) for a,b in zip(pixel[:3], background[:3])) > 24

    if any(foreground(pixel) for pixel in corners):
        return None
    pixels = probe.load()
    bands = []
    for x in range(width):
        if not any(foreground(pixels[x,y]) for y in range(height)):
            continue
        if bands and bands[-1][1] == x:
            bands[-1][1] += 1
        else:
            bands.append([x,x+1])
    if len(bands) != 3 or any(right-left < max(4,width//18) for left,right in bands):
        return None
    gaps = [(a[1],b[0]) for a,b in zip(bands,bands[1:])]
    if any(right-left < max(4,width//70) for left,right in gaps):
        return None
    if not all(any(sum(foreground(pixels[x,y]) for x in range(left,right)) >= 2
                   for y in range(height//4, max(height//4+1,height*3//4)))
               for left,right in bands):
        return None
    boundaries = [0, *(round((a+b)*image.width/(2*width)) for a,b in gaps), image.width]
    return [(a,0,b,image.height) for a,b in zip(boundaries,boundaries[1:])]


def crops(image, boxes, labels, labels_expected=("front", "side", "back")):
    image = image.convert("RGBA")
    if len(set(labels_expected)) != 3 or len(boxes) != 3 or len(labels) != 3 or set(labels) != set(labels_expected):
        raise ValueError("请为三个框分别选择正面、侧面和背面")
    for i,(left,top,right,bottom) in enumerate(boxes):
        if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
            raise ValueError("裁剪框必须位于原图内")
        if any(left < r and l < right and top < b and t < bottom for l,t,r,b in boxes[:i]):
            raise ValueError("裁剪框有重叠，请调整位置或逐张替换")
        tile = image.crop((left,top,right,bottom))
        if tile.getbbox() is None or all(lo==hi for lo,hi in tile.getextrema()):
            raise ValueError("裁剪框内没有可辨认的图像，请补齐缺面")
    return {key:crop_png(image, box) for key,box in zip(labels,boxes)}


