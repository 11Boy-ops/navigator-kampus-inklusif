"""Tes tampilan Area Luar (titik luar K10 dan K02 ikut tampil) dan penghubung pintu ruangan (tanpa garis di peta)."""
import unittest

from navigator import (AreaTerbuka, GrafDenah, JalurLuar, Lorong, PencariRute, Persimpangan, Ramp, Ruangan, RuteBiasa,
                       Tangga, TitikPintu)
from tests.test_antarmuka import BUTUH_LAYAR, LAYAR, hancurkan

if LAYAR:
    import tkinter as tk
    from navigator.antarmuka import KanvasPeta
    from navigator.antarmuka.kanvas import tata_letak_luar, titik_luar_tetangga


def graf_luar(jarak_k10=20, jarak_k02=20):
    """Hub Area Luar, titik Area Luar K10 dan K02 (milik gedungnya), jalur luar ke hub, dan ramp ke dalam gedung."""
    hub = AreaTerbuka("HUB", "Area Luar", 1, "LUAR", (0, 0))
    al10, al02 = AreaTerbuka("AL10", "Area Luar K10", 1, "K10", (-8, 0)), AreaTerbuka("AL02", "Area Luar K02", 1, "K02", (-5, 9))
    tg10, pg02 = Persimpangan("TG10", "Tangga Utara", 1, "K10", (-4, 0)), Persimpangan("PG02", "Pintu K02", 1, "K02", (0, 0))
    graf = GrafDenah()
    for objek in (hub, al10, al02, tg10, pg02, JalurLuar(hub, al10, jarak_k10), JalurLuar(hub, al02, jarak_k02),
                  Ramp(al10, tg10, 4), Ramp(al02, pg02, 3)):
        graf.tambah(objek)
    return graf


def graf_pintu():
    """Lorong K10: TG - D1 - D2; R1 di bawah D1 dan R2 di atas D2, masing-masing langsung di sisi lorong."""
    graf = GrafDenah()
    for s in (Persimpangan("TG", "Tangga", 1, "K10", (0, 0)), TitikPintu("D1", "depan R1", 1, "K10", (3, 0)),
              TitikPintu("D2", "depan R2", 1, "K10", (10, 0)), Ruangan("R1", "Ruang 1", 1, "K10", (3, 1)),
              Ruangan("R2", "Ruang 2", 1, "K10", (10, -1))):
        graf.tambah(s)
    ambil = {s.id: s for s in graf.daftar_simpul()}
    for a, b, jarak in (("TG", "D1", 3), ("D1", "D2", 7), ("D1", "R1", 1), ("D2", "R2", 1)):
        graf.tambah(Lorong(ambil[a], ambil[b], jarak))
    return graf


class TesAmbangPintu(unittest.TestCase):
    def setUp(self):
        self.pintu = TitikPintu("D", "depan R", 1, "K10", (0, 0))
        self.ruang = Ruangan("R", "Ruang", 1, "K10", (0, 1))
        self.simpang = Persimpangan("P", "Simpang", 1, "K10", (5, 0))

    def test_titik_pintu_ke_ruangan_adalah_ambang_pintu_dari_dua_arah(self):
        self.assertTrue(Lorong(self.pintu, self.ruang, 1).ambang_pintu())
        self.assertTrue(Lorong(self.ruang, self.pintu, 1).ambang_pintu())

    def test_penghubung_lain_bukan_ambang_pintu(self):
        self.assertFalse(Lorong(self.pintu, self.simpang, 5).ambang_pintu())
        self.assertFalse(Lorong(self.simpang, self.ruang, 5).ambang_pintu())          # ruangan tanpa titik pintu
        self.assertFalse(Tangga(self.simpang, Persimpangan("P2", "Simpang", 2, "K10", (5, 0)), 4).ambang_pintu())

    def test_ambang_pintu_tetap_dihitung_dalam_rute(self):
        hasil = PencariRute(graf_pintu()).cari("R1", "R2", RuteBiasa())
        self.assertEqual(hasil.total_jarak, 1 + 7 + 1)
        self.assertEqual(hasil.langkah(), ["Berjalan lewat lorong dari Ruang 1 ke Ruang 2 (9 m)"])


