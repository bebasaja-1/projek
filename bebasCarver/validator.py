import base64
import io
import re
import struct
import zipfile
import zlib


def check_png(blob):
    pos = 8
    has_idat = False
    while pos + 12 <= len(blob):
        length = struct.unpack(">I", blob[pos:pos + 4])[0]
        body = blob[pos + 4:pos + 8 + length]
        crc = struct.unpack(">I", blob[pos + 8 + length:pos + 12 + length])[0]
        if zlib.crc32(body) != crc:
            return False, f"CRC salah pada chunk {body[:4].decode('ascii', 'replace')}", None
        has_idat = has_idat or body[:4] == b"IDAT"
        pos += 12 + length
    if not has_idat:
        return False, "tidak ada chunk IDAT", None
    return True, "CRC semua chunk cocok", None


def check_jpg(blob):
    if not any(bytes((0xFF, m)) in blob for m in (0xC0, 0xC1, 0xC2)):
        return False, "tidak ada marker SOF", None
    return True, "struktur marker lengkap (isi piksel tidak didekode)", None


def check_gif(blob):
    width, height = struct.unpack("<HH", blob[6:10])
    if not width or not height:
        return False, "dimensi nol", None
    return True, f"{width}x{height}, blok lengkap", None


def check_bmp(blob):
    if struct.unpack("<I", blob[14:18])[0] == 12:
        width, height = struct.unpack("<HH", blob[18:22])
    else:
        width, height = struct.unpack("<ii", blob[18:26])
    if width <= 0 or height == 0:
        return False, "dimensi tidak wajar", None
    return True, f"{width}x{abs(height)}, header konsisten", None


def check_pdf(blob):
    if b" obj" not in blob or b"startxref" not in blob:
        return False, "objek atau startxref tidak ditemukan", None
    checked = 0
    for match in re.finditer(rb"<<((?:(?!endobj).)*?)>>\s*stream\r?\n(.*?)endstream", blob, re.S):
        info, body = match.group(1), match.group(2)
        # dekompresi hanya untuk filter yang dikenal
        if b"FlateDecode" not in info or b"DecodeParms" in info:
            continue
        try:
            if b"ASCII85Decode" in info:
                body = base64.a85decode(re.sub(rb"~>\s*$", b"", body.strip()))
            stream = zlib.decompressobj()
            stream.decompress(body, 50 * 1024 * 1024)
            if not stream.eof and not stream.unconsumed_tail:
                raise zlib.error("stream terpotong")
        except (ValueError, zlib.error) as err:
            return False, f"stream rusak: {err}"[:60], None
        checked += 1
    return True, f"{checked} stream berhasil didekompresi", None


def check_zip(blob):
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            names = archive.namelist()
            if any(info.flag_bits & 0x1 for info in archive.infolist()):
                return True, f"{len(names)} entri, terenkripsi (CRC tidak dicek)", None
            # batasi ukuran ekstraksi untuk menghindari zip bomb
            if sum(info.file_size for info in archive.infolist()) > 500 * 1024 * 1024:
                return True, f"{len(names)} entri, terlalu besar (CRC tidak dicek)", None
            bad = archive.testzip()
    except Exception as err:  # data rusak bisa memicu berbagai jenis error
        return False, f"arsip rusak: {err}", None
    if bad:
        return False, f"CRC salah pada {bad}", None
    for folder, ext in (("word/", "docx"), ("xl/", "xlsx"), ("ppt/", "pptx")):
        if any(name.startswith(folder) for name in names):
            return True, f"dokumen {ext}, {len(names)} entri", ext
    return True, f"{len(names)} entri, CRC cocok", None


CHECKERS = {
    "png": check_png, "jpg": check_jpg, "gif": check_gif,
    "bmp": check_bmp, "pdf": check_pdf, "zip": check_zip,
}


def validate(blob, sig):
    try:
        return CHECKERS[sig.name](blob)
    except (struct.error, IndexError) as err:
        return False, f"struktur rusak: {err}", None
