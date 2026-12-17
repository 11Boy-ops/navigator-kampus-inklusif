"""Tes audit aksesibilitas di data/denah_tools.py."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "data"))
import denah_tools  # noqa: E402


def denah(tipe_pintu):
    def s(i, tipe, x):
        return {"id": i, "tipe": tipe, "nama": i, "gedung": "K02", "lantai": 1, "x": x, "y": 0}
    def e(a, b, jarak):
        return {"asal": a, "tujuan": b, "tipe": "lorong", "jarak_m": jarak}
    return {"gedung": [{"kode": "K02", "lantai": [1]}], "simpul": [s("AL", "area_terbuka", 0), s("P", tipe_pintu, 5), s("R", "ruangan", 10)],
            "sisi": [e("AL", "P", 5), e("P", "R", 5)]}


class TesAuditKursiRoda(unittest.TestCase):
    def test_pintu_tanpa_ramp_membuat_ruangan_tak_terjangkau_kursi_roda(self):
        galat, _, tak = denah_tools.cek(denah("pintu_tanpa_ramp"))
        self.assertEqual(galat, [])
        self.assertEqual(tak, ["R (R)"])

    def test_pintu_berramp_tetap_terjangkau(self):
        galat, _, tak = denah_tools.cek(denah("persimpangan"))
        self.assertEqual(galat, [])
        self.assertEqual(tak, [])


if __name__ == "__main__":
    unittest.main()
