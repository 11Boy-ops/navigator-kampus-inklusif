"""Menggabungkan data per gedung menjadi satu denah.

    python data/gabung_denah.py                          # data/draf_luar + draf_k10 + draf_k02 + data/penghubung.csv
    python data/gabung_denah.py HASIL SUMBER1 SUMBER2    # folder lain

Tiap folder sumber berisi gedung.csv, simpul.csv, sisi.csv (hasil survei satu gedung).
data/penghubung.csv berisi sisi antar gedung (tipe jalur_luar), kolomnya sama dengan sisi.csv.
Hasil (gedung.csv, simpul.csv, sisi.csv, denah.json, denah_preview.html, daftar_estimasi.csv) ditulis ke folder HASIL,
default data/draf_gabungan. Folder data/ utama tidak diubah.
"""
import csv
import json
import sys
from pathlib import Path

import denah_tools

DATA = Path(__file__).resolve().parent


def _baca_mentah(path: Path) -> tuple:
    """Membaca CSV apa adanya (judul kolom, baris) tanpa mengubah isinya. Mengenali pemisah ',' maupun ';'."""
    teks = path.read_text(encoding="utf-8-sig")
    pemisah = ";" if teks.splitlines()[0].count(";") > teks.splitlines()[0].count(",") else ","
    baris = list(csv.DictReader(teks.splitlines(), delimiter=pemisah))
    return list(baris[0].keys()) if baris else teks.splitlines()[0].split(pemisah), baris


def gabungkan(sumber: list, penghubung: Path = None) -> tuple:
    """Mengembalikan (hasil {nama_file: (kolom, baris)}, daftar_galat)."""
    galat, hasil = [], {}
    for nama in ("gedung.csv", "simpul.csv", "sisi.csv"):
        kolom, semua = None, []
        for folder in map(Path, sumber):
            if not (folder / nama).exists():
                galat.append(f"{folder / nama} tidak ditemukan.")
                continue
            k, baris = _baca_mentah(folder / nama)
            if kolom is not None and k != kolom:
                galat.append(f"Judul kolom {folder / nama} berbeda dari sumber pertama.")
            kolom = kolom or k
            semua += baris
        if nama == "sisi.csv" and penghubung and Path(penghubung).exists():
            semua += _baca_mentah(Path(penghubung))[1]
        hasil[nama] = (kolom, semua)
    for nama, kunci in (("gedung.csv", "kode"), ("simpul.csv", "id")):
        if hasil[nama][0] and kunci in hasil[nama][0]:
            ganda = {b[kunci] for i, b in enumerate(hasil[nama][1]) if b[kunci] in {x[kunci] for x in hasil[nama][1][:i]}}
            galat += [f"{kunci} ganda di {nama}: {g}" for g in sorted(ganda)]
    return hasil, galat


KATA_BELUM_PASTI = ("ESTIMASI", "ASUMSI", "BELUM")


def daftar_belum_pasti(hasil: dict) -> list:
    """Daftar tugas survei: baris simpul dan sisi yang catatannya menandai estimasi, asumsi, atau belum diukur.
    Baris dengan catatan yang sama digabung (jumlah dan contoh) agar daftarnya ringkas."""
    kelompok = {}
    for berkas, kunci in (("simpul.csv", lambda b: b["id"]), ("sisi.csv", lambda b: f"{b['asal']} - {b['tujuan']}")):
        for b in hasil[berkas][1]:
            if any(k in (b.get("catatan") or "").upper() for k in KATA_BELUM_PASTI):
                kelompok.setdefault((berkas, b["catatan"]), []).append(kunci(b))
    return [{"berkas": berkas, "jumlah": len(baris), "contoh": "; ".join(baris[:3]) + (" ..." if len(baris) > 3 else ""),
             "catatan": catatan} for (berkas, catatan), baris in kelompok.items()]


def jalankan(folder_hasil, sumber, penghubung) -> int:
    folder_hasil = Path(folder_hasil).resolve()
    if folder_hasil == DATA:
        print("Ditolak: folder data/ berisi data utama. Pakai folder terpisah, mis. data/draf_gabungan.")
        return 1
    hasil, galat = gabungkan(sumber, penghubung)
    if galat:
        for g in galat:
            print("GALAT      :", g)
        return 1
    folder_hasil.mkdir(parents=True, exist_ok=True)
    for nama, (kolom, baris) in hasil.items():
        with (folder_hasil / nama).open("w", encoding="utf-8-sig", newline="") as f:
            tulis = csv.DictWriter(f, fieldnames=kolom)
            tulis.writeheader()
            tulis.writerows(baris)
    belum = daftar_belum_pasti(hasil)
    with (folder_hasil / "daftar_estimasi.csv").open("w", encoding="utf-8-sig", newline="") as f:
        tulis = csv.DictWriter(f, fieldnames=["berkas", "jumlah", "contoh", "catatan"])
        tulis.writeheader()
        tulis.writerows(belum)
    print(f"Masih estimasi/asumsi/belum diukur: {sum(b['jumlah'] for b in belum)} baris dalam {len(belum)} kelompok (lihat daftar_estimasi.csv)")
    asal, denah_tools.DIR = denah_tools.DIR, folder_hasil
    try:
        data, galat, peringatan = denah_tools.bangun()
        for p in peringatan:
            print("PERINGATAN :", p)
        if galat:
            for g in galat:
                print("GALAT      :", g)
            return 1
        (folder_hasil / "denah.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder_hasil / "denah_preview.html").write_text(denah_tools.gambar(data), encoding="utf-8")
        return denah_tools.laporkan(data)
    finally:
        denah_tools.DIR = asal


if __name__ == "__main__":
    argumen = sys.argv[1:]
    if argumen:
        sys.exit(jalankan(argumen[0], argumen[1:], None))
    sys.exit(jalankan(DATA / "draf_gabungan", [DATA / "draf_luar", DATA / "draf_k10", DATA / "draf_k02"], DATA / "penghubung.csv"))
