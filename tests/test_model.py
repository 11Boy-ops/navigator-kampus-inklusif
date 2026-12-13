"""Tes otomatis untuk model denah. Jalankan dari folder proyek:
    python -m unittest discover -s tests -t . -v
"""
import tempfile
import unittest
from pathlib import Path

from navigator import (AreaTerbuka, GrafDenah, JalurLuar, Lorong, PemuatDenah, Persimpangan,
                       PintuMasuk, Ramp, Ruangan, RuangTerbatas, Simpul, Sisi, Tangga)

DENAH = Path(__file__).resolve().parent / "data_uji" / "denah_contoh.json"


def ruang(id="R1", **kw):
    return Ruangan(id, "Ruang " + id, 1, "K10", (0.0, 0.0), **kw)


class TesEncapsulation(unittest.TestCase):
    def test_simpul_abstrak_tidak_bisa_dibuat(self):
        with self.assertRaises(TypeError):
            Simpul("X", "X", 1, "K10", (0, 0))

    def test_atribut_hanya_baca(self):
        with self.assertRaises(AttributeError):
            ruang().id = "BARU"

    def test_setter_kapasitas_divalidasi(self):
        r = ruang(kapasitas=30)
        r.kapasitas = 40
        self.assertEqual(r.kapasitas, 40)
        with self.assertRaises(ValueError):
            r.kapasitas = -1

    def test_kondisi_sisi_diubah_lewat_method(self):
        s = Lorong(ruang("A"), ruang("B"), 5)
        self.assertTrue(s.bisa_dilewati())
        s.tandai_rusak("lantai licin")
        self.assertFalse(s.bisa_dilewati())
        self.assertEqual(s.alasan_rusak, "lantai licin")
        s.perbaiki()
        self.assertTrue(s.bisa_dilewati())
        with self.assertRaises(AttributeError):
            s.kondisi = "rusak"

    def test_jarak_tidak_valid(self):
        with self.assertRaises(ValueError):
            Lorong(ruang("A"), ruang("B"), 0)


class TesInheritanceDanPolymorphism(unittest.TestCase):
    def setUp(self):
        a, b = ruang("A"), ruang("B")
        self.sisi = {k: k_cls(a, b, 10) for k, k_cls in
                     {"lorong": Lorong, "tangga": Tangga, "ramp": Ramp, "luar": JalurLuar}.items()}

    def test_semua_turunan_sisi(self):
        for s in self.sisi.values():
            self.assertIsInstance(s, Sisi)

    def test_overriding_ramah_kursi_roda(self):
        self.assertTrue(self.sisi["lorong"].ramah_kursi_roda())
        self.assertTrue(self.sisi["ramp"].ramah_kursi_roda())
        self.assertTrue(self.sisi["luar"].ramah_kursi_roda())
        self.assertFalse(self.sisi["tangga"].ramah_kursi_roda())

    def test_overriding_waktu_tempuh(self):
        w = {k: s.waktu_tempuh() for k, s in self.sisi.items()}
        self.assertGreater(w["tangga"], w["ramp"])
        self.assertGreater(w["ramp"], w["lorong"])
        self.assertGreater(self.sisi["luar"].waktu_tempuh(hujan=True), w["luar"])
        self.assertEqual(self.sisi["lorong"].waktu_tempuh(hujan=True), w["lorong"])

    def test_ruang_terbatas_selalu_ditolak(self):
        t = RuangTerbatas("T", "Terbatas", 3, "K10", (0, 0))
        self.assertFalse(t.bisa_diakses())
        self.assertTrue(Persimpangan("P", "P", 1, "K10", (0, 0)).bisa_diakses())

    def test_jenis_tiap_kelas(self):
        jenis = {type(s).__name__: s.jenis() for s in [
            ruang(), Persimpangan("P", "P", 1, "K10", (0, 0)), PintuMasuk("M", "M", 1, "K10", (0, 0)),
            AreaTerbuka("O", "O", 1, "K10", (0, 0)), RuangTerbatas("T", "T", 3, "K10", (0, 0))]}
        self.assertEqual(len(set(jenis.values())), 5)

    def test_strategi_didelegasikan(self):
        class TolakSemua:
            def simpul_boleh(self, simpul): return False
        self.assertFalse(ruang().bisa_diakses(TolakSemua()))


