"""Membuat dataset uji carving. Deterministik untuk versi pustaka yang sama."""
import csv, hashlib, io, json, os, random, zlib
from PIL import Image, ImageDraw
from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

rl_config.invariant = 1
SECTOR = 512
ROOT = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(2026)


def picture(label, seed):
    r = random.Random(seed)
    img = Image.new("RGB", (640, 480), (235, 238, 242))
    d = ImageDraw.Draw(img)
    for _ in range(140):
        x, y = r.randrange(600), r.randrange(440)
        d.ellipse([x, y, x + r.randrange(10, 90), y + r.randrange(10, 90)],
                  fill=tuple(r.randrange(256) for _ in range(3)))
    d.rectangle([20, 20, 300, 60], fill="black")
    d.text((32, 34), label, fill="white")
    return img


def encode(img, fmt, **kw):
    buf = io.BytesIO()
    img.save(buf, fmt, **kw)
    return buf.getvalue()


def make_pdf(label):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, pageCompression=1)
    for page in range(1, 4):
        c.setFont("Helvetica-Bold", 18)
        c.drawString(60, 780, f"{label} - halaman {page}")
        c.setFont("Helvetica", 10)
        for i in range(55):
            c.drawString(60, 750 - i * 12, f"Baris {i + 1}: data uji carving nomor {rng.randrange(10**12):012d}")
        c.showPage()
    c.save()
    return buf.getvalue()


def break_signature(blob, n):
    """Nolkan byte awal (magic bytes). Sisa file tidak diubah."""
    return b"\x00" * n + blob[n:], [(0, n)]


def break_png(blob):
    data = bytearray(blob)
    i = data.index(b"IDAT")
    length = int.from_bytes(data[i - 4:i], "big")
    pos = i + 4 + length // 2
    for k in range(pos, pos + 64):
        data[k] ^= 0x5A
    return bytes(data), [(pos, 64)]


def break_jpg(blob):
    data = bytearray(blob)
    scan = data.index(b"\xff\xda")
    pos = scan + (len(data) - scan) // 2
    # marker tidak sah di tengah data terkompresi
    patch = b"\xff\x02" * 32
    data[pos:pos + len(patch)] = patch
    return bytes(data), [(pos, len(patch))]


def break_pdf(blob):
    data = bytearray(blob)
    start = data.index(b"stream\n") + 7
    end = data.index(b"endstream", start)
    pos = start + (end - start) // 3
    n = min(64, end - pos - 4)
    for k in range(pos, pos + n):
        data[k] = 0x21
    return bytes(data), [(pos, n)]


def build():
    png = encode(picture("SAMPLE PNG", 1), "PNG")
    jpg = encode(picture("SAMPLE JPG", 2), "JPEG", quality=90)
    pdf = make_pdf("SAMPLE PDF")
    # file rusak diturunkan dari induk yang BERBEDA agar hash dan isinya tidak tertukar
    png_s = encode(picture("CORRUPT SIGNATURE PNG", 3), "PNG")
    jpg_s = encode(picture("CORRUPT SIGNATURE JPG", 4), "JPEG", quality=90)
    pdf_s = make_pdf("CORRUPT SIGNATURE PDF")
    png_p = encode(picture("CORRUPT PAYLOAD PNG", 5), "PNG")
    jpg_p = encode(picture("CORRUPT PAYLOAD JPG", 6), "JPEG", quality=90)
    pdf_p = make_pdf("CORRUPT PAYLOAD PDF")

    items = [("sample.png", "normal", png, []), ("sample.jpg", "normal", jpg, []),
             ("sample.pdf", "normal", pdf, [])]
    for name, blob, n, original in (("corrupt_signature.png", png_s, 8, png_s),
                                    ("corrupt_signature.jpg", jpg_s, 4, jpg_s),
                                    ("corrupt_signature.pdf", pdf_s, 5, pdf_s)):
        bad, changed = break_signature(blob, n)
        items.append((name, "signature_rusak", bad, changed))
    for name, func, blob in (("corrupt_payload.png", break_png, png_p),
                             ("corrupt_payload.jpg", break_jpg, jpg_p),
                             ("corrupt_payload.pdf", break_pdf, pdf_p)):
        bad, changed = func(blob)
        items.append((name, "payload_rusak", bad, changed))
    return items


def main():
    files_dir = os.path.join(ROOT, "files")
    os.makedirs(files_dir, exist_ok=True)
    filler = lambda n: bytes(rng.randrange(0x20) for _ in range(n))
    image, rows, layout = bytearray(), [], []
    image += filler(2048 * SECTOR)                      # 1 MiB awal
    for name, condition, blob, changed in build():
        with open(os.path.join(files_dir, name), "wb") as fh:
            fh.write(blob)
        offset = len(image)
        image += blob
        image += b"\x00" * (-len(image) % SECTOR)       # slack sektor
        image += filler(rng.randrange(64, 512) * SECTOR)
        digest = hashlib.sha256(blob).hexdigest()
        rows.append({"file": name, "kondisi": condition, "ukuran": len(blob), "sha256": digest})
        layout.append({"file": name, "kondisi": condition, "offset": offset,
                       "offset_hex": f"0x{offset:08X}", "sektor_awal": offset // SECTOR,
                       "ukuran": len(blob), "offset_akhir": offset + len(blob) - 1,
                       "byte_diubah": [{"offset_dalam_file": o, "panjang": n} for o, n in changed]})
    image += b"\x00" * (-len(image) % (1024 * 1024))    # genapkan ke MiB
    with open(os.path.join(ROOT, "evidence.dd"), "wb") as fh:
        fh.write(image)
    with open(os.path.join(ROOT, "ground_truth.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "image_layout.json"), "w") as fh:
        json.dump({"image": "evidence.dd", "ukuran": len(image), "ukuran_sektor": SECTOR,
                   "sha256": hashlib.sha256(image).hexdigest(), "files": layout}, fh, indent=2)
    print(len(image), hashlib.sha256(image).hexdigest())


if __name__ == "__main__":
    main()
