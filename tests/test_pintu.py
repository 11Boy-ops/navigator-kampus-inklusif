"""Tes PintuTanpaRamp: hanya pintu ber-ramp yang boleh dipakai pengguna kursi roda."""
import unittest

from navigator import (AreaTerbuka, GrafDenah, Lorong, PencariRute, PintuMasuk, PintuTanpaRamp, Ramp, Ruangan,
                       RuteBiasa, RuteKursiRoda, Simpul)


class TesPintuTanpaRamp(unittest.TestCase):
    def setUp(self):
        luar = AreaTerbuka("AL", "Area Luar", 1, "K10", (0, -4))
        utara = PintuMasuk("PU", "Pintu Utara", 1, "K10", (0, 0))
        ruang = Ruangan("R", "Ruang 1", 1, "K10", (5, 0))
        selatan = PintuTanpaRamp("PS", "Pintu Selatan", 1, "K10", (9, 0))
        self.graf = GrafDenah()
        for objek in (luar, utara, ruang, selatan, Ramp(luar, utara, 4), Lorong(utara, ruang, 5),
                      Lorong(ruang, selatan, 4)):
            self.graf.tambah(objek)
        self.cari = PencariRute(self.graf).cari

    def test_kursi_roda_masuk_lewat_ramp_utara(self):
        self.assertTrue(self.cari("AL", "R", RuteKursiRoda()).ditemukan())

    def test_kursi_roda_ditolak_di_pintu_tanpa_ramp_dengan_alasan(self):
        for asal, tujuan in (("PS", "R"), ("R", "PS")):
            hasil = self.cari(asal, tujuan, RuteKursiRoda())
            self.assertFalse(hasil.ditemukan())
            self.assertIn("tidak punya ramp", hasil.pesan)

    def test_profil_biasa_tetap_boleh(self):
        self.assertTrue(self.cari("PS", "R", RuteBiasa()).ditemukan())

    def test_dibaca_dari_data_denah(self):
        pintu = Simpul.dari_dict({"id": "P", "nama": "P", "tipe": "pintu_tanpa_ramp", "lantai": 1,
                                  "gedung": "K10", "x": 0, "y": 0})
        self.assertIsInstance(pintu, PintuTanpaRamp)
        self.assertIsInstance(pintu, PintuMasuk)


if __name__ == "__main__":
    unittest.main()
