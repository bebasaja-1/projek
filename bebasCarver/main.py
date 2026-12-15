import argparse
import hashlib
import mmap
import os
import sys
from datetime import datetime

from extractor import extract, salvage_jpg
from repair import candidates
from reporter import print_summary, write_reports
from scanner import scan
from signatures import SIGNATURES
from validator import validate


def parse_args():
    p = argparse.ArgumentParser(description="MiniCarver - file carving dari raw image")
    p.add_argument("image", help="path image, misalnya samples/evidence.dd")
    p.add_argument("-o", "--output", default="results", help="folder hasil")
    p.add_argument("-t", "--types", nargs="+", choices=SIGNATURES, default=list(SIGNATURES),
                   help="tipe file yang dicari")
    p.add_argument("--nested", action="store_true",
                   help="ambil juga file yang tertanam di dalam file lain")
    p.add_argument("--max-size", type=int, metavar="MB", help="batas ukuran per file")
    p.add_argument("--pulihkan", action="store_true",
                   help="cari juga file dengan header rusak (header direkonstruksi)")
    return p.parse_args()


def carve(data, args, outdir):
    signatures = [SIGNATURES[name] for name in args.types]
    max_size = args.max_size * 1024 * 1024 if args.max_size else None
    records = []
    covered_until = 0  

    hits = [(offset, sig, None) for offset, sig in scan(data, signatures)]
    if args.pulihkan:
        hits += [(offset, SIGNATURES[name], header)
                 for offset, name, header in candidates(data, args.types)]
    hits.sort(key=lambda hit: hit[0])

    for offset, sig, header in hits:
        inside = offset < covered_until
        if inside and not args.nested:
            continue

        source, start = data, offset
        if header:
            source = bytearray(data[offset:offset + (max_size or sig.max_size)])
            source[:len(header)] = header
            start = 0
        blob = extract(source, start, sig, max_size)
        salvaged = False
        if blob is None and sig.name == "jpg":
            blob = salvage_jpg(source, start, sig, max_size)
            salvaged = blob is not None
        if blob is not None:
            blob = bytes(blob)
        record = {"tipe": sig.name, "offset": offset, "offset_hex": f"0x{offset:08X}",
                  "ukuran": 0, "status": "DITOLAK",
                  "keterangan": "struktur tidak lengkap / terpotong",
                  "file": "", "sha256": ""}

        if blob is None:
            if sig.name == "bmp" or (sig.name == "zip" and inside):
                continue
        else:
            valid, note, new_ext = validate(blob, sig)
            if salvaged:
                valid, note = False, "struktur rusak, diambil sampai FF D9"
            ext = new_ext or sig.ext
            relpath = os.path.join(ext, f"{offset:010d}.{ext}")
            status = "VALID" if valid else "RUSAK"
            if header:
                status = "DIPULIHKAN" if valid else "RUSAK"
                note = f"header direkonstruksi; {note}"
            if status != "VALID":
                relpath = os.path.join(status.lower(), f"{offset:010d}.{ext}")
            target = os.path.join(outdir, relpath)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(blob)
            record.update(tipe=ext, ukuran=len(blob), status=status,
                          keterangan=note, file=relpath,
                          sha256=hashlib.sha256(blob).hexdigest())
            if valid:
                covered_until = max(covered_until, offset + len(blob))

        record["no"] = len(records) + 1
        records.append(record)
    return records


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    args = parse_args()
    if not os.path.isfile(args.image):
        sys.exit(f"Image tidak ditemukan: {args.image}")
    if os.path.getsize(args.image) == 0:
        sys.exit("Image kosong.")

    # Setiap eksekusi memakai folder baru agar bukti lama tidak tertimpa
    started = datetime.now()
    outdir = os.path.join(args.output, started.strftime("run_%Y%m%d_%H%M%S_%f"))
    os.makedirs(outdir)

    print(f"[*] Image  : {args.image}")
    image_hash = sha256_file(args.image)
    print(f"[*] SHA-256: {image_hash}")

    with open(args.image, "rb") as fh:      # image hanya dibuka untuk dibaca
        with mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as data:
            records = carve(data, args, outdir)

    unchanged = sha256_file(args.image) == image_hash
    meta = {"image": os.path.abspath(args.image), "ukuran": os.path.getsize(args.image),
            "sha256": image_hash, "image_tidak_berubah": unchanged,
            "waktu_mulai": started.astimezone().isoformat(timespec="seconds")}
    write_reports(outdir, meta, records)
    print_summary(records)
    print(f"[*] Image tidak berubah: {'ya' if unchanged else 'TIDAK'}")
    print(f"[*] Hasil & laporan  : {outdir}")


if __name__ == "__main__":
    main()
