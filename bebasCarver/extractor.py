import re
import struct


def end_jpg(data, start, limit):
    pos = start + 2                               # lewati SOI (FF D8)
    seen_scan = False
    while pos + 2 <= limit:
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker == 0xFF:                        # byte pengisi
            pos += 1
            continue
        if marker == 0xD9:                        # EOI
            return pos + 2 if seen_scan else None
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker in (0x00, 0xD8) or pos + 4 > limit:
            return None
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            return None
        pos += 2 + length
        if marker == 0xDA:                        # data terkompresi setelah SOS
            seen_scan = True
            while True:
                pos = data.find(b"\xff", pos, limit)
                if pos == -1 or pos + 1 >= limit:
                    return None
                nxt = data[pos + 1]
                if nxt == 0x00 or 0xD0 <= nxt <= 0xD7:
                    pos += 2
                elif nxt == 0xFF:
                    pos += 1
                else:
                    break                         # marker baru
    return None


def end_png(data, start, limit):
    pos = start + 8
    first = True
    while pos + 12 <= limit:
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        if not ctype.isalpha() or (first and ctype != b"IHDR"):
            return None
        first = False
        pos += 12 + length                        # panjang + tipe + data + CRC
        if pos > limit:
            return None
        if ctype == b"IEND":
            return pos
    return None


def _skip_sub_blocks(data, pos, limit):
    while pos < limit:
        size = data[pos]
        pos += 1 + size
        if size == 0:
            return pos
    return None


def end_gif(data, start, limit):
    if start + 13 > limit:
        return None
    flags = data[start + 10]
    pos = start + 13
    if flags & 0x80:                              # global color table
        pos += 3 * (2 << (flags & 0x07))
    while pos is not None and pos < limit:
        block = data[pos]
        if block == 0x3B:                         # trailer
            return pos + 1
        if block == 0x21:                         # extension
            pos = _skip_sub_blocks(data, pos + 2, limit)
        elif block == 0x2C:                       # image descriptor
            if pos + 10 > limit:
                return None
            flags = data[pos + 9]
            pos += 10
            if flags & 0x80:                      # local color table
                pos += 3 * (2 << (flags & 0x07))
            pos = _skip_sub_blocks(data, pos + 1, limit)
        else:
            return None
    return None


def end_bmp(data, start, limit):
    if start + 30 > limit:
        return None
    size, reserved, pixel_offset, dib = struct.unpack("<IIII", data[start + 2:start + 18])
    # "BM" hanya 2 byte, jadi header diperiksa ketat untuk menekan false positive
    if reserved != 0 or dib not in (12, 40, 52, 56, 108, 124):
        return None
    if not (14 + dib <= pixel_offset < size) or start + size > limit:
        return None
    return start + size


def end_pdf(data, start, limit):
    """Hanya terima %%EOF yang startxref-nya menunjuk ke xref milik file ini.

    %%EOF milik file lain (misalnya PDF yang header-nya rusak) ditolak.
    """
    nxt = data.find(b"%PDF-", start + 5, limit)
    stop = limit if nxt == -1 else nxt
    end = first = None
    pos = data.find(b"%%EOF", start, stop)
    while pos != -1:
        here = pos + 5
        if data[here:here + 2] == b"\r\n":
            here += 2
        elif data[here:here + 1] in (b"\r", b"\n"):
            here += 1
        first = first or here
        match = re.search(rb"startxref\s+(\d+)\s+$", data[max(start, pos - 40):pos])
        target = start + int(match.group(1)) if match else -1
        consistent = (start < target < pos and (end is None or target >= end)
                      and re.match(rb"xref|\d+ \d+ obj", data[target:target + 24]))
        if consistent:
            end = here
        elif end is not None:
            break
        pos = data.find(b"%%EOF", pos + 5, stop)
    return end or first


def end_zip(data, start, limit):
    pos = data.find(b"PK\x05\x06", start, limit)  # End of Central Directory
    while pos != -1 and pos + 22 <= limit:
        cd_size, cd_offset, comment = struct.unpack("<IIH", data[pos + 12:pos + 22])
        # EOCD yang benar harus menunjuk balik tepat ke awal arsip ini
        if pos - cd_size - cd_offset == start:
            end = pos + 22 + comment
            return end if end <= limit else None
        pos = data.find(b"PK\x05\x06", pos + 1, limit)
    return None


END_FINDERS = {
    "jpg": end_jpg, "png": end_png, "gif": end_gif,
    "bmp": end_bmp, "pdf": end_pdf, "zip": end_zip,
}


def extract(data, offset, sig, max_size=None):
    """Kembalikan bytes file hasil carving, atau None."""
    limit = min(len(data), offset + (max_size or sig.max_size))
    end = END_FINDERS[sig.name](data, offset, limit)
    return None if end is None else data[offset:end]


def salvage_jpg(data, offset, sig, max_size=None):
    """JPEG yang strukturnya rusak: ambil sampai FF D9 pertama setelah SOS."""
    limit = min(len(data), offset + (max_size or sig.max_size))
    nxt = data.find(b"\xff\xd8\xff", offset + 3, limit)
    sos = data.find(b"\xff\xda", offset, limit if nxt == -1 else nxt)
    if sos == -1:
        return None
    eoi = data.find(b"\xff\xd9", sos, limit if nxt == -1 else nxt)
    return None if eoi == -1 else data[offset:eoi + 2]
