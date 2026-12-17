"""Tes kode singkat ruangan: peta menulis kode, sedangkan petunjuk dan Mode Tantangan memakai nama lengkap."""
import unittest

from navigator import GrafDenah, Lorong, PencariRute, Persimpangan, Ruangan, RuteBiasa, Simpul
from tests.test_antarmuka import BUTUH_LAYAR, LAYAR, hancurkan

if LAYAR:
    import tkinter as tk
    from navigator.antarmuka import KanvasPeta

DATA = {"id": "R", "nama": "K10.01.06 Ruang Perkuliahan", "tipe": "ruangan", "lantai": 1, "gedung": "K10", "x": 0, "y": 0}


class TesKode(unittest.TestCase):
    def test_label_peta_memakai_kode_bila_ada(self):
        ruang = Simpul.dari_dict({**DATA, "kode": "K10.01.06"})
        self.assertEqual((ruang.kode, ruang.label_peta), ("K10.01.06", "K10.01.06"))
        self.assertEqual(ruang.nama, "K10.01.06 Ruang Perkuliahan")

    def test_tanpa_kode_label_peta_adalah_nama(self):
        ruang = Simpul.dari_dict(DATA)
        self.assertEqual((ruang.kode, ruang.label_peta), ("", DATA["nama"]))

    def test_semua_jenis_simpul_menerima_kode(self):
        for tipe in ("persimpangan", "titik_pintu", "pintu_masuk", "pintu_tanpa_ramp", "area_terbuka", "ruang_terbatas"):
            self.assertEqual(Simpul.dari_dict({**DATA, "tipe": tipe, "kode": "X1"}).label_peta, "X1")

    def test_petunjuk_rute_tetap_memakai_nama_lengkap(self):
        a, b = Ruangan("A", "K10.01.01 Ruang Bimbingan", 1, "K10", (0, 0), kode="K10.01.01"), Ruangan("B", "K10.01.02 Ruang Kuliah", 1, "K10", (5, 0), kode="K10.01.02")
        graf = GrafDenah()
        for objek in (a, b, Lorong(a, b, 5)):
            graf.tambah(objek)
        langkah = PencariRute(graf).cari("A", "B", RuteBiasa()).langkah()
        self.assertEqual(langkah, ["Berjalan lewat lorong dari K10.01.01 Ruang Bimbingan ke K10.01.02 Ruang Kuliah (5 m)"])


@BUTUH_LAYAR
class TesKodeDiPeta(unittest.TestCase):
    def test_peta_menulis_kode_bukan_nama_panjang(self):
        graf = GrafDenah()
        graf.tambah(Ruangan("A", "K2.01.03 Ruang Kuliah Manajemen Informatika", 1, "K02", (0, 0), kode="K2.01.03"))
        graf.tambah(Persimpangan("P", "Tangga Timur", 1, "K02", (5, 0)))
        akar = tk.Tk()
        akar.withdraw()
        kanvas = KanvasPeta(akar, graf, width=400, height=200)
        kanvas.tampilkan_lantai("K02", 1)
        teks = [kanvas.itemcget(i, "text") for i in kanvas.find_withtag("label")]
        hancurkan(akar)
        self.assertIn("K2.01.03", teks)
        self.assertIn("Tangga Timur", teks)
        self.assertFalse([t for t in teks if "Manajemen" in t])


if __name__ == "__main__":
    unittest.main()