@BUTUH_LAYAR
class TesTataLetakLuar(unittest.TestCase):
    def test_k02_di_barat_dan_k10_di_timur_sejauh_panjang_jalur(self):
        graf = graf_luar(jarak_k10=30, jarak_k02=10)
        posisi = tata_letak_luar(titik_luar_tetangga(graf, [graf.ambil_simpul("HUB")]))
        self.assertAlmostEqual(posisi["AL02"][0], -10)
        self.assertAlmostEqual(posisi["AL10"][0], 30)
        self.assertAlmostEqual(posisi["AL02"][1], 0, places=6)
        self.assertAlmostEqual(posisi["AL10"][1], 0, places=6)

    def test_satu_titik_di_timur_dan_tiga_titik_tersebar_barat_utara_timur(self):
        hub = AreaTerbuka("HUB", "Area Luar", 1, "LUAR", (0, 0))
        titik = [AreaTerbuka(f"T{i}", f"T{i}", 1, f"K0{i}", (0, 0)) for i in (1, 2, 3)]
        self.assertAlmostEqual(tata_letak_luar([(titik[0], hub, 10)])["T1"][0], 10)
        posisi = tata_letak_luar([(t, hub, 10) for t in titik])
        self.assertAlmostEqual(posisi["T1"][0], -10)                    # barat
        self.assertAlmostEqual(posisi["T2"][1], -10)                    # utara (y ke bawah, jadi negatif)
        self.assertAlmostEqual(posisi["T3"][0], 10)                     # timur

    def test_titik_yang_bukan_area_terbuka_atau_bukan_jalur_luar_tidak_ikut(self):
        graf = graf_luar()
        ikut = {t[0].id for t in titik_luar_tetangga(graf, [graf.ambil_simpul("HUB")])}
        self.assertEqual(ikut, {"AL10", "AL02"})                        # TG10 dan PG02 hanya tersambung lewat ramp


@BUTUH_LAYAR
class TesTampilanAreaLuar(unittest.TestCase):
    def buka(self, graf, gedung, lantai):
        akar = tk.Tk()
        akar.withdraw()
        self.addCleanup(hancurkan, akar)
        kanvas = KanvasPeta(akar, graf, width=800, height=400)
        kanvas.tampilkan_lantai(gedung, lantai)
        return kanvas

    @staticmethod
    def teks(kanvas, tag="label"):
        return [kanvas.itemcget(i, "text") for i in kanvas.find_withtag(tag) if kanvas.type(i) == "text"]

    def test_area_luar_menampilkan_titik_area_luar_k10_dan_k02(self):
        graf = graf_luar()
        kanvas = self.buka(graf, "LUAR", 1)
        teks = self.teks(kanvas)
        for nama in ("Area Luar", "Area Luar K10", "Area Luar K02"):
            self.assertIn(nama, teks)
        self.assertEqual(len(kanvas.find_withtag("simpul")), 3)
        self.assertEqual(len(kanvas.find_withtag("sisi")), 2)           # dua jalur luar tergambar

    def test_posisi_sesuai_arah_dan_skala_jalur(self):
        graf = graf_luar(jarak_k10=30, jarak_k02=10)
        kanvas = self.buka(graf, "LUAR", 1)
        x = {i: kanvas.posisi_kanvas(graf.ambil_simpul(i))[0] for i in ("AL02", "HUB", "AL10")}
        self.assertLess(x["AL02"], x["HUB"])
        self.assertLess(x["HUB"], x["AL10"])
        self.assertAlmostEqual((x["AL10"] - x["HUB"]) / (x["HUB"] - x["AL02"]), 3.0, places=3)

    def test_titik_luar_bisa_diklik_di_area_luar(self):
        graf = graf_luar()
        kanvas = self.buka(graf, "LUAR", 1)
        hasil = []
        kanvas.atur_klik(lambda simpul, sisi: hasil.append((simpul, sisi)))
        kanvas.klik_di(*kanvas.posisi_kanvas(graf.ambil_simpul("AL10")))
        self.assertEqual(hasil[0][0].id, "AL10")

    def test_titik_luar_menyebut_ramp_ke_gedungnya(self):
        kanvas = self.buka(graf_luar(), "LUAR", 1)
        teks = self.teks(kanvas)
        self.assertIn("ramp -> K10", teks)
        self.assertIn("ramp -> K02", teks)

    def test_titik_luar_tetap_tampil_di_peta_gedungnya(self):
        graf = graf_luar()
        self.assertIn("Area Luar K02", self.teks(self.buka(graf, "K02", 1)))
        self.assertIn("Area Luar K10", self.teks(self.buka(graf, "K10", 1)))

    def test_jalur_luar_punya_gaya_dan_legenda_sendiri(self):
        graf = graf_luar()
        next(s for s in graf.daftar_sisi() if isinstance(s, JalurLuar)).tandai_rusak("tergenang")
        kanvas = self.buka(graf, "LUAR", 1)
        self.assertEqual(sorted(self.teks(kanvas, "legenda")), ["jalur luar", "rusak (dilaporkan)"])

    def test_langkah_jalur_luar_tersorot_di_area_luar(self):
        graf = graf_luar()
        hasil = PencariRute(graf).cari("HUB", "TG10", RuteBiasa())
        kanvas = self.buka(graf, "K10", 1)
        kanvas.tampilkan_rute(hasil)
        kanvas.sorot_langkah(0)                                         # langkah pertama: jalur luar dari hub
        self.assertEqual(kanvas.lantai_aktif, ("LUAR", 1))
        tebal = [i for i in kanvas.find_withtag("rute")
                 if kanvas.type(i) == "line" and float(kanvas.itemcget(i, "width")) == 9]
        self.assertEqual(len(tebal), 1)


