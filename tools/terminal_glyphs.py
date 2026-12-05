"""Original nine-glyph supplement. Coordinates are in a 1024-unit em, y down.

Only these characters select this face. All surrounding text uses the installed
terminal font. No outlines or font libraries from either input are packaged.
"""
import struct

FACE = "F4UA Terminal Supplement"
LETTERS = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ"
REQUIRED = LETTERS + LETTERS.lower() + "'‘’ʼ"
EXTRA = "ҐґЄєІіЇїʼ"
CELL = 11059  # stock normal cell, in DefineFont3 units (20480 per em)


def box(left, top, right, bottom):
    return [(left, top), (left, bottom), (right, bottom), (right, top)]


def outlines():
    upper_i = [(128,-716),(128,-622),(222,-622),(222,-94),(128,-94),
               (128,0),(420,0),(420,-94),(328,-94),(328,-622),(420,-622),(420,-716)]
    lower_i = [(82,-512),(82,-416),(222,-416),(222,0),(466,0),
               (466,-94),(328,-94),(328,-512)]
    upper_g = [(102,0),(210,0),(210,-620),(458,-620),(458,-820),
               (361,-820),(361,-716),(102,-716)]
    lower_g = [(130,0),(233,0),(233,-413),(437,-413),(437,-594),
               (345,-594),(345,-512),(130,-512)]
    # The short middle stroke opens into the bowl of Ukrainian Ye.
    upper_ye = [(448,-716),(264,-716),(172,-692),(116,-630),(98,-546),
                (98,-174),(118,-92),(178,-27),(266,0),(448,0),(448,-96),
                (281,-96),(230,-111),(207,-159),(207,-314),(384,-314),
                (384,-405),(207,-405),(207,-552),(230,-602),(281,-619),(448,-619)]
    lower_ye = [(433,-512),(266,-512),(177,-490),(124,-435),(107,-370),
                (107,-142),(124,-77),(177,-22),(266,0),(433,0),(433,-90),
                (278,-90),(232,-103),(209,-143),(209,-212),(373,-212),
                (373,-297),(209,-297),(209,-369),(232,-409),(278,-422),(433,-422)]
    return {"Ґ":[upper_g], "ґ":[lower_g], "Є":[upper_ye], "є":[lower_ye],
            "І":[upper_i], "і":[lower_i, box(220,-713,331,-608)],
            "Ї":[upper_i, box(122,-847,228,-752), box(324,-847,430,-752)],
            "ї":[lower_i, box(122,-700,228,-595), box(324,-700,430,-595)],
            "ʼ":[[(229,-717),(229,-620),(265,-620),(231,-518),
                  (288,-518),(334,-623),(334,-717)]]}


def bits(n, width):
    return format(n % (1 << width), f"0{width}b")


def signed_width(*nums):
    return max(1 + (n if n >= 0 else ~n).bit_length() for n in nums)


def packed(s):
    return int(s.ljust((len(s) + 7) // 8 * 8, "0"), 2).to_bytes((len(s) + 7) // 8, "big")


def glyph(contours):
    # One fill, no lines. Each contour starts at an absolute MoveTo.
    stream = "00010000"
    points = []
    for contour in contours:
        path = [(20*x, 20*y) for x, y in contour]
        points.extend(path)
        x, y = path[0]
        w = signed_width(x, y)
        stream += "000011" + bits(w, 5) + bits(x, w) + bits(y, w) + "1"
        for nx, ny in path[1:] + path[:1]:
            dx, dy = nx-x, ny-y
            w = max(2, signed_width(dx, dy))
            stream += "11" + bits(w-2, 4) + "1" + bits(dx, w) + bits(dy, w)
            x, y = nx, ny
    xs, ys = zip(*points)
    rect = min(xs), max(xs), min(ys), max(ys)
    w = signed_width(*rect)
    return packed(stream + "000000"), packed(bits(w, 5) + "".join(bits(n, w) for n in rect))


def font_tag():
    shapes, bounds, codes, offsets = bytearray(), bytearray(), bytearray(), bytearray()
    chars = sorted(outlines().items())
    n = len(chars)
    for c, contours in chars:
        shape, rect = glyph(contours)
        offsets.extend(struct.pack("<H", 2*(n+1) + len(shapes)))
        shapes.extend(shape)
        bounds.extend(rect)
        codes.extend(struct.pack("<H", ord(c)))
    offsets.extend(struct.pack("<H", 2*(n+1) + len(shapes)))
    name = FACE.encode() + b"\0"
    # Retain the terminal baseline, descender and leading for mixed-font lines.
    body = (struct.pack("<HBBB", 23, 0x84, 0, len(name)) + name + struct.pack("<H", n) +
            offsets + shapes + codes + struct.pack("<hhh", 17510, 4096, 1024) +
            struct.pack("<h", CELL)*n + bounds + b"\0\0")
    export = struct.pack("<HH", 1, 23) + name
    return (struct.pack("<HI", 75*64 + 63, len(body)) + body +
            struct.pack("<H", 56*64 + len(export)) + export)
