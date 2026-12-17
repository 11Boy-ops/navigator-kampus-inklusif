"""Tes TitikPintu: titik di lorong depan pintu, penggabungan langkah, dan tampilannya di peta."""
import csv
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from navigator import (AreaTerbuka, EksporCSV, GrafDenah, Lorong, PencariRute, Persimpangan, PintuMasuk, Ramp,
                       Ruangan, RuteBiasa, RuteKursiRoda, Tangga, TitikPintu)
from tests.test_antarmuka import BUTUH_LAYAR, LAYAR, hancurkan

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "data"))
import denah_tools  # noqa: E402

if LAYAR:
    import tkinter as tk
    from navigator.antarmuka import KanvasPeta, tema


def buat_graf():
    """Lorong 14 m: tangga utara - D1 - D2 - ujung; R1 di bawah lorong, R2 di atas; tangga ke lantai 2."""
    graf = GrafDenah()
    for s in (Persimpangan("TG", "Tangga Utara", 1, "K10", (0, 0)), TitikPintu("D1", "depan R1", 1, "K10", (3, 0)),
              TitikPintu("D2", "depan R2", 1, "K10", (10, 0)), Ruangan("R1", "Ruang 1", 1, "K10", (3, 3)),
              Ruangan("R2", "Ruang 2", 1, "K10", (10, -3)), Persimpangan("TG2", "Tangga Utara", 2, "K10", (0, 0))):
        graf.tambah(s)
    ambil = {s.id: s for s in graf.daftar_simpul()}
    for a, b, jarak in (("TG", "D1", 3), ("D1", "D2", 7), ("D1", "R1", 3), ("D2", "R2", 3)):
        graf.tambah(Lorong(ambil[a], ambil[b], jarak))
    graf.tambah(Tangga(ambil["TG"], ambil["TG2"], 5))
    return graf


