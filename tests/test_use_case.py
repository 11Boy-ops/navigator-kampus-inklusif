"""Penelusuran use case: satu tes untuk setiap use case pada use case diagram (docs/), termasuk
yang di-include dan di-extend. Tes menjalankan aplikasi sungguhan lewat halamannya (klik pada peta, ekspor,
simpan dan muat ulang). Tabel lengkapnya ada di docs/MATRIKS_USE_CASE.md."""
import tempfile
import unittest
from pathlib import Path

from navigator import Ramp, semua_strategi
from tests.test_antarmuka import BUTUH_LAYAR, DENAH, hancurkan

try:
    import tkinter as tk
    from tkinter import ttk
    from navigator.antarmuka import Aplikasi
except ImportError:
    tk = None


def semua_widget(induk):
    for anak in induk.winfo_children():
        yield anak
        yield from semua_widget(anak)


@BUTUH_LAYAR
class TesUseCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.app = self.buka()
        self.sim = self.app.graf.ambil_simpul

    def buka(self):
        app = Aplikasi(DENAH, folder_simpan=self.folder.name)
        app.withdraw()
        app.update_idletasks()
        self.addCleanup(hancurkan, app)
        return app

    def klik_peta(self, halaman, simpul):
        """Klik pada peta halaman (seperti pengguna), bukan memanggil pilih_titik langsung."""
        kanvas = getattr(halaman, f"_{type(halaman).__name__}__kanvas")
        kanvas.tampilkan_lantai(simpul.gedung, simpul.lantai)
        kanvas.klik_di(*kanvas.posisi_kanvas(simpul))

    def cari_lewat_peta(self, asal, tujuan, profil="Biasa", hujan=False):
        h = self.app.halaman("cari")
        h.atur_profil(profil)
        h.atur_hujan(hujan)
        self.klik_peta(h, self.sim(asal))
        self.klik_peta(h, self.sim(tujuan))
        return h.hitung()

    # ---------------- 1. Membuka Menu Utama (include: Memuat Data Denah) ----------------
    def test_uc01_membuka_menu_utama_dan_memuat_data_denah(self):
        self.assertGreater(len(self.app.graf.daftar_simpul()), 0)           # Memuat Data Denah
        self.assertGreater(len(self.app.graf.daftar_sisi()), 0)
        menu = self.app.halaman("menu")
        tombol = [w.cget("text") for w in semua_widget(menu) if isinstance(w, ttk.Button)]
        self.assertEqual(tombol, ["Cari Rute", "Lapor Fasilitas", "Statistik Penggunaan", "Mode Tantangan"])
        info = [w.cget("text") for w in semua_widget(menu) if isinstance(w, tk.Label) and "Denah termuat" in w.cget("text")]
        self.assertTrue(info)

    # ---------------- 2. Mencari Rute ----------------
    def test_uc02_include_memilih_asal_dan_tujuan_pada_peta_extend_berpindah_lantai(self):
        h = self.app.halaman("cari")
        h.atur_lantai("K10", 2)                                              # Berpindah Lantai Denah
        self.assertEqual(getattr(h, "_HalamanCariRute__kanvas").lantai_aktif, ("K10", 2))
        self.klik_peta(h, self.sim("K10-2-R201"))                            # asal dipilih dengan klik di lantai 2
        self.klik_peta(h, self.sim("K10-1-R101"))                            # tujuan di lantai 1
        hasil = h.hitung()
        self.assertEqual((hasil.jalur[0].id, hasil.jalur[-1].id), ("K10-2-R201", "K10-1-R101"))

    def test_uc02_include_memilih_profil_rute(self):
        profil = [s.nama() for s in semua_strategi()]
        self.assertEqual(profil, ["Biasa", "Mobilitas Terbatas", "Kursi Roda"])
        hasil = {p: self.cari_lewat_peta("K10-1-PM", "K10-2-R201", p) for p in profil}
        self.assertTrue(hasil["Biasa"].ditemukan())
        self.assertFalse(hasil["Kursi Roda"].ditemukan())                    # profil memengaruhi hasil

    def test_uc02_include_menampilkan_rute_dan_langkah_langkah(self):
        hasil = self.cari_lewat_peta("K10-1-PM", "K10-2-R201")
        daftar = getattr(self.app.halaman("cari"), "_HalamanCariRute__daftar")
        baris = daftar.get(0, "end")
        self.assertEqual(len(baris), len(hasil.langkah()))
        self.assertTrue(baris[0].startswith("1. "))

    def test_uc02_include_mencatat_statistik_pencarian(self):
        self.cari_lewat_peta("K10-1-PM", "K10-1-R101")
        self.cari_lewat_peta("K10-1-PM", "K10-2-R201", "Kursi Roda")        # gagal pun tercatat
        self.assertEqual((self.app.statistik.jumlah_rute, self.app.statistik.jumlah_gagal), (2, 1))

    def test_uc02_extend_mengekspor_hasil_rute_csv_dan_teks(self):
        self.cari_lewat_peta("K10-1-PM", "K10-2-R201")
        h = self.app.halaman("cari")
        with tempfile.TemporaryDirectory() as d:
            csv_, txt = h.ekspor_ke(Path(d) / "rute.csv"), h.ekspor_ke(Path(d) / "rute.txt")
            isi_csv, isi_txt = csv_.read_text(encoding="utf-8-sig"), txt.read_text(encoding="utf-8")
            self.assertTrue(isi_csv.startswith("no;dari;ke;jenis;jarak_m;petunjuk"))       # CSV: tabel untuk Excel
            self.assertIn("TOTAL", isi_csv)
            self.assertTrue(isi_txt.startswith("RUTE - NAVIGATOR KAMPUS INKLUSIF"))        # Teks: ringkasan bernomor
            self.assertIn("Langkah-langkah:", isi_txt)
            self.assertNotIn("no;dari;ke", isi_txt)

    def test_uc02_extend_mempertimbangkan_kondisi_hujan(self):
        kering = self.cari_lewat_peta("K10-1-PM", "K02-1-R101", "Kursi Roda")
        hujan = self.cari_lewat_peta("K10-1-PM", "K02-1-R101", "Kursi Roda", hujan=True)
        self.assertGreater(hujan.waktu_detik, kering.waktu_detik)

    # ---------------- 3. Melihat Statistik Penggunaan ----------------
    def test_uc03_melihat_statistik_ruangan_terpopuler_dan_jumlah_rute(self):
        for _ in range(2):
            self.cari_lewat_peta("K10-1-PM", "K10-2-R201")
        self.cari_lewat_peta("K10-1-PM", "K10-1-R101")
        self.app.tampilkan("statistik")
        halaman = self.app.halaman("statistik")
        self.assertEqual(halaman.ringkasan(), "3 pencarian, 0 gagal")                   # Jumlah Rute Dicari
        self.assertIn("Ruang 201", halaman.baris_peringkat()[0])                         # Ruangan Terpopuler
        self.assertIn("2x", halaman.baris_peringkat()[0])

    # ---------------- 4. Memainkan Misi Tantangan ----------------
    def test_uc04_include_memulai_misi_acak_menghitung_skor_dan_menyimpan_ke_leaderboard(self):
        h = self.app.halaman("tantangan")
        waktu = [0.0]
        h.jam = lambda: waktu[0]
        h.atur_nama("Sari")
        misi = h.mulai()                                                     # Memulai Misi Acak
        self.assertIsNotNone(misi)
        self.assertNotEqual(misi.asal.id, misi.tujuan.id)
        self.assertGreater(misi.batas_detik, 0)
        waktu[0] = 10
        self.klik_peta(h, misi.tujuan)                                       # menjawab dengan klik pada peta
        skor = misi.hitung_skor(10)                                          # Menghitung Skor
        self.assertTrue(0 < skor <= 1000)
        self.assertEqual(self.app.leaderboard.top(), [{"nama": "Sari", "skor": skor}])   # Menyimpan Skor ke Leaderboard
        self.assertTrue((Path(self.folder.name) / "leaderboard.json").exists())

    def test_uc04_misi_gagal_bila_salah_atau_waktu_habis(self):
        h = self.app.halaman("tantangan")
        waktu = [0.0]
        h.jam = lambda: waktu[0]
        misi = h.mulai()
        waktu[0] = misi.batas_detik + 1
        h.detak()
        self.assertIsNone(h.misi)
        self.assertEqual(self.app.leaderboard.top(), [])

    # ---------------- 5. Melihat Leaderboard ----------------
    def test_uc05_melihat_leaderboard_kosong_lalu_berisi_dan_tetap_ada_setelah_dibuka_ulang(self):
        self.assertEqual(self.app.halaman("tantangan").baris_leaderboard(), ["Belum ada skor."])
        self.app.leaderboard.tambah("Budi", 500)
        self.app.leaderboard.tambah("Sari", 900)
        self.app.tutup()
        app2 = self.buka()
        app2.tampilkan("tantangan")
        self.assertEqual(app2.halaman("tantangan").baris_leaderboard(), ["1. Sari - 900", "2. Budi - 500"])

    # ---------------- 6. Melaporkan Fasilitas Rusak (include: Memilih Jalur & Alasan Kerusakan) ----------------
    def test_uc06_melaporkan_fasilitas_rusak_dengan_jalur_dan_alasan(self):
        h = self.app.halaman("laporan")
        ramp = next(s for s in self.app.graf.daftar_sisi() if isinstance(s, Ramp))
        kanvas = getattr(h, "_HalamanLaporan__kanvas")
        kanvas.tampilkan_lantai(ramp.asal.gedung, ramp.asal.lantai)
        x1, y1 = kanvas.posisi_kanvas(ramp.asal)
        x2, y2 = kanvas.posisi_kanvas(ramp.tujuan)
        kanvas.klik_di((x1 + x2) / 2, (y1 + y2) / 2)                         # Memilih Jalur dengan klik pada garis
        h.atur_alasan("Ramp tertutup material")                              # Memilih Alasan Kerusakan
        self.assertTrue(h.lapor())
        self.assertFalse(ramp.bisa_dilewati())
        self.assertFalse(self.cari_lewat_peta("K10-1-PM", "K10-1-R101", "Kursi Roda").ditemukan())


if __name__ == "__main__":
    unittest.main()
