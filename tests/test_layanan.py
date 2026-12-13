"""Tes layanan: Statistik, LaporanFasilitas, dan Pengekspor (CSV/Teks).
    python -m unittest discover -s tests -t . -v
"""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from navigator import (EksporCSV, EksporTeks, HasilRute, LaporanFasilitas, PemuatDenah, PencariRute,
                       Pengekspor, PintuMasuk, Ramp, Ruangan, RuteBiasa, RuteKursiRoda, Statistik)

DENAH = Path(__file__).resolve().parent / "data_uji" / "denah_contoh.json"


def muat_graf():
    return PemuatDenah().muat(DENAH)


def ramp_masuk(graf):
    return next(s for s in graf.daftar_sisi() if isinstance(s, Ramp))


class TesStatistik(unittest.TestCase):
    def setUp(self):
        self.r1 = Ruangan("R1", "Ruang 1", 1, "K10", (0, 0))
        self.r2 = Ruangan("R2", "Ruang 2", 1, "K10", (1, 0))
        self.pm = PintuMasuk("PM", "Pintu", 1, "K10", (2, 0))
        self.ok, self.gagal = HasilRute.berhasil([self.r1], [], 0), HasilRute.gagal("x")

    def test_menghitung_pencarian_dan_peringkat(self):
        s = Statistik()
        s.catat(self.ok, self.r1); s.catat(self.gagal, self.r1); s.catat(self.ok, self.r2)
        self.assertEqual((s.jumlah_rute, s.jumlah_gagal), (3, 1))
        self.assertEqual(s.ruangan_terpopuler(2), [("R1", "Ruang 1", 2), ("R2", "Ruang 2", 1)])

    def test_hanya_ruangan_masuk_peringkat(self):
        s = Statistik()
        s.catat(self.ok, self.pm)
        self.assertEqual(s.jumlah_rute, 1)
        self.assertEqual(s.ruangan_terpopuler(), [])

    def test_masukan_tidak_valid(self):
        s = Statistik()
        with self.assertRaises(TypeError):
            s.catat(self.ok, "R1")
        with self.assertRaises(ValueError):
            s.ruangan_terpopuler(0)

    def test_simpan_dan_muat(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "statistik.json"
            a = Statistik()
            a.catat(self.ok, self.r1); a.catat(self.gagal, self.r1)
            a.simpan(p)
            b = Statistik()
            self.assertTrue(b.muat(p))
            self.assertEqual((b.jumlah_rute, b.jumlah_gagal), (2, 1))
            self.assertEqual(b.ruangan_terpopuler(), [("R1", "Ruang 1", 2)])

    def test_muat_file_belum_ada_dan_file_rusak(self):
        with tempfile.TemporaryDirectory() as d:
            s = Statistik()
            self.assertFalse(s.muat(Path(d) / "belum_ada.json"))
            self.assertEqual(s.jumlah_rute, 0)
            rusak = Path(d) / "rusak.json"
            rusak.write_text("{rusak", encoding="utf-8")
            with self.assertRaises(ValueError):
                s.muat(rusak)
            rusak.write_text('{"jumlah_rute": 1}', encoding="utf-8")     # kunci wajib tidak lengkap
            with self.assertRaises(ValueError):
                s.muat(rusak)


class TesLaporanFasilitas(unittest.TestCase):
    def setUp(self):
        self.graf = muat_graf()
        self.ramp = ramp_masuk(self.graf)
        self.laporan = LaporanFasilitas()

    def test_lapor_membuat_pencari_rute_menghindari_sisi(self):
        pencari = PencariRute(self.graf)
        self.assertTrue(pencari.cari("K10-1-PM", "K10-1-R101", RuteKursiRoda()).ditemukan())
        self.laporan.lapor(self.ramp, "Ramp tertutup")
        self.assertFalse(self.ramp.bisa_dilewati())
        h = pencari.cari("K10-1-PM", "K10-1-R101", RuteKursiRoda())
        self.assertFalse(h.ditemukan())
        self.assertIn("rusak", h.pesan)
        self.laporan.perbaiki(self.ramp)
        self.assertTrue(pencari.cari("K10-1-PM", "K10-1-R101", RuteKursiRoda()).ditemukan())

    def test_masukan_tidak_valid(self):
        with self.assertRaises(ValueError):
            self.laporan.lapor(self.ramp, "   ")
        with self.assertRaises(ValueError):
            self.laporan.perbaiki(self.ramp)              # belum rusak
        self.laporan.lapor(self.ramp, "Pintu terkunci")
        with self.assertRaises(ValueError):
            self.laporan.lapor(self.ramp, "Pintu terkunci")   # sudah rusak
        self.assertEqual(len(self.laporan.riwayat), 1)    # percobaan gagal tidak tercatat

    def test_daftar_aktif_mengikuti_perbaikan(self):
        self.assertEqual(self.laporan.daftar_aktif(), [])
        self.laporan.lapor(self.ramp, "Lorong tergenang")
        aktif = self.laporan.daftar_aktif()
        self.assertEqual((len(aktif), aktif[0]["alasan"], aktif[0]["tipe"]), (1, "Lorong tergenang", "Ramp"))
        self.laporan.perbaiki(self.ramp)
        self.assertEqual(self.laporan.daftar_aktif(), [])
        self.laporan.lapor(self.ramp, "Lantai licin")
        self.assertEqual(len(self.laporan.daftar_aktif()), 1)
        self.assertEqual(len(self.laporan.riwayat), 3)

    def test_riwayat_adalah_salinan(self):
        self.laporan.lapor(self.ramp, "Ramp tertutup")
        self.laporan.riwayat.clear()
        self.laporan.riwayat[0]["alasan"] = "diubah"
        self.assertEqual(self.laporan.riwayat[0]["alasan"], "Ramp tertutup")

    def test_simpan_dan_terapkan_ulang_pada_graf_baru(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "laporan.json"
            self.laporan.lapor(self.ramp, "Ramp tertutup")
            self.laporan.simpan(p)
            graf2, laporan2 = muat_graf(), LaporanFasilitas()
            self.assertTrue(ramp_masuk(graf2).bisa_dilewati())
            self.assertEqual(laporan2.muat(p, graf2), [])
            self.assertFalse(ramp_masuk(graf2).bisa_dilewati())
            self.assertEqual(ramp_masuk(graf2).alasan_rusak, "Ramp tertutup")
            self.assertEqual(len(laporan2.daftar_aktif()), 1)

    def test_muat_kasus_khusus(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.laporan.muat(Path(d) / "belum_ada.json", self.graf), [])
            p = Path(d) / "laporan.json"
            catatan = {"waktu": "2026-01-01T10:00:00", "tindakan": "lapor", "asal": "X", "tujuan": "Y", "tipe": "Ramp", "alasan": "a"}
            p.write_text(json.dumps({"riwayat": [catatan]}), encoding="utf-8")
            self.assertEqual(len(self.laporan.muat(p, self.graf)), 1)    # sisi X-Y tidak ada: dilewati
            p.write_text("{rusak", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.laporan.muat(p, self.graf)
            p.write_text('{"riwayat": [{"asal": "A"}]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                self.laporan.muat(p, self.graf)


class TesPengekspor(unittest.TestCase):
    def setUp(self):
        graf = muat_graf()
        self.hasil = PencariRute(graf).cari("K10-1-PM", "K10-2-R201", RuteBiasa())     # 4 langkah, 27 m
        self.gagal = HasilRute.gagal("alasan")

    def test_pengekspor_abstrak(self):
        with self.assertRaises(TypeError):
            Pengekspor()

    def test_csv_isi_dan_ekstensi_otomatis(self):
        with tempfile.TemporaryDirectory() as d:
            tujuan = EksporCSV().ekspor(self.hasil, Path(d) / "rute")
            self.assertEqual(tujuan.suffix, ".csv")
            self.assertTrue(tujuan.read_bytes().startswith(b"\xef\xbb\xbf"))           # BOM untuk Excel
            with tujuan.open(encoding="utf-8-sig", newline="") as f:
                baris = list(csv.reader(f, delimiter=";"))
            self.assertEqual(baris[0], list(EksporCSV.KOLOM))
            self.assertEqual(len(baris), 1 + 4 + 1)                                    # judul + 4 langkah + TOTAL
            self.assertEqual(baris[1][3], "Ramp")
            self.assertEqual(baris[3][3], "Tangga")
            self.assertEqual((baris[-1][1], baris[-1][4]), ("TOTAL", "27,0"))

    def test_csv_format_angka_mengikuti_pemisah(self):
        with tempfile.TemporaryDirectory() as d:
            titik_koma = EksporCSV(";").ekspor(self.hasil, Path(d) / "a.csv").read_text(encoding="utf-8-sig")
            koma = EksporCSV(",").ekspor(self.hasil, Path(d) / "b.csv").read_text(encoding="utf-8-sig")
        self.assertIn(";6,0;", titik_koma)             # koma desimal untuk Excel Indonesia
        self.assertIn(",6.0,", koma)
        with self.assertRaises(ValueError):
            EksporCSV("|")

    def test_teks_berisi_ringkasan_dan_langkah(self):
        with tempfile.TemporaryDirectory() as d:
            isi = EksporTeks().ekspor(self.hasil, Path(d) / "rute").read_text(encoding="utf-8")
        self.assertIn(self.hasil.ringkasan(), isi)
        self.assertIn("1. Lewati ramp", isi)
        self.assertIn("3. Naik tangga", isi)
        self.assertIn("Jarak total    : 27 m", isi)

    def test_rute_gagal_tidak_bisa_diekspor(self):
        with tempfile.TemporaryDirectory() as d:
            for p in (EksporCSV(), EksporTeks()):
                with self.assertRaises(ValueError):
                    p.ekspor(self.gagal, Path(d) / "x")
                self.assertEqual(list(Path(d).iterdir()), [])        # tidak meninggalkan berkas kosong


if __name__ == "__main__":
    unittest.main()
