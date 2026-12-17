"""Tes Selasar (turunan Lorong) dan nama tampilan gedung khusus Area Luar."""
import unittest

from navigator import (AreaTerbuka, GrafDenah, JalurLuar, Lorong, PencariRute, Persimpangan, Ramp, RuteBiasa, RuteKursiRoda,
                       Selasar, Sisi, TitikPintu)
from tests.test_antarmuka import BUTUH_LAYAR, LAYAR, hancurkan

if LAYAR:
    import tkinter as tk
    from navigator.antarmuka import KanvasPeta
    from navigator.antarmuka.halaman import label_lantai
    from navigator.antarmuka.kanvas import teks_lantai


def buat_graf():
    """Area luar (K02) - ramp - awal selasar - selasar - ujung selasar - ramp - pintu masuk."""
    luar = AreaTerbuka("AL", "Kaki Ramp", 1, "K02", (-5, 9))
    awal, ujung = TitikPintu("B1", "awal selasar", 1, "K02", (-2, 9)), TitikPintu("B2", "ujung selasar", 1, "K02", (-2, 0))
    pintu = Persimpangan("PG", "Pintu Masuk Gedung", 1, "K02", (0, 0))
    graf = GrafDenah()
    for objek in (luar, awal, ujung, pintu, Ramp(luar, awal, 3), Selasar(awal, ujung, 9), Ramp(ujung, pintu, 2)):
        graf.tambah(objek)
    return graf


class TesSelasar(unittest.TestCase):
    def test_selasar_adalah_lorong_dengan_kata_kerja_sendiri(self):
        a, b = Persimpangan("A", "A", 1, "K02", (0, 0)), Persimpangan("B", "B", 1, "K02", (5, 0))
        selasar = Selasar(a, b, 5)
        self.assertIsInstance(selasar, Lorong)
        self.assertTrue(selasar.ramah_kursi_roda())
        self.assertEqual(selasar.petunjuk(a, b), "Berjalan lewat selasar dari A ke B (5 m)")

    def test_tipe_selasar_dibaca_dari_data(self):
        a, b = Persimpangan("A", "A", 1, "K02", (0, 0)), Persimpangan("B", "B", 1, "K02", (5, 0))
        sisi = Sisi.dari_dict({"asal": "A", "tujuan": "B", "tipe": "selasar", "jarak_m": 5}, {"A": a, "B": b}.__getitem__)
        self.assertIsInstance(sisi, Selasar)

    def test_ramp_selasar_ramp_menjadi_tiga_langkah_yang_benar(self):
        hasil = PencariRute(buat_graf()).cari("AL", "PG", RuteKursiRoda())
        self.assertEqual(hasil.langkah(), [
            "Lewati ramp dari Kaki Ramp ke awal selasar (3 m)",
            "Berjalan lewat selasar dari awal selasar ke ujung selasar (9 m)",
            "Lewati ramp dari ujung selasar ke Pintu Masuk Gedung (2 m)"])

    def test_dua_selasar_berurutan_melewati_titik_belok_digabung(self):
        a, c = Persimpangan("A", "A", 1, "K02", (0, 0)), Persimpangan("C", "C", 1, "K02", (10, 0))
        b = TitikPintu("B", "belok", 1, "K02", (5, 0))
        graf = GrafDenah()
        for objek in (a, b, c, Selasar(a, b, 4), Selasar(b, c, 6)):
            graf.tambah(objek)
        self.assertEqual(PencariRute(graf).cari("A", "C", RuteBiasa()).langkah(), ["Berjalan lewat selasar dari A ke C (10 m)"])


@BUTUH_LAYAR
class TesLegendaPeta(unittest.TestCase):
    def teks_legenda(self, graf, gedung, lantai):
        akar = tk.Tk()
        akar.withdraw()
        kanvas = KanvasPeta(akar, graf, width=500, height=300)
        kanvas.tampilkan_lantai(gedung, lantai)
        teks = [kanvas.itemcget(i, "text") for i in kanvas.find_withtag("legenda") if kanvas.type(i) == "text"]
        garis = [i for i in kanvas.find_withtag("legenda") if kanvas.type(i) == "line"]
        biasa = [i for i in kanvas.find_withtag("sisi") if i in garis]
        hancurkan(akar)
        return teks, len(garis), biasa

    def test_legenda_muncul_bila_ada_beberapa_jenis_garis(self):
        teks, garis, biasa = self.teks_legenda(buat_graf(), "K02", 1)
        self.assertEqual(sorted(teks), ["ramp", "selasar"])
        self.assertEqual(garis, 2)
        self.assertEqual(biasa, [])                       # contoh garis legenda bukan bagian dari penghubung peta

    def test_legenda_tidak_muncul_bila_hanya_satu_jenis_garis(self):
        a, b = Persimpangan("A", "A", 1, "K02", (0, 0)), Persimpangan("B", "B", 1, "K02", (5, 0))
        graf = GrafDenah()
        for objek in (a, b, Lorong(a, b, 5)):
            graf.tambah(objek)
        self.assertEqual(self.teks_legenda(graf, "K02", 1)[0], [])

    def test_garis_rusak_masuk_legenda(self):
        graf = buat_graf()
        next(s for s in graf.daftar_sisi() if isinstance(s, Selasar)).tandai_rusak("tergenang")
        self.assertIn("rusak (dilaporkan)", self.teks_legenda(graf, "K02", 1)[0])


@BUTUH_LAYAR
class TesNamaAreaLuar(unittest.TestCase):
    def test_gedung_khusus_luar_ditampilkan_sebagai_area_luar(self):
        self.assertEqual(teks_lantai("LUAR", 1), "Area Luar")
        self.assertEqual(label_lantai("LUAR", 1), "Area Luar")
        self.assertEqual(label_lantai("K10", 2), "K10 - Lantai 2")
        self.assertEqual(teks_lantai("K10", 2), "K10 lantai 2")

    def test_peta_yang_hanya_berisi_satu_titik_bisa_digambar_dan_diklik(self):
        graf = GrafDenah()
        graf.tambah(AreaTerbuka("H", "Area Luar", 1, "LUAR", (0, 0)))
        akar = tk.Tk()
        akar.withdraw()
        kanvas = KanvasPeta(akar, graf, width=400, height=300)
        kanvas.tampilkan_lantai("LUAR", 1)
        titik = kanvas.simpul_di(*kanvas.posisi_kanvas(graf.ambil_simpul("H")))
        judul = [kanvas.itemcget(i, "text") for i in kanvas.find_all() if kanvas.type(i) == "text"]
        hancurkan(akar)
        self.assertEqual(titik.id, "H")
        self.assertIn("Area Luar", judul)
        self.assertNotIn("LUAR - Lantai 1", judul)


if __name__ == "__main__":
    unittest.main()
