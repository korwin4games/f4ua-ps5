"""Read and rebuild the display tags of the pinned Fallout 4 Scaleform movies."""
import struct
import zlib


def rect_end(data, pos):
    return pos + (5 + 4 * (data[pos] >> 3) + 7) // 8


def movie_data(movie):
    if movie[:3] == b"CWS":
        data = zlib.decompress(movie[8:])
    elif movie[:3] == b"FWS":
        data = movie[8:]
    else:
        raise ValueError("unexpected Scaleform compression")
    if len(data) + 8 != struct.unpack_from("<I", movie, 4)[0]:
        raise ValueError("invalid Scaleform length")
    return data


def tags(data, start=0):
    pos = start
    while pos < len(data):
        start = pos
        header, = struct.unpack_from("<H", data, pos)
        pos += 2
        kind, size = divmod(header, 64)
        if size == 63:
            size, = struct.unpack_from("<I", data, pos)
            pos += 4
        end = pos + size
        if end > len(data):
            raise ValueError("truncated SWF tag")
        yield kind, data[pos:end], data[start:end]
        pos = end


def transform(movie, edit, *, definitions=b"", before_tag=82):
    data = movie_data(movie)

    def visit(stream, parent):
        result = bytearray()
        inserted = False
        for kind, body, raw in tags(stream):
            if definitions and not inserted and parent is None and kind == before_tag:
                result.extend(definitions)
                inserted = True
            if kind == 39:
                new = body[:4] + visit(body[4:], int.from_bytes(body[:2], "little"))
            else:
                new = edit(kind, body, parent)
            if new is None:
                continue
            if isinstance(new, tuple):
                replacement_kind, new = new
                result.extend(struct.pack("<HI", replacement_kind * 64 + 63, len(new)) + new)
            elif new == body:
                result.extend(raw)
            else:
                result.extend(struct.pack("<HI", kind * 64 + 63, len(new)))
                result.extend(new)
        return result

    start = rect_end(data, 0) + 4
    out = data[:start] + visit(data[start:], None)
    return b"CWS" + movie[3:4] + struct.pack("<I", 8 + len(out)) + zlib.compress(out, 9)
