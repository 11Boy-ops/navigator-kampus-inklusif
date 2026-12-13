"""Tes antarmuka Tkinter. Butuh layar (display); bila tidak ada, tes ini dilewati.
Jendela dibuat tersembunyi (withdraw) agar tidak mengganggu.
    python -m unittest discover -s tests -t . -v
"""
import tempfile
import time
import unittest
from pathlib import Path

try:
    import tkinter as tk
except ImportError:                              # Python tanpa Tkinter
    tk = None

from navigator import GrafDenah, PemuatDenah, PencariRute, Ramp, Ruangan, RuteBiasa


def _ada_layar() -> bool:
    if tk is None:
        return False
    try:
        akar = tk.Tk()
        akar.destroy()
        return True
    except tk.TclError:
        return False


LAYAR = _ada_layar()
DENAH = Path(__file__).resolve().parent / "data_uji" / "denah_contoh.json"
BUTUH_LAYAR = unittest.skipUnless(LAYAR, "Tidak ada layar (display); tes antarmuka dilewati.")

if LAYAR:
    from navigator.antarmuka import Aplikasi, Halaman, KanvasPeta
    from navigator.antarmuka.kanvas import jarak_titik_ke_garis


def tunggu(widget, detik):
    """Menjalankan event Tk selama beberapa detik (untuk animasi)."""
    batas = time.time() + detik
    while time.time() < batas:
        widget.update()
        time.sleep(0.02)


def hancurkan(widget):
    try:
        widget.destroy()
    except tk.TclError:
        pass                                      # sudah ditutup


class TesJarakGaris(unittest.TestCase):
    @BUTUH_LAYAR
    def test_jarak_titik_ke_ruas_garis(self):
        self.assertAlmostEqual(jarak_titik_ke_garis(5, 3, 0, 0, 10, 0), 3)       # di atas tengah ruas
        self.assertAlmostEqual(jarak_titik_ke_garis(-4, 3, 0, 0, 10, 0), 5)      # di luar ujung: jarak ke ujung
        self.assertAlmostEqual(jarak_titik_ke_garis(3, 4, 0, 0, 0, 0), 5)        # ruas berupa satu titik


@BUTUH_LAYAR
class TesKanvasPeta(unittest.TestCase):
    def setUp(self):
        self.akar = tk.Tk()
        self.akar.withdraw()
        self.addCleanup(hancurkan, self.akar)
        self.graf = PemuatDenah().muat(DENAH)
        self.kanvas = KanvasPeta(self.akar, self.graf)
        self.kanvas.tampilkan_lantai("K10", 1)

    def test_menggambar_titik_dan_garis(self):
        self.assertEqual(len(self.kanvas.find_withtag("simpul")), 5)       # PM, LB, R101, TG, R102
        self.assertEqual(len(self.kanvas.find_withtag("sisi")), 4)

    def test_semua_titik_berada_di_dalam_kanvas(self):
        for s in (x for x in self.graf.daftar_simpul() if x.lantai == 1 and x.gedung == "K10"):
            px, py = self.kanvas.posisi_kanvas(s)
            self.assertTrue(0 < px < 640 and 0 < py < 480, (s.id, px, py))

    def test_klik_memilih_titik_dan_garis(self):
        pm = self.graf.ambil_simpul("K10-1-PM")
        lb = self.graf.ambil_simpul("K10-1-LB")
        self.assertIs(self.kanvas.simpul_di(*self.kanvas.posisi_kanvas(pm)), pm)
        self.assertIsNone(self.kanvas.simpul_di(2, 2))
        (x1, y1), (x2, y2) = self.kanvas.posisi_kanvas(pm), self.kanvas.posisi_kanvas(lb)
        sisi = self.kanvas.sisi_di((x1 + x2) / 2, (y1 + y2) / 2)
        self.assertIsInstance(sisi, Ramp)
        self.assertIsNone(self.kanvas.sisi_di((x1 + x2) / 2, (y1 + y2) / 2 + 60))

    def test_callback_klik(self):
        diterima = []
        self.kanvas.atur_klik(lambda simpul, sisi: diterima.append((simpul, sisi)))
        pm = self.graf.ambil_simpul("K10-1-PM")
        self.kanvas.klik_di(*self.kanvas.posisi_kanvas(pm))                  # klik tepat di titik
        self.kanvas.klik_di(2, 2)                                            # klik di area kosong
        self.assertIs(diterima[0][0], pm)
        self.assertIsNone(diterima[0][1])
        self.assertEqual(diterima[1], (None, None))

    def test_lantai_tidak_ada(self):
        with self.assertRaises(ValueError):
            self.kanvas.tampilkan_lantai("K10", 9)

    def test_koordinat_negatif_dan_titik_tunggal_tetap_terlihat(self):
        g = GrafDenah()
        g.tambah(Ruangan("A", "A", 1, "X", (-10.0, -5.0)))
        g.tambah(Ruangan("B", "B", 1, "X", (30.0, 20.0)))
        g.tambah(Ruangan("C", "C", 2, "X", (7.0, 7.0)))                      # lantai dengan satu titik
        kanvas = KanvasPeta(self.akar, g)
        for lantai in (1, 2):
            kanvas.tampilkan_lantai("X", lantai)
            for s in g.daftar_simpul():
                if s.lantai == lantai:
                    px, py = kanvas.posisi_kanvas(s)
                    self.assertTrue(0 < px < 640 and 0 < py < 480, (s.id, px, py))

    def test_rute_digambar_dan_dihapus(self):
        hasil = PencariRute(self.graf).cari("K10-1-PM", "K10-1-R102", RuteBiasa())
        self.kanvas.tampilkan_rute(hasil)
        self.assertGreater(len(self.kanvas.find_withtag("rute")), 0)
        self.kanvas.tampilkan_rute(None)
        self.assertEqual(len(self.kanvas.find_withtag("rute")), 0)

    def test_animasi_menampilkan_rute_bertahap(self):
        hasil = PencariRute(self.graf).cari("K10-1-PM", "K10-1-R102", RuteBiasa())     # 3 ruas di lantai 1
        self.kanvas.animasikan(hasil)
        self.assertEqual(len(self.kanvas.find_withtag("rute")), 0)                    # belum ada ruas tampil
        tunggu(self.akar, 1.2)
        self.assertEqual(len(self.kanvas.find_withtag("rute")), 3 + 4)                # 3 ruas + 4 cincin titik

    def test_sorot_langkah_berpindah_lantai(self):
        hasil = PencariRute(self.graf).cari("K10-1-PM", "K10-2-R201", RuteBiasa())
        self.kanvas.tampilkan_rute(hasil)
        self.kanvas.sorot_langkah(0)
        self.assertEqual(self.kanvas.lantai_aktif, ("K10", 1))
        self.kanvas.sorot_langkah(3)                                                  # langkah terakhir mulai di lantai 2
        self.assertEqual(self.kanvas.lantai_aktif, ("K10", 2))
        self.kanvas.sorot_langkah(99)                                                 # indeks di luar rentang diabaikan
        self.assertEqual(self.kanvas.lantai_aktif, ("K10", 2))


