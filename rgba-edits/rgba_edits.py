"""Pixel-preserving two-layer edits and safe rig reuse."""
from io import BytesIO
from PIL import Image


def selection_bounds(start, end, width, height):
    x1, y1 = start
    x2, y2 = end
    left, right = sorted((x1, x2))
    top, bottom = sorted((y1, y2))
    left = max(0, min(width, left))
    right = max(0, min(width, right))
    top = max(0, min(height, top))
    bottom = max(0, min(height, bottom))
    if left == right or top == bottom:
        return None
    return (left, top, right, bottom)


def stroke_points(start, end):
    x0, y0 = start
    x1, y1 = end

    if any(type(v) is not int for v in (x0, y0, x1, y1)):
        raise ValueError("Stroke coordinates must be integers")
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = (x1 > x0) - (x1 < x0)
    sy = (y1 > y0) - (y1 < y0)

    err = dx - dy
    points = []
    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return points

        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def mask_bounds(mask):
    xs, ys = zip(*mask)
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1



def split_rgba(source, mask):
    """Return a full-size base, cropped accessory, and its source origin."""
    source = source.convert("RGBA")
    mask = set(mask)
    if not mask or any(type(x) is not int or type(y) is not int or not (0 <= x < source.width and 0 <= y < source.height) for x, y in mask):
        raise ValueError("Mask must select pixels inside the image")
    left, top, right, bottom = mask_bounds(mask)
    accessory = source.crop((left, top, right, bottom))
    body = source.copy()
    for y in range(top, bottom):
        for x in range(left, right):
            if (x, y) in mask:
                body.putpixel((x, y), (*body.getpixel((x, y))[:3], 0))
            else:
                point = (x - left, y - top)
                accessory.putpixel(point, (*accessory.getpixel(point)[:3], 0))
    if not accessory.getchannel("A").getbbox() or not body.getchannel("A").getbbox():
        raise ValueError("Both layers must contain visible pixels")
    return body, accessory, (left, top)


def _png_pixels(raw):
    with Image.open(BytesIO(raw), formats=["PNG"]) as image:
        return image.convert("RGBA")


def same_view_pixels(first, second):
    """Compare dimensions and all decoded RGBA channels, including alpha."""
    left = _png_pixels(first)
    right = _png_pixels(second)
    return left.size == right.size and left.tobytes() == right.tobytes()


def choose_binding_source(current, reviewed):
    """Keep the prior source bytes when reviewed pixels are identical."""
    return current if same_view_pixels(current, reviewed) else reviewed
