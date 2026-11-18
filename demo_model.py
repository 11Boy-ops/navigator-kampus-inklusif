"""Demo singkat model denah (untuk memastikan data terbaca dan sebagai bahan presentasi)."""
from navigator import PemuatDenah

graf = PemuatDenah().muat("data/denah.json")
print(f"Terbaca {len(graf.daftar_simpul())} simpul dan {len(graf.daftar_sisi())} sisi.\n")

print("Daftar simpul:")
for s in graf.daftar_simpul():
    print(f"  {s.id:<12} {s.jenis():<15} lantai {s.lantai}  {s.nama}")

pm = graf.ambil_simpul("K10-1-PM")
print(f"\nTetangga {pm.nama}:")
for sisi in graf.tetangga(pm):
    print(f"  -> {sisi.simpul_lain(pm).nama:<20} {type(sisi).__name__:<10} {sisi.jarak_m:>5.1f} m  "
          f"kursi roda: {'ya' if sisi.ramah_kursi_roda() else 'tidak'}  waktu: {sisi.waktu_tempuh():.0f} dtk")

print("\nSimulasi laporan: ramp ditandai rusak")
ramp = graf.tetangga(pm)[0]
ramp.tandai_rusak("tertutup material bangunan")
print(f"  {ramp} -> bisa dilewati? {ramp.bisa_dilewati()} ({ramp.alasan_rusak})")