@BUTUH_LAYAR
class TesGarisPintuRuangan(unittest.TestCase):
    def setUp(self):
        self.graf = graf_pintu()
        self.akar = tk.Tk()
        self.akar.withdraw()
        self.addCleanup(hancurkan, self.akar)
        self.kanvas = KanvasPeta(self.akar, self.graf, width=600, height=400)
        self.kanvas.tampilkan_lantai("K10", 1)
        self.titik = {s.id: s for s in self.graf.daftar_simpul()}

    def tengah(self, a, b):
        (x1, y1), (x2, y2) = self.kanvas.posisi_kanvas(self.titik[a]), self.kanvas.posisi_kanvas(self.titik[b])
        return (x1 + x2) / 2, (y1 + y2) / 2

    def test_garis_ke_ruangan_tidak_digambar_hanya_lorong_utama(self):
        self.assertEqual(len(self.kanvas.find_withtag("sisi")), 2)      # TG-D1 dan D1-D2; D-R tidak digambar

    def test_garis_ke_ruangan_tidak_bisa_diklik(self):
        self.assertIsNone(self.kanvas.sisi_di(*self.tengah("D1", "R1")))
        self.assertIsNotNone(self.kanvas.sisi_di(*self.tengah("TG", "D1")))

    def test_ruangan_tetap_bisa_diklik_sebagai_titik(self):
        self.assertEqual(self.kanvas.simpul_di(*self.kanvas.posisi_kanvas(self.titik["R1"])).id, "R1")

    def test_rute_ke_ruangan_tetap_tergambar(self):
        self.kanvas.tampilkan_rute(PencariRute(self.graf).cari("R1", "R2", RuteBiasa()))
        garis = [i for i in self.kanvas.find_withtag("rute") if self.kanvas.type(i) == "line"]
        self.assertEqual(len(garis), 3)                                 # R1-D1, D1-D2, D2-R2

    def test_ambang_pintu_rusak_tetap_terlihat_dan_bisa_dipilih(self):
        sisi = next(s for s in self.graf.daftar_sisi() if s.ambang_pintu())
        sisi.tandai_rusak("pintu terkunci")
        self.kanvas.gambar_denah()
        self.assertEqual(len(self.kanvas.find_withtag("rusak")), 1)
        self.assertIs(self.kanvas.sisi_di(*self.tengah(sisi.asal.id, sisi.tujuan.id)), sisi)


if __name__ == "__main__":
    unittest.main()
