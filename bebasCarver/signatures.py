from dataclasses import dataclass
MB = 1024 * 1024


@dataclass(frozen=True)
class Signature:
    name: str                 # nama tipe, sekaligus nama subfolder hasil
    ext: str                  # ekstensi file keluaran
    headers: tuple            # satu atau beberapa magic bytes di awal file
    max_size: int             # batas ukuran agar carving tidak kebablasan


SIGNATURES = {
    "jpg": Signature("jpg", "jpg", (b"\xff\xd8\xff",), 30 * MB),
    "png": Signature("png", "png", (b"\x89PNG\r\n\x1a\n",), 30 * MB),
    "gif": Signature("gif", "gif", (b"GIF87a", b"GIF89a"), 20 * MB),
    "bmp": Signature("bmp", "bmp", (b"BM",), 50 * MB),
    "pdf": Signature("pdf", "pdf", (b"%PDF-",), 100 * MB),
    # zip juga mencakup docx, xlsx, dan pptx
    "zip": Signature("zip", "zip", (b"PK\x03\x04",), 200 * MB),
}
