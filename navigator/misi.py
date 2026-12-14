"""MisiTantangan: satu misi acak "temukan ruangan ini sebelum waktu habis"."""
import random

from .graf import GrafDenah
from .pencari import PencariRute
from .simpul import PintuMasuk, Ruangan, Simpul
from .strategi import RuteBiasa


class MisiTantangan:
    """Berisi titik asal, ruangan tujuan, dan batas waktu. Nilainya tidak bisa diubah setelah dibuat."""

    BATAS_BAWAAN = 30           # ASUMSI: detik untuk menemukan ruangan
    SKOR_DASAR = 100            # ASUMSI: skor bila benar tepat di batas waktu
    SKOR_BONUS = 900            # ASUMSI: tambahan bila dijawab seketika (skor maksimal 1000)

    def __init__(self, asal: Simpul, tujuan: Simpul, batas_detik: int = BATAS_BAWAAN):
        if asal.id == tujuan.id:
            raise ValueError("Asal dan tujuan misi harus berbeda.")
        if batas_detik <= 0:
            raise ValueError("Batas waktu harus lebih dari 0 detik.")
        self.__asal, self.__tujuan, self.__batas_detik = asal, tujuan, batas_detik

    @property
    def asal(self) -> Simpul:
        return self.__asal

    @property
    def tujuan(self) -> Simpul:
        return self.__tujuan

    @property
    def batas_detik(self) -> int:
        return self.__batas_detik

    @classmethod
    def buat_acak(cls, graf: GrafDenah, acak=None, batas_detik: int = BATAS_BAWAAN) -> "MisiTantangan":
        """Memilih asal (ruangan atau pintu) dan tujuan (ruangan) secara acak.
        Hanya pasangan yang punya rute yang dipakai. 'acak' bisa diisi random.Random(n) untuk pengujian."""
        acak = acak or random.Random()
        semua = graf.daftar_simpul()
        daftar_asal = [s for s in semua if isinstance(s, (Ruangan, PintuMasuk))]
        daftar_tujuan = [s for s in semua if isinstance(s, Ruangan)]
        pasangan = [(a, t) for a in daftar_asal for t in daftar_tujuan if a.id != t.id]
        acak.shuffle(pasangan)
        pencari, strategi = PencariRute(graf), RuteBiasa()
        for asal, tujuan in pasangan:
            if pencari.cari(asal, tujuan, strategi).ditemukan():
                return cls(asal, tujuan, batas_detik)
        raise ValueError("Denah belum punya cukup ruangan yang tersambung untuk membuat misi.")

    def periksa(self, pilihan: Simpul, waktu_detik: float) -> bool:
        """True bila ruangan yang dipilih benar DAN masih dalam batas waktu."""
        return pilihan.id == self.__tujuan.id and waktu_detik <= self.__batas_detik

    def hitung_skor(self, waktu_detik: float) -> int:
        """Makin cepat makin tinggi; 0 bila melewati batas waktu."""
        if waktu_detik < 0:
            raise ValueError("Waktu tidak boleh negatif.")
        if waktu_detik > self.__batas_detik:
            return 0
        sisa = (self.__batas_detik - waktu_detik) / self.__batas_detik
        return self.SKOR_DASAR + round(self.SKOR_BONUS * sisa)
