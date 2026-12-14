"""Mengubah hasil ukur berantai (arah + panjang dalam cm) menjadi simpul.csv dan sisi.csv.

    python data/rantai_koordinat.py            # memakai folder data/draf
    python data/rantai_koordinat.py FOLDER     # folder lain berisi titik.csv, rantai.csv, gedung.csv

titik.csv  : id,gedung,lantai,nama,tipe,kapasitas,catatan        (tanpa koordinat)
rantai.csv : id,dari,arah,jarak_cm,catatan                        (satu baris per titik)

Nilai kolom arah:
    timur, barat, utara, selatan : lorong sepanjang jarak_cm dari titik 'dari' (x ke timur, y ke selatan)
    tangga : titik berada tepat di atas/bawah titik 'dari'; jarak_cm = panjang tempuh tangga
    luar   : titik awal gedung lain (koordinat mulai lagi dari 0,0); jarak_cm = panjang jalur luar
    (kosong, kolom 'dari' juga kosong) : titik awal, koordinat (0,0)
"""
import csv
import json
import re
import sys
from pathlib import Path

import denah_tools

ARAH = {"timur": (1, 0), "barat": (-1, 0), "selatan": (0, 1), "utara": (0, -1)}
JENIS_SISI = {**{a: "lorong" for a in ARAH}, "tangga": "tangga", "luar": "jalur_luar"}


def hitung(titik: list, rantai: list):
    """Mengembalikan (koordinat {id: (x, y)}, daftar_sisi, daftar_galat)."""
    galat, baris, koordinat, sisi = [], {}, {}, []
    id_titik = [t["id"] for t in titik]
    for r in rantai:
        if r["id"] in baris:
            galat.append(f"rantai.csv: {r['id']} ditulis dua kali.")
        elif r["id"] not in id_titik:
            galat.append(f"rantai.csv: {r['id']} tidak ada di titik.csv.")
        baris[r["id"]] = r
    galat += [f"rantai.csv: belum ada baris untuk {i}." for i in id_titik if i not in baris]

    antre = [r for i, r in baris.items() if i in id_titik]
    while antre:
        tertunda = []
        for r in antre:                          # urutan baris bebas: tunggu sampai titik 'dari' dihitung
            dari, arah, teks = r.get("dari", ""), r.get("arah", "").lower(), r.get("jarak_cm", "")
            if not dari:
                koordinat[r["id"]] = (0.0, 0.0)
                continue
            if dari not in koordinat:
                tertunda.append(r)
                continue
            if arah not in JENIS_SISI:
                galat.append(f"rantai.csv {r['id']}: arah '{arah}' tidak dikenal (pilih: {', '.join(JENIS_SISI)}).")
                continue
            if not re.fullmatch(r"\d+", teks) or int(teks) <= 0:
                galat.append(f"rantai.csv {r['id']}: jarak_cm '{teks}' harus bilangan cm bulat > 0, tanpa titik ribuan.")
                continue
            meter = int(teks) / 100
            x, y = koordinat[dari]
            if arah in ARAH:
                dx, dy = ARAH[arah]
                koordinat[r["id"]] = (round(x + dx * meter, 2), round(y + dy * meter, 2))
            else:
                koordinat[r["id"]] = (x, y) if arah == "tangga" else (0.0, 0.0)
            sisi.append({"asal": dari, "tujuan": r["id"], "jarak_m": f"{meter:g}", "tipe": JENIS_SISI[arah],
                         "jumlah_anak_tangga": "", "kemiringan": "", "hambatan": "", "catatan": r.get("catatan", "")})
        if len(tertunda) == len(antre):          # tidak ada kemajuan: rantai putus atau berputar
            galat += [f"rantai.csv {r['id']}: titik '{r['dari']}' tidak bisa dihitung (tidak ada atau rantai berputar)."
                      for r in tertunda]
            break
        antre = tertunda
    return koordinat, sisi, galat


def _tulis(path: Path, kolom: list, baris: list) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        tulis = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
        tulis.writeheader()
        tulis.writerows(baris)


def jalankan(folder) -> int:
    folder = Path(folder).resolve()
    if folder == Path(__file__).resolve().parent:
        print("Ditolak: folder data/ berisi data survei utama. Pakai folder terpisah, mis. data/draf.")
        return 1
    asal_folder, denah_tools.DIR = denah_tools.DIR, folder
    try:
        titik, rantai = denah_tools.baca("titik.csv"), denah_tools.baca("rantai.csv")
        koordinat, sisi, galat = hitung(titik, rantai)
        if galat:
            for g in galat:
                print("GALAT      :", g)
            return 1
        for t in titik:
            t["x_m"], t["y_m"] = (f"{v:g}" for v in koordinat[t["id"]])
        _tulis(folder / "simpul.csv", ["id", "gedung", "lantai", "nama", "tipe", "kapasitas", "x_m", "y_m", "catatan"], titik)
        _tulis(folder / "sisi.csv", ["asal", "tujuan", "jarak_m", "tipe", "jumlah_anak_tangga", "kemiringan", "hambatan", "catatan"], sisi)
        data, galat, peringatan = denah_tools.bangun()
        for p in peringatan:
            print("PERINGATAN :", p)
        if galat:
            for g in galat:
                print("GALAT      :", g)
            return 1
        (folder / "denah.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "denah_preview.html").write_text(denah_tools.gambar(data), encoding="utf-8")
        return denah_tools.laporkan(data)
    finally:
        denah_tools.DIR = asal_folder


if __name__ == "__main__":
    sys.exit(jalankan(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "draf"))
