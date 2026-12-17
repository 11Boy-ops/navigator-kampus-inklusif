"""Demo singkat model denah (untuk memastikan data terbaca dan sebagai bahan presentasi).
Jalankan dari folder proyek: python demo_model.py"""
from collections import Counter

from navigator import PemuatDenah, Ramp

graf = PemuatDenah().muat("data/denah.json")
print(f"Terbaca {len(graf.daftar_simpul())} simpul dan {len(graf.daftar_sisi())} sisi.\n")

print("Jumlah simpul per gedung dan lantai:")
per_lantai = Counter((s.gedung, s.lantai) for s in graf.daftar_simpul())
for (gedung, lantai), jumlah in sorted(per_lantai.items()):
    print(f"  {gedung:<5} lantai {lantai}: {jumlah} simpul")

print("\nContoh simpul (10 pertama):")
for s in graf.daftar_simpul()[:10]:
    print(f"  {s.id:<12} {s.jenis():<15} lantai {s.lantai}  {s.nama}")

titik = graf.ambil_simpul("K10-1-AL")            # Area Luar K10: titik tepat sebelum ramp masuk gedung
print(f"\nTetangga {titik.nama}:")
for sisi in graf.tetangga(titik):
    print(f"  -> {sisi.simpul_lain(titik).nama:<20} {type(sisi).__name__:<10} {sisi.jarak_m:>5.1f} m  "
          f"kursi roda: {'ya' if sisi.ramah_kursi_roda() else 'tidak'}  waktu: {sisi.waktu_tempuh():.0f} dtk")

print("\nSimulasi laporan: ramp ditandai rusak")
ramp = next(s for s in graf.tetangga(titik) if isinstance(s, Ramp))
ramp.tandai_rusak("tertutup material bangunan")
print(f"  {ramp} -> bisa dilewati? {ramp.bisa_dilewati()} ({ramp.alasan_rusak})")
