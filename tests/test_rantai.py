"""Tes alat konversi rantai (arah + panjang cm -> koordinat meter dan sisi)."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
sys.path.insert(0, str(DATA))
import rantai_koordinat  # noqa: E402


def baris(i, dari="", arah="", cm=""):
    return {"id": i, "dari": dari, "arah": arah, "jarak_cm": cm}


class TesRantai(unittest.TestCase):
    TITIK = [{"id": i} for i in "ABCD"]

    def test_koordinat_dan_sisi_dengan_urutan_bebas(self):
        rantai = [baris("C", "B", "utara", "300"), baris("B", "A", "timur", "690"),
                  baris("A"), baris("D", "C", "tangga", "500")]
        koordinat, sisi, galat = rantai_koordinat.hitung(self.TITIK, rantai)
        self.assertEqual(galat, [])
        self.assertEqual(koordinat["B"], (6.9, 0))
        self.assertEqual(koordinat["C"], (6.9, -3))
        self.assertEqual(koordinat["D"], koordinat["C"])
        self.assertEqual(sorted((s["tipe"], s["jarak_m"]) for s in sisi),
                         [("lorong", "3"), ("lorong", "6.9"), ("tangga", "5")])

    def test_kesalahan_dilaporkan(self):
        rantai = [baris("A"), baris("B", "A", "kanan", "10"), baris("C", "A", "timur", "1.324"), baris("Z", "A", "timur", "1")]
        _, _, galat = rantai_koordinat.hitung(self.TITIK, rantai)
        teks = "\n".join(galat)
        for harus in ("kanan", "1.324", "Z tidak ada", "belum ada baris untuk D"):
            self.assertIn(harus, teks)

    def test_rantai_berputar(self):
        rantai = [baris("A"), baris("B", "C", "timur", "1"), baris("C", "B", "timur", "1"), baris("D", "A", "timur", "1")]
        _, _, galat = rantai_koordinat.hitung(self.TITIK, rantai)
        self.assertEqual(len(galat), 2)

    def test_folder_data_utama_ditolak(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rantai_koordinat.jalankan(DATA), 1)


if __name__ == "__main__":
    unittest.main()
