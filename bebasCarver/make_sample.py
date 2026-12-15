import io
import os
import random
import struct
import zipfile
import zlib


def make_png():
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    rows = b"".join(b"\x00" + b"\xff\x00\x00" * 16 for _ in range(16))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def make_jpg():
    """JPEG abu-abu 8x8 minimal."""
    def segment(marker, body):
        return bytes((0xFF, marker)) + struct.pack(">H", len(body) + 2) + body
    huffman = bytes([1] + [0] * 15 + [0])
    return (b"\xff\xd8"
            + segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
            + segment(0xDB, b"\x00" + b"\x10" * 64)
            + segment(0xC0, b"\x08\x00\x08\x00\x08\x01\x01\x11\x00")
            + segment(0xC4, b"\x00" + huffman)
            + segment(0xC4, b"\x10" + huffman)
            + segment(0xDA, b"\x01\x01\x00\x00\x3f\x00")
            + b"\x3f\xff\xd9")


def make_gif():
    return (b"GIF89a\x01\x00\x01\x00\x80\x00\x00" + b"\x00\x00\x00\xff\xff\xff"
            + b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00" + b"\x02\x02\x44\x01\x00" + b"\x3b")


def make_bmp():
    pixels = (b"\x00\x00\xff" * 2 + b"\x00\x00") * 2          # 2x2, tiap baris 6 byte + 2 padding
    header = struct.pack("<2sIII", b"BM", 54 + len(pixels), 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, 2, 2, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return header + dib + pixels


def make_pdf():
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>"]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 4\n0000000000 65535 f \n"
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % xref


def make_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in files.items():
            archive.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), body,
                             compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def samples():
    """Daftar (label, bytes, status yang diharapkan)."""
    png = make_png()
    broken = bytearray(png)
    broken[png.index(b"IDAT") + 6] ^= 0xFF      # rusak satu byte di dalam IDAT
    return [
        ("jpg", make_jpg(), "VALID"),
        ("png", png, "VALID"),
        ("gif", make_gif(), "VALID"),
        ("bmp", make_bmp(), "VALID"),
        ("pdf", make_pdf(), "VALID"),
        ("zip", make_zip({"catatan.txt": "data rahasia contoh\n" * 20}), "VALID"),
        ("docx", make_zip({"[Content_Types].xml": "<Types/>", "word/document.xml": "<doc/>"}), "VALID"),
        ("png rusak", bytes(broken), "RUSAK"),
        ("png terpotong", png[:40], "DITOLAK"),
    ]


def build(path):
    rng = random.Random(1234)                   # hasil selalu sama
    # byte 0x00-0x1F saja, agar data pengisi tidak membentuk header palsu
    filler = lambda n: bytes(rng.randrange(0x20) for _ in range(n))
    image = bytearray()
    for _, blob, _ in samples():
        image += filler(rng.randrange(1500, 4000))
        image += b"\x00" * (-len(image) % 512)  # rata sektor
        image += blob
    image += filler(4096)
    image += b"\x00" * (-len(image) % 512)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(image)
    return len(image)


if __name__ == "__main__":
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "evidence.dd")
    print(f"{target} dibuat ({build(target)} byte)")