@BUTUH_LAYAR
class TesAplikasi(unittest.TestCase):
    def buat(self, folder=None):
        app = Aplikasi(DENAH, folder)
        app.withdraw()
        self.addCleanup(hancurkan, app)
        app.update_idletasks()
        return app

    def setUp(self):
        self.app = self.buat()
        self.sim = self.app.graf.ambil_simpul

    def cari(self, asal, tujuan, profil="Biasa", hujan=False):
        h = self.app.halaman("cari")
        h.pilih_titik(self.sim(asal))
        h.pilih_titik(self.sim(tujuan))
        h.atur_profil(profil)
        h.atur_hujan(hujan)
        return h.hitung()

    def test_semua_halaman_tersedia(self):
        for nama in ("menu", "cari", "laporan", "statistik"):
            self.app.tampilkan(nama)
            self.assertIsInstance(self.app.halaman(nama), Halaman)
        with self.assertRaises(KeyError):
            self.app.tampilkan("tidak_ada")

    def test_halaman_abstrak(self):
        with self.assertRaises(TypeError):
            Halaman(self.app, self.app)

    def test_cari_rute_dan_statistik(self):
        hasil = self.cari("K10-1-PM", "K10-2-R201")
        self.assertTrue(hasil.ditemukan())
        self.assertEqual(self.app.statistik.jumlah_rute, 1)
        self.app.tampilkan("statistik")
        self.assertEqual(self.app.halaman("statistik").ringkasan(), "1 pencarian, 0 gagal")
        self.assertIn("Ruang 201", self.app.halaman("statistik").baris_peringkat()[0])

    def test_kursi_roda_ke_lantai_2_gagal_dan_tercatat(self):
        hasil = self.cari("K10-1-PM", "K10-2-R201", "Kursi Roda")
        self.assertFalse(hasil.ditemukan())
        self.assertEqual((self.app.statistik.jumlah_rute, self.app.statistik.jumlah_gagal), (1, 1))

    def test_hitung_tanpa_titik(self):
        self.assertIsNone(self.app.halaman("cari").hitung())
        self.assertEqual(self.app.statistik.jumlah_rute, 0)

    def test_klik_ketiga_memulai_pilihan_baru_dan_asal_sama_ditolak(self):
        h = self.app.halaman("cari")
        h.pilih_titik(self.sim("K10-1-PM"))
        h.pilih_titik(self.sim("K10-1-PM"))                # tujuan sama dengan asal: ditolak
        self.assertIsNone(h.hitung())
        h.pilih_titik(self.sim("K10-1-LB"))                # tujuan sah
        h.pilih_titik(self.sim("K10-1-TG"))                # klik ketiga: asal baru, tujuan dikosongkan
        self.assertIsNone(h.hitung())
        h.pilih_titik(self.sim("K10-1-R102"))
        self.assertEqual([t.id for t in h.hitung().jalur], ["K10-1-TG", "K10-1-R102"])

    def test_mode_hujan_memperlambat_rute_antar_gedung(self):
        kering = self.cari("K10-1-PM", "K02-1-R101", "Kursi Roda")
        hujan = self.cari("K10-1-PM", "K02-1-R101", "Kursi Roda", hujan=True)
        self.assertGreater(hujan.waktu_detik, kering.waktu_detik)

    def test_ekspor_rute(self):
        h = self.app.halaman("cari")
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(h.ekspor_ke(Path(d) / "belum.csv"))          # belum ada rute
            self.assertEqual(list(Path(d).iterdir()), [])
            self.cari("K10-1-PM", "K10-2-R201")
            csv_ = h.ekspor_ke(Path(d) / "rute.csv")
            txt = h.ekspor_ke(Path(d) / "rute.txt")
            self.assertIn("TOTAL", csv_.read_text(encoding="utf-8-sig"))
            self.assertIn("Naik tangga", txt.read_text(encoding="utf-8"))

    def test_lapor_ramp_mengubah_hasil_pencarian(self):
        lapor = self.app.halaman("laporan")
        ramp = next(s for s in self.app.graf.daftar_sisi() if isinstance(s, Ramp))
        lapor.pilih_sisi(ramp)
        lapor.atur_alasan("Ramp tertutup")
        self.assertTrue(lapor.lapor())
        self.assertEqual(lapor.jumlah_laporan_aktif(), 1)
        self.assertFalse(lapor.lapor())                                    # sudah rusak: ditolak
        self.assertFalse(self.cari("K10-1-PM", "K10-1-R101", "Kursi Roda").ditemukan())
        self.assertTrue(lapor.normalkan())
        self.assertEqual(lapor.jumlah_laporan_aktif(), 0)
        self.app.halaman("cari").reset()
        self.assertTrue(self.cari("K10-1-PM", "K10-1-R101", "Kursi Roda").ditemukan())

    def test_lapor_masukan_tidak_valid(self):
        lapor = self.app.halaman("laporan")
        self.assertFalse(lapor.lapor())                                    # belum memilih sisi
        self.assertFalse(lapor.normalkan())
        ramp = next(s for s in self.app.graf.daftar_sisi() if isinstance(s, Ramp))
        lapor.pilih_sisi(ramp)
        lapor.atur_alasan("   ")
        self.assertFalse(lapor.lapor())                                    # alasan kosong
        self.assertTrue(ramp.bisa_dilewati())
        self.assertFalse(lapor.normalkan())                                # belum rusak

    def test_hasil_lama_dibersihkan_bila_kondisi_fasilitas_berubah(self):
        h = self.app.halaman("cari")
        self.cari("K10-1-PM", "K10-1-R101")
        ramp = next(s for s in self.app.graf.daftar_sisi() if isinstance(s, Ramp))
        lapor = self.app.halaman("laporan")
        lapor.pilih_sisi(ramp)
        lapor.lapor()
        self.app.tampilkan("cari")                                         # kembali ke halaman rute
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(h.ekspor_ke(Path(d) / "usang.csv"))          # hasil usang sudah dihapus

    def test_data_pengguna_tersimpan_dan_dimuat_ulang(self):
        with tempfile.TemporaryDirectory() as d:
            app1 = self.buat(d)
            app1.halaman("cari").pilih_titik(app1.graf.ambil_simpul("K10-1-PM"))
            app1.halaman("cari").pilih_titik(app1.graf.ambil_simpul("K10-2-R201"))
            app1.halaman("cari").hitung()
            ramp = next(s for s in app1.graf.daftar_sisi() if isinstance(s, Ramp))
            app1.halaman("laporan").pilih_sisi(ramp)
            app1.halaman("laporan").lapor()
            app1.tutup()
            app2 = self.buat(d)
            self.assertEqual(app2.statistik.jumlah_rute, 1)
            self.assertFalse(next(s for s in app2.graf.daftar_sisi() if isinstance(s, Ramp)).bisa_dilewati())
            self.assertEqual(app2.peringatan, [])

    def test_file_pengguna_rusak_tidak_menghentikan_aplikasi(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "laporan.json").write_text("{rusak", encoding="utf-8")
            app = self.buat(d)
            self.assertEqual(len(app.peringatan), 1)
            self.assertEqual(app.statistik.jumlah_rute, 0)


if __name__ == "__main__":
    unittest.main()
