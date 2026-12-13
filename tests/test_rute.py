"""Tes strategi rute, HasilRute, dan PencariRute (Dijkstra).
    python -m unittest discover -s tests -t . -v
"""
import math
import unittest
from pathlib import Path

from navigator import (GrafDenah, HasilRute, JalurLuar, Lorong, PemuatDenah, Persimpangan, PencariRute,
                       Ramp, RuteBiasa, RuteKursiRoda, RuteMobilitasTerbatas, StrategiRute, Tangga,
                       semua_strategi)

DENAH = Path(__file__).resolve().parent / "data_uji" / "denah_contoh.json"


def titik(id, lantai=1):
    return Persimpangan(id, id, lantai, "K10", (0.0, 0.0))


def graf_alternatif():
    """A ke B punya dua jalan: tangga langsung (10 m) atau ramp+lorong (24 m).
    Catatan: model tidak memeriksa lantai; validasi lantai ada di denah_tools.py."""
    g = GrafDenah()
    a, b, c = titik("A"), titik("B", 2), titik("C")
    for s in (a, b, c):
        g.tambah(s)
    g.tambah(Tangga(a, b, 10, 12))      # waktu 16,7 dtk
    g.tambah(Ramp(a, c, 12))            # waktu 12,5 dtk
    g.tambah(Lorong(c, b, 12))          # waktu 10,0 dtk  -> lewat ramp total 22,5 dtk
    return g


def ids(hasil):
    return [s.id for s in hasil.jalur]


class TesStrategi(unittest.TestCase):
    def setUp(self):
        a, b = titik("A"), titik("B")
        self.lorong, self.tangga, self.ramp = Lorong(a, b, 12), Tangga(a, b, 12), Ramp(a, b, 12)

    def test_strategi_abstrak(self):
        with self.assertRaises(TypeError):
            StrategiRute()

    def test_nama_profil_berbeda(self):
        nama = [s.nama() for s in semua_strategi()]
        self.assertEqual(nama, ["Biasa", "Mobilitas Terbatas", "Kursi Roda"])

    def test_biasa_memakai_waktu_tempuh(self):
        self.assertAlmostEqual(RuteBiasa().bobot_sisi(self.tangga), self.tangga.waktu_tempuh())

    def test_kursi_roda_menolak_tangga(self):
        s = RuteKursiRoda()
        self.assertTrue(math.isinf(s.bobot_sisi(self.tangga)))
        self.assertTrue(math.isfinite(s.bobot_sisi(self.ramp)))
        self.assertTrue(math.isfinite(s.bobot_sisi(self.lorong)))

    def test_mobilitas_terbatas_memberi_penalti(self):
        s = RuteMobilitasTerbatas()
        self.assertAlmostEqual(s.bobot_sisi(self.tangga), 3 * self.tangga.waktu_tempuh())
        self.assertAlmostEqual(s.bobot_sisi(self.lorong), self.lorong.waktu_tempuh())
        self.assertAlmostEqual(RuteMobilitasTerbatas(5).bobot_sisi(self.tangga), 5 * self.tangga.waktu_tempuh())

    def test_penalti_tidak_valid(self):
        with self.assertRaises(ValueError):
            RuteMobilitasTerbatas(0.5)

    def test_sisi_rusak_ditolak_semua_profil(self):
        self.lorong.tandai_rusak()
        for s in semua_strategi():
            self.assertTrue(math.isinf(s.bobot_sisi(self.lorong)))

    def test_simpul_boleh_bawaan(self):
        self.assertTrue(RuteBiasa().simpul_boleh(titik("A")))


class TesPencariRute(unittest.TestCase):
    def setUp(self):
        self.pencari = PencariRute(graf_alternatif())

    def test_polymorphism_graf_sama_rute_berbeda(self):
        """Inti polymorphism: graf yang sama, strategi berbeda, rute berbeda."""
        self.assertEqual(ids(self.pencari.cari("A", "B", RuteBiasa())), ["A", "B"])
        self.assertEqual(ids(self.pencari.cari("A", "B", RuteMobilitasTerbatas())), ["A", "C", "B"])
        self.assertEqual(ids(self.pencari.cari("A", "B", RuteKursiRoda())), ["A", "C", "B"])

    def test_waktu_dilaporkan_nyata_bukan_biaya(self):
        h = self.pencari.cari("A", "B", RuteMobilitasTerbatas())      # biaya berpenalti, waktu tidak
        self.assertAlmostEqual(h.waktu_detik, 12 / (1.2 * 0.8) + 12 / 1.2)
        self.assertAlmostEqual(h.total_jarak, 24)

    def test_dijkstra_memilih_biaya_terkecil(self):
        g = GrafDenah()
        a, b, c = titik("A"), titik("B"), titik("C")
        for s in (a, b, c):
            g.tambah(s)
        g.tambah(Lorong(a, b, 10)); g.tambah(Lorong(a, c, 3)); g.tambah(Lorong(c, b, 3))
        self.assertEqual(ids(PencariRute(g).cari(a, b, RuteBiasa())), ["A", "C", "B"])   # 6 m < 10 m

    def test_asal_sama_dengan_tujuan(self):
        h = self.pencari.cari("A", "A", RuteBiasa())
        self.assertTrue(h.ditemukan())
        self.assertEqual((ids(h), h.total_jarak), (["A"], 0))
        self.assertEqual(h.langkah(), ["Anda sudah berada di tujuan."])

    def test_id_tidak_ada(self):
        with self.assertRaises(KeyError):
            self.pencari.cari("A", "TIDAK-ADA", RuteBiasa())

    def test_tidak_tersambung(self):
        g = graf_alternatif()
        g.tambah(titik("Z"))
        h = PencariRute(g).cari("A", "Z", RuteBiasa())
        self.assertFalse(h.ditemukan())
        self.assertIn("tidak tersambung", h.pesan)

    def test_alasan_profil_bila_masih_ada_jalan_lain_yang_tidak_sesuai(self):
        """Ramp rusak, tangga masih ada: bagi Kursi Roda penyebabnya profil, bukan keterputusan."""
        g = graf_alternatif()
        ramp = next(s for s in g.daftar_sisi() if isinstance(s, Ramp))
        ramp.tandai_rusak()
        h = PencariRute(g).cari("A", "B", RuteKursiRoda())
        self.assertFalse(h.ditemukan())
        self.assertIn("sesuai profil Kursi Roda", h.pesan)
        self.assertNotIn("terputus", h.pesan)
        self.assertEqual(ids(PencariRute(g).cari("A", "B", RuteBiasa())), ["A", "B"])   # Biasa tetap lewat tangga

    def test_hujan_hanya_memperlambat_jalur_luar(self):
        g = GrafDenah()
        a, b = titik("A"), titik("B")
        g.tambah(a); g.tambah(b); g.tambah(JalurLuar(a, b, 40))
        p = PencariRute(g)
        kering, hujan = p.cari(a, b, RuteBiasa()), p.cari(a, b, RuteBiasa(), hujan=True)
        self.assertAlmostEqual(hujan.waktu_detik, kering.waktu_detik * 1.3)
        self.assertEqual(ids(kering), ids(hujan))