class TesGrafDenah(unittest.TestCase):
    def setUp(self):
        self.g = GrafDenah()
        self.a, self.b = ruang("A"), ruang("B")
        self.g.tambah(self.a)                       # overload: Simpul
        self.g.tambah(self.b)

    def test_overload_sisi_dan_dua_arah(self):
        s = Lorong(self.a, self.b, 5)
        self.g.tambah(s)                            # overload: Sisi
        self.assertIs(self.g.tetangga(self.a)[0], s)
        self.assertIs(self.g.tetangga(self.b)[0], s)
        self.assertIs(s.simpul_lain(self.a), self.b)

    def test_overload_dict(self):
        self.g.tambah({"id": "C", "nama": "C", "lantai": 1, "gedung": "K10", "tipe": "ruangan", "x": 1, "y": 2})
        self.g.tambah({"asal": "A", "tujuan": "C", "jarak_m": 4, "tipe": "tangga", "jumlah_anak_tangga": 12})
        self.assertEqual(len(self.g.daftar_simpul()), 3)
        self.assertIsInstance(self.g.daftar_sisi()[0], Tangga)

    def test_tipe_tidak_didukung(self):
        with self.assertRaises(TypeError):
            self.g.tambah("bukan simpul")

    def test_data_tidak_valid(self):
        with self.assertRaises(ValueError):
            self.g.tambah(ruang("A"))                                   # ID ganda
        with self.assertRaises(ValueError):
            self.g.tambah(Lorong(self.a, ruang("Z"), 3))               # ujung belum ada di graf
        self.g.tambah(Lorong(self.a, self.b, 3))
        with self.assertRaises(ValueError):
            self.g.tambah(Lorong(self.b, self.a, 3))                   # sisi ganda
        with self.assertRaises(KeyError):
            self.g.ambil_simpul("TIDAK-ADA")

    def test_status_rusak_berlaku_dua_arah(self):
        s = Lorong(self.a, self.b, 5)
        self.g.tambah(s)
        self.g.tetangga(self.a)[0].tandai_rusak()
        self.assertFalse(self.g.tetangga(self.b)[0].bisa_dilewati())


class TesPemuatDenah(unittest.TestCase):
    def test_memuat_data_contoh(self):
        g = PemuatDenah().muat(DENAH)
        self.assertEqual((len(g.daftar_simpul()), len(g.daftar_sisi())), (10, 9))
        self.assertIsInstance(g.ambil_simpul("K10-3-AREA"), RuangTerbatas)
        self.assertEqual(g.ambil_simpul("K10-1-R101").kapasitas, 30)
        tipe = [type(s) for s in g.daftar_sisi()]
        self.assertEqual(tipe.count(Tangga), 2)
        self.assertEqual(tipe.count(JalurLuar), 1)
        self.assertEqual(tipe.count(Ramp), 1)

    def test_tetangga_dari_data(self):
        g = PemuatDenah().muat(DENAH)
        pm = g.ambil_simpul("K10-1-PM")
        self.assertEqual({s.simpul_lain(pm).id for s in g.tetangga(pm)}, {"K10-1-LB", "K02-1-PM"})

    def test_file_tidak_ada(self):
        with self.assertRaises(FileNotFoundError):
            PemuatDenah().muat("tidak_ada.json")

    def test_json_rusak_dan_tipe_salah(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.json"
            p.write_text("{rusak", encoding="utf-8")
            with self.assertRaises(ValueError):
                PemuatDenah().muat(p)
            p.write_text('{"simpul":[{"id":"A","nama":"A","lantai":1,"gedung":"K10","tipe":"aneh","x":0,"y":0}]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                PemuatDenah().muat(p)


if __name__ == "__main__":
    unittest.main()