class TesLangkahLorong(unittest.TestCase):
    def setUp(self):
        self.graf = buat_graf()

    def cari(self, a, b):
        return PencariRute(self.graf).cari(a, b, RuteBiasa())

    def test_lorong_lewat_titik_pintu_menjadi_satu_langkah(self):
        hasil = self.cari("R1", "R2")
        self.assertEqual(hasil.langkah(), ["Berjalan lewat lorong dari Ruang 1 ke Ruang 2 (13 m)"])
        self.assertEqual(hasil.ruas_langkah(), [(0, 3)])
        self.assertAlmostEqual(hasil.total_jarak, 13)

    def test_tangga_tetap_langkah_tersendiri(self):
        hasil = self.cari("R2", "TG2")
        self.assertEqual(hasil.ruas_langkah(), [(0, 3), (3, 4)])
        self.assertTrue(hasil.langkah()[1].startswith("Naik tangga"))

    def test_melewati_pintu_masuk_di_lorong_tidak_memecah_langkah(self):
        graf = GrafDenah()
        titik = (Persimpangan("A", "Tangga", 1, "K10", (0, 0)), PintuMasuk("P", "Pintu", 1, "K10", (2, 0)),
                 Persimpangan("B", "Ujung", 1, "K10", (5, 0)))
        for s in titik:
            graf.tambah(s)
        graf.tambah(Lorong(titik[0], titik[1], 2))
        graf.tambah(Lorong(titik[1], titik[2], 3))
        cari = PencariRute(graf).cari
        self.assertEqual(cari("A", "B", RuteBiasa()).langkah(), ["Berjalan lewat lorong dari Tangga ke Ujung (5 m)"])
        self.assertEqual(cari("A", "P", RuteBiasa()).langkah(), ["Berjalan lewat lorong dari Tangga ke Pintu (2 m)"])

    def test_ekspor_csv_mengikuti_langkah_gabungan(self):
        with tempfile.TemporaryDirectory() as folder:
            path = EksporCSV().ekspor(self.cari("R2", "TG2"), Path(folder) / "rute.csv")
            baris = list(csv.reader(path.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
        self.assertEqual([b[:5] for b in baris[1:3]], [["1", "Ruang 2", "Tangga Utara", "Lorong", "13,0"],
                                                       ["2", "Tangga Utara", "Tangga Utara", "Tangga", "5,0"]])


class TesPemeriksaanKursiRoda(unittest.TestCase):
    def test_akses_dihitung_dari_semua_pintu_masuk(self):
        def titik(i, lantai, tipe):
            return {"id": i, "gedung": "K10", "lantai": lantai, "nama": i, "tipe": tipe, "x": 0, "y": 0}

        def sisi(a, b, tipe="lorong"):
            return {"asal": a, "tujuan": b, "jarak_m": 1, "tipe": tipe, "jumlah_anak_tangga": 1}

        data = {"gedung": [{"kode": "K10", "lantai": [1, 2, 3]}],
                "simpul": [titik("P1", 1, "pintu_masuk"), titik("P2", 2, "pintu_masuk"), titik("R1", 1, "ruangan"),
                           titik("R2", 2, "ruangan"), titik("R3", 3, "ruangan")],
                "sisi": [sisi("P1", "R1"), sisi("P2", "R2"), sisi("P1", "P2", "tangga"), sisi("R2", "R3", "tangga")]}
        galat, _, tak = denah_tools.cek(data)
        self.assertEqual(galat, [])
        self.assertEqual(tak, ["R3 (R3)"])


class TesRampBerbelok(unittest.TestCase):
    def test_ramp_yang_berbelok_menjadi_satu_langkah(self):
        luar = AreaTerbuka("AL", "Area Luar", 1, "K02", (-5, 9))
        belok1, belok2 = TitikPintu("B1", "belokan 1", 1, "K02", (-2, 9)), TitikPintu("B2", "belokan 2", 1, "K02", (-2, 0))
        pintu = Persimpangan("PG", "Pintu Masuk Gedung", 1, "K02", (0, 0))
        graf = GrafDenah()
        for objek in (luar, belok1, belok2, pintu, Ramp(luar, belok1, 3), Ramp(belok1, belok2, 9), Ramp(belok2, pintu, 2)):
            graf.tambah(objek)
        hasil = PencariRute(graf).cari("AL", "PG", RuteKursiRoda())
        self.assertEqual(hasil.langkah(), ["Lewati ramp dari Area Luar ke Pintu Masuk Gedung (14 m)"])
        self.assertEqual(hasil.ruas_langkah(), [(0, 3)])


@BUTUH_LAYAR
class TesPetaTitikPintu(unittest.TestCase):
    def setUp(self):
        self.graf = buat_graf()
        self.akar = tk.Tk()
        self.akar.withdraw()
        self.kanvas = KanvasPeta(self.akar, self.graf, width=600, height=400)
        self.kanvas.tampilkan_lantai("K10", 1)
        self.titik = {s.id: s for s in self.graf.daftar_simpul()}

    def tearDown(self):
        hancurkan(self.akar)

    def label(self, teks):
        return next(self.kanvas.bbox(i) for i in self.kanvas.find_withtag("label")
                    if self.kanvas.itemcget(i, "text") == teks)

    def test_titik_pintu_tanpa_label_dan_tidak_bisa_diklik(self):
        teks = [self.kanvas.itemcget(i, "text") for i in self.kanvas.find_withtag("label")]
        self.assertFalse([t for t in teks if t.startswith("depan")])
        self.assertIsNone(self.kanvas.simpul_di(*self.kanvas.posisi_kanvas(self.titik["D2"])))

    def test_label_ruangan_atas_di_atas_dan_bawah_di_bawah(self):
        self.assertLess(self.label("Ruang 2")[3], self.kanvas.posisi_kanvas(self.titik["R2"])[1])
        self.assertGreater(self.label("Ruang 1")[1], self.kanvas.posisi_kanvas(self.titik["R1"])[1])

    def test_label_tidak_menimpa_titik_atau_label_lain(self):
        kotak = [self.kanvas.bbox(i) for i in self.kanvas.find_withtag("label")]
        lingkaran = [self.kanvas.bbox(i) for i in self.kanvas.find_withtag("simpul")]
        for i, a in enumerate(kotak):
            for b in kotak[i + 1:] + lingkaran:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))

    def test_label_tetap_rapi_saat_huruf_lebih_tinggi(self):
        """Tinggi huruf berbeda antar komputer (mis. Windows dengan skala layar 125%)."""
        for ukuran in (10, 12, 14, 18):
            with self.subTest(ukuran=ukuran), mock.patch.object(tema, "FONT_KECIL", ("Helvetica", ukuran)):
                self.kanvas.gambar_denah()
                self.test_label_tidak_menimpa_titik_atau_label_lain()

    def test_sorot_langkah_menyorot_semua_ruas_gabungan(self):
        hasil = PencariRute(self.graf).cari("R1", "R2", RuteBiasa())
        self.kanvas.tampilkan_rute(hasil)
        self.kanvas.sorot_langkah(0)
        tebal = [i for i in self.kanvas.find_withtag("rute")
                 if self.kanvas.type(i) == "line" and float(self.kanvas.itemcget(i, "width")) == 9]
        self.assertEqual(len(tebal), 3)


if __name__ == "__main__":
    unittest.main()