class TesDenahContoh(unittest.TestCase):
    def setUp(self):
        self.graf = PemuatDenah().muat(DENAH)
        self.pencari = PencariRute(self.graf)

    def test_rute_biasa_ke_lantai_2(self):
        h = self.pencari.cari("K10-1-PM", "K10-2-R201", RuteBiasa())
        self.assertEqual(ids(h), ["K10-1-PM", "K10-1-LB", "K10-1-TG", "K10-2-TG", "K10-2-R201"])
        self.assertAlmostEqual(h.total_jarak, 27)
        self.assertAlmostEqual(h.waktu_detik, 6 / 0.96 + 6 / 1.2 + 5 / 0.6 + 10 / 1.2)
        langkah = h.langkah()
        self.assertEqual(len(langkah), 4)
        self.assertTrue(any(l.startswith("Naik tangga") for l in langkah))
        self.assertTrue(langkah[0].startswith("Lewati ramp"))

    def test_mobilitas_terbatas_tetap_lewat_tangga_bila_satu_satunya(self):
        h = self.pencari.cari("K10-1-PM", "K10-2-R201", RuteMobilitasTerbatas())
        self.assertTrue(h.ditemukan())

    def test_kursi_roda_ke_lantai_2_ditolak_dengan_alasan(self):
        h = self.pencari.cari("K10-1-PM", "K10-2-R201", RuteKursiRoda())
        self.assertFalse(h.ditemukan())
        self.assertIn("Kursi Roda", h.pesan)
        self.assertEqual(h.langkah(), [])

    def test_kursi_roda_ke_gedung_lain_lewat_jalur_luar(self):
        h = self.pencari.cari("K10-1-PM", "K02-1-R101", RuteKursiRoda())
        self.assertEqual(ids(h), ["K10-1-PM", "K02-1-PM", "K02-1-R101"])
        self.assertAlmostEqual(h.total_jarak, 52)
        hujan = self.pencari.cari("K10-1-PM", "K02-1-R101", RuteKursiRoda(), hujan=True)
        self.assertGreater(hujan.waktu_detik, h.waktu_detik)

    def test_area_terbatas_ditolak_semua_profil(self):
        for s in semua_strategi():
            h = self.pencari.cari("K10-1-PM", "K10-3-AREA", s)
            self.assertFalse(h.ditemukan())
            self.assertIn("terbatas", h.pesan)

    def test_ramp_rusak_memutus_rute_dan_pulih_setelah_diperbaiki(self):
        pm = self.graf.ambil_simpul("K10-1-PM")
        ramp = next(s for s in self.graf.tetangga(pm) if isinstance(s, Ramp))
        ramp.tandai_rusak("tertutup material")
        h = self.pencari.cari("K10-1-PM", "K10-1-R101", RuteKursiRoda())
        self.assertFalse(h.ditemukan())
        self.assertIn("terputus karena ada fasilitas yang dilaporkan rusak", h.pesan)   # bukan pesan profil
        self.assertNotIn("sesuai profil", h.pesan)
        ramp.perbaiki()
        self.assertTrue(self.pencari.cari("K10-1-PM", "K10-1-R101", RuteKursiRoda()).ditemukan())


class TesHasilRute(unittest.TestCase):
    def test_hasil_gagal(self):
        h = HasilRute.gagal("alasan")
        self.assertFalse(h.ditemukan())
        self.assertEqual((h.pesan, h.jalur, h.sisi, h.total_jarak), ("alasan", [], [], 0))
        self.assertIn("alasan", h.ringkasan())

    def test_jumlah_sisi_harus_sesuai(self):
        with self.assertRaises(ValueError):
            HasilRute.berhasil([titik("A"), titik("B")], [], 0)

    def test_ringkasan_dan_getter_hanya_baca(self):
        a, b = titik("A"), titik("B")
        h = HasilRute.berhasil([a, b], [Lorong(a, b, 12)], 10)
        self.assertIn("12 m", h.ringkasan())
        h.jalur.append(None)                      # mengubah salinan tidak boleh memengaruhi objek
        self.assertEqual(len(h.jalur), 2)
        with self.assertRaises(AttributeError):
            h.pesan = "ubah"


if __name__ == "__main__":
    unittest.main()
