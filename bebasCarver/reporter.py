import csv
import json
import os

FIELDS = ["no", "tipe", "offset", "offset_hex", "ukuran", "status",
          "keterangan", "file", "sha256"]


def write_reports(outdir, meta, records):
    csv_path = os.path.join(outdir, "report.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)

    json_path = os.path.join(outdir, "report.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump({"meta": meta, "hasil": records}, fh, indent=2, ensure_ascii=False)
    return csv_path, json_path


def print_summary(records):
    print(f"\n{'No':>3}  {'Tipe':<5} {'Offset':>10} {'Ukuran':>9}  {'Status':<8} Keterangan")
    print("-" * 78)
    for r in records:
        print(f"{r['no']:>3}  {r['tipe']:<5} {r['offset_hex']:>10} {r['ukuran']:>9}  "
              f"{r['status']:<10} {r['keterangan']}")
    count = {s: sum(r["status"] == s for r in records) for s in ("VALID", "DIPULIHKAN", "RUSAK", "DITOLAK")}
    print(f"\nValid: {count['VALID']}  Dipulihkan: {count['DIPULIHKAN']}  Rusak: {count['RUSAK']}  Ditolak: {count['DITOLAK']}")
