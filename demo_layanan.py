"""Demo layanan: lapor fasilitas, statistik, dan ekspor. Jalankan: python demo_layanan.py"""
from pathlib import Path

from navigator import EksporCSV, EksporTeks, LaporanFasilitas, PemuatDenah, PencariRute, Ramp, RuteKursiRoda, Statistik

graf = PemuatDenah().muat("data/denah.json")
pencari, laporan, statistik = PencariRute(graf), LaporanFasilitas(), Statistik()
profil, tujuan = RuteKursiRoda(), graf.ambil_simpul("K10-1-R101")


def cari():
    hasil = pencari.cari("K10-1-PM", tujuan, profil)
    statistik.catat(hasil, tujuan)
    print("  ", hasil.ringkasan())
    return hasil


print("1) Rute normal untuk Kursi Roda"); hasil = cari()
ramp = next(s for s in graf.daftar_sisi() if isinstance(s, Ramp))
print("2) Ramp masuk dilaporkan rusak"); laporan.lapor(ramp, "Ramp tertutup"); cari()
print("   laporan aktif:", [(r['asal'], r['tujuan'], r['alasan']) for r in laporan.daftar_aktif()])
print("3) Ramp diperbaiki"); laporan.perbaiki(ramp); hasil = cari()

print("4) Statistik")
print(f"   jumlah rute dicari: {statistik.jumlah_rute} (gagal: {statistik.jumlah_gagal})")
for id_, nama, jumlah in statistik.ruangan_terpopuler():
    print(f"   ruangan terpopuler: {nama} ({id_}) = {jumlah}x")

print("5) Ekspor")
Path("keluaran").mkdir(exist_ok=True)
for pengekspor, nama in ((EksporCSV(), "keluaran/rute_contoh.csv"), (EksporTeks(), "keluaran/rute_contoh.txt")):
    print("   ditulis:", pengekspor.ekspor(hasil, nama))
