"""Tes Mode Tantangan: MisiTantangan, Leaderboard, dan HalamanTantangan."""
import random
import tempfile
import unittest
from pathlib import Path

from navigator import GrafDenah, PemuatDenah, PencariRute, Ruangan, RuteBiasa
from navigator.leaderboard import Leaderboard
from navigator.misi import MisiTantangan
from tests.test_antarmuka import BUTUH_LAYAR, DENAH, LAYAR, hancurkan

if LAYAR:
    import tkinter as tk
    from navigator.antarmuka import Aplikasi, KanvasPeta


class TesMisi(unittest.TestCase):
    def setUp(self):
        self.graf = PemuatDenah().muat(DENAH)
        self.ruang = [s for s in self.graf.daftar_simpul() if isinstance(s, Ruangan)]

    def test_misi_acak_selalu_menuju_ruangan_yang_terjangkau(self):
        for benih in range(50):
            misi = MisiTantangan.buat_acak(self.graf, random.Random(benih))
            self.assertIsInstance(misi.tujuan, Ruangan)
            self.assertNotEqual(misi.asal.id, misi.tujuan.id)
            self.assertTrue(PencariRute(self.graf).cari(misi.asal, misi.tujuan, RuteBiasa()).ditemukan())

    def test_skor_makin_cepat_makin_tinggi(self):
        misi = MisiTantangan(self.ruang[0], self.ruang[1], 30)
        self.assertEqual([misi.hitung_skor(t) for t in (0, 15, 30, 30.1)], [1000, 550, 100, 0])
        with self.assertRaises(ValueError):
            misi.hitung_skor(-1)

    def test_periksa_tujuan_dan_batas_waktu(self):
        misi = MisiTantangan(self.ruang[0], self.ruang[1], 30)
        self.assertTrue(misi.periksa(self.ruang[1], 30))
        self.assertFalse(misi.periksa(self.ruang[1], 31))
        self.assertFalse(misi.periksa(self.ruang[0], 1))

    def test_misi_tidak_sah_ditolak(self):
        with self.assertRaises(ValueError):
            MisiTantangan(self.ruang[0], self.ruang[0])
        with self.assertRaises(ValueError):
            MisiTantangan(self.ruang[0], self.ruang[1], 0)


class TesLeaderboard(unittest.TestCase):
    def test_urutan_peringkat_dan_nama(self):
        papan = Leaderboard()
        for nama, skor in (("A", 500), ("B", 900), ("  ", 500), ("x" * 40, 100)):
            papan.tambah(nama, skor)
        self.assertEqual([e["nama"] for e in papan.top(3)], ["B", "A", "Anonim"])
        self.assertEqual(len(papan.top(9)[-1]["nama"]), 20)
        self.assertEqual(papan.peringkat(500), 2)
        with self.assertRaises(ValueError):
            papan.tambah("C", -1)
        with self.assertRaises(ValueError):
            papan.top(0)

    def test_simpan_muat_dan_file_rusak(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "leaderboard.json"
            self.assertFalse(Leaderboard().muat(path))
            papan = Leaderboard()
            papan.tambah("Sari", 700)
            papan.simpan(path)
            baru = Leaderboard()
            self.assertTrue(baru.muat(path))
            self.assertEqual(baru.top(), [{"nama": "Sari", "skor": 700}])
            path.write_text("{rusak", encoding="utf-8")
            with self.assertRaises(ValueError):
                baru.muat(path)
            self.assertEqual(len(baru.top()), 1)


@BUTUH_LAYAR
class TesHalamanTantangan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.app = self.buka()
        self.hal = self.app.halaman("tantangan")
        self.waktu = 0.0
        self.hal.jam = lambda: self.waktu
        ruang = [s for s in self.app.graf.daftar_simpul() if isinstance(s, Ruangan)]
        self.misi = MisiTantangan(ruang[0], ruang[1], 30)
        self.salah = ruang[2]

    def buka(self):
        app = Aplikasi(DENAH, folder_simpan=self.folder.name)
        app.withdraw()
        return app

    def tearDown(self):
        hancurkan(self.app)
        self.folder.cleanup()

    def test_jawaban_benar_tersimpan_dan_dimuat_lagi(self):
        self.hal.atur_nama("Sari")
        self.hal.mulai(self.misi)
        self.waktu = 15
        self.hal.pilih_titik(self.misi.tujuan)
        self.assertIsNone(self.hal.misi)
        self.assertIn("Benar!", self.hal.status())
        self.assertEqual(self.hal.baris_leaderboard(), ["1. Sari - 550"])
        hancurkan(self.app)
        self.app = self.buka()
        self.assertEqual(self.app.halaman("tantangan").baris_leaderboard(), ["1. Sari - 550"])

    def test_jawaban_salah_tidak_masuk_leaderboard(self):
        self.hal.mulai(self.misi)
        self.hal.pilih_titik(self.salah)
        self.assertIn("tidak berhasil", self.hal.status())
        self.assertEqual(self.app.leaderboard.top(), [])

    def test_waktu_habis(self):
        self.hal.mulai(self.misi)
        self.waktu = 31
        self.hal.detak()
        self.assertIsNone(self.hal.misi)
        self.assertIn("Waktu habis", self.hal.status())

    def test_klik_bukan_ruangan_diabaikan_dan_mulai_tidak_mengulang(self):
        self.hal.mulai(self.misi)
        bukan = next(s for s in self.app.graf.daftar_simpul() if not isinstance(s, Ruangan))
        self.hal.pilih_titik(bukan)
        self.hal.pilih_titik(self.misi.asal)
        self.assertIs(self.hal.mulai(), self.misi)

    def test_klik_pada_kanvas_dan_tombol_menu(self):
        self.app.tampilkan("tantangan")
        self.hal.mulai(self.misi)
        self.hal.atur_lantai(self.misi.tujuan.gedung, self.misi.tujuan.lantai)
        self.app.update()
        kanvas = self.hal._HalamanTantangan__kanvas
        kanvas.klik_di(*kanvas.posisi_kanvas(self.misi.tujuan))
        self.assertEqual(len(self.app.leaderboard.top()), 1)


@BUTUH_LAYAR
class TesLabelPeta(unittest.TestCase):
    def test_label_ruangan_berdekatan_tidak_bertumpuk(self):
        graf = GrafDenah()
        for i in range(10):                                   # lorong 63 m, ruangan tiap 7 m
            graf.tambah(Ruangan(f"R{i}", f"Ruang K10-01-0{i}", 1, "K10", (i * 7.0, 0.0)))
        akar = tk.Tk()
        akar.withdraw()
        kanvas = KanvasPeta(akar, graf, width=540, height=480)
        kanvas.tampilkan_lantai("K10", 1)
        kotak = [kanvas.bbox(item) for item in kanvas.find_withtag("label")]
        hancurkan(akar)
        self.assertEqual(len(kotak), 10)
        for i, a in enumerate(kotak):
            self.assertTrue(a[0] >= 0 and a[2] <= 540, a)
            for b in kotak[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))


if __name__ == "__main__":
    unittest.main()
