"""Tes alat penggabung denah per gedung (data/gabung_denah.py)."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

from navigator import PemuatDenah, PencariRute, RuteBiasa, RuteKursiRoda

DATA = Path(__file__).resolve().parent.parent / "data"
sys.path.insert(0, str(DATA))
import gabung_denah  # noqa: E402

SIMPUL = "id,gedung,lantai,nama,tipe,kapasitas,x_m,y_m,catatan\n"
SISI = "asal,tujuan,jarak_m,tipe,jumlah_anak_tangga,kemiringan,hambatan,catatan\n"


def tulis(folder, nama, teks):
    Path(folder, nama).write_text(teks, encoding="utf-8")


def buat_gedung(folder, kode, delimiter=","):
    Path(folder).mkdir(parents=True)
    tulis(folder, "gedung.csv", f"kode,nama,lantai\n{kode},Gedung {kode},1\n".replace(",", delimiter))
    tulis(folder, "simpul.csv", (SIMPUL + f"{kode}-AL,{kode},1,Area Luar {kode},area_terbuka,,0,0,\n"
                                 f"{kode}-R,{kode},1,Ruang {kode},ruangan,30,5,0,\n").replace(",", delimiter))
    tulis(folder, "sisi.csv", (SISI + f"{kode}-AL,{kode}-R,5,lorong,,,,\n").replace(",", delimiter))


class TesGabung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        buat_gedung(self.dir / "a", "A")
        buat_gedung(self.dir / "b", "B", delimiter=";")        # Excel Indonesia sering memakai titik koma
        tulis(self.dir, "hubung.csv", SISI + "A-AL,B-AL,30,jalur_luar,,,,\n")

    def tearDown(self):
        self.tmp.cleanup()

    def jalankan(self, hasil=None, sumber=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return gabung_denah.jalankan(hasil or self.dir / "gabung", sumber or [self.dir / "a", self.dir / "b"],
                                         self.dir / "hubung.csv")

    def test_gabungan_menjadi_denah_yang_bisa_dirutekan_antar_gedung(self):
        self.assertEqual(self.jalankan(), 0)
        graf = PemuatDenah().muat(self.dir / "gabung" / "denah.json")
        hasil = PencariRute(graf).cari("A-R", "B-R", RuteBiasa())
        self.assertTrue(hasil.ditemukan())
        self.assertAlmostEqual(hasil.total_jarak, 40)
        self.assertTrue(PencariRute(graf).cari("A-R", "B-R", RuteKursiRoda()).ditemukan())

    def test_daftar_estimasi_memuat_baris_yang_ditandai(self):
        tulis(self.dir / "a", "sisi.csv", SISI + "A-AL,A-R,5,lorong,,,,ESTIMASI belum diukur\n")
        self.assertEqual(self.jalankan(), 0)
        isi = (self.dir / "gabung" / "daftar_estimasi.csv").read_text(encoding="utf-8-sig").splitlines()
        self.assertEqual(isi[0], "berkas,jumlah,contoh,catatan")
        self.assertEqual(isi[1:], ["sisi.csv,1,A-AL - A-R,ESTIMASI belum diukur"])

    def test_id_ganda_antar_sumber_ditolak(self):
        buat_gedung(self.dir / "c", "A")
        self.assertEqual(self.jalankan(sumber=[self.dir / "a", self.dir / "c"]), 1)
        self.assertFalse((self.dir / "gabung" / "denah.json").exists())

    def test_sumber_tidak_lengkap_ditolak(self):
        (self.dir / "b" / "sisi.csv").unlink()
        self.assertEqual(self.jalankan(), 1)

    def test_folder_data_utama_ditolak(self):
        self.assertEqual(self.jalankan(hasil=DATA), 1)


if __name__ == "__main__":
    unittest.main()
