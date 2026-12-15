import re
import struct
import zlib

PNG = b"\x89PNG\r\n\x1a\n"
JPG = b"\xff\xd8\xff\xe0"
PDF = b"%PDF-"


def _positions(data, needle):
    pos = data.find(needle)
    while pos != -1:
        yield pos
        pos = data.find(needle, pos + 1)


def png_candidates(data):
    for pos in _positions(data, b"IHDR"):
        start = pos - 12
        if start < 0 or data[pos - 4:pos] != b"\x00\x00\x00\x0d" or pos + 21 > len(data):
            continue
        crc = struct.unpack(">I", data[pos + 17:pos + 21])[0]
        if data[start:start + 8] != PNG and zlib.crc32(data[pos:pos + 17]) == crc:
            yield start, "png", PNG


def jpg_candidates(data):
    # hanya JPEG JFIF: segmen APP0 sepanjang 16 byte dengan teks "JFIF"
    for pos in _positions(data, b"JFIF\x00"):
        start = pos - 6
        if start >= 0 and data[pos - 2:pos] == b"\x00\x10" and data[start:start + 4] != JPG:
            yield start, "jpg", JPG


def pdf_candidates(data):
    # startxref menyimpan posisi "xref" relatif terhadap awal file,
    # sehingga awal file bisa dihitung mundur dari trailer
    seen = set()
    for eof in _positions(data, b"%%EOF"):
        tail = data[max(0, eof - 40):eof]
        match = re.search(rb"startxref\s+(\d+)\s+$", tail)
        if not match:
            continue
        marker = max(0, eof - 40) + match.start()
        xref = data.rfind(b"\nxref", max(0, marker - 1024 * 1024), marker)
        if xref == -1:
            continue
        start = xref + 1 - int(match.group(1))
        if start < 0 or start in seen or data[start:start + 5] == PDF:
            continue
        if re.match(rb"\d\.\d", data[start + 5:start + 8]):
            seen.add(start)
            yield start, "pdf", PDF


def candidates(data, types):
    finders = {"png": png_candidates, "jpg": jpg_candidates, "pdf": pdf_candidates}
    for name, finder in finders.items():
        if name in types:
            yield from finder(data)
