"""Demo pencarian rute di terminal. Contoh pemakaian:
    python demo_rute.py                                   (rute contoh)
    python demo_rute.py K10-1-PM K10-2-R201 --hujan       (ID simpul dari data/denah.json)
"""
import argparse

from navigator import PemuatDenah, PencariRute, semua_strategi

p = argparse.ArgumentParser(description="Cari rute pada denah untuk semua profil.")
p.add_argument("asal", nargs="?", default="K10-1-PM")
p.add_argument("tujuan", nargs="?", default="K10-2-R201")
p.add_argument("--hujan", action="store_true", help="aktifkan mode hujan")
p.add_argument("--data", default="data/denah.json")
a = p.parse_args()

graf = PemuatDenah().muat(a.data)
pencari = PencariRute(graf)
print(f"Rute {a.asal} -> {a.tujuan}" + (" (mode hujan)" if a.hujan else ""))
for strategi in semua_strategi():
    hasil = pencari.cari(a.asal, a.tujuan, strategi, hujan=a.hujan)
    print(f"\n[{strategi.nama()}] {hasil.ringkasan()}")
    for i, langkah in enumerate(hasil.langkah(), 1):
        print(f"   {i}. {langkah}")
