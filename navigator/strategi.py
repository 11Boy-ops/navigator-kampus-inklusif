"""Strategi rute: menentukan "biaya" melewati sebuah sisi sesuai profil pengguna.

Pola Strategy: PencariRute (Dijkstra) tidak tahu apa pun tentang profil. Ia hanya
bertanya ke strategi, "berapa biaya melewati sisi ini?". Graf yang sama bisa
menghasilkan rute berbeda hanya dengan mengganti strategi.

Hierarki pewarisan:
    StrategiRute (abstrak)
      |-- RuteBiasa               : rute tercepat, semua sisi boleh
      |-- RuteMobilitasTerbatas   : sisi tidak ramah kursi roda (tangga) diberi penalti
      |-- RuteKursiRoda           : sisi tidak ramah kursi roda DITOLAK
"""
import math
from abc import ABC, abstractmethod


class StrategiRute(ABC):
    """Kelas induk abstrak untuk profil rute."""

    NAMA = "Strategi"

    def nama(self) -> str:
        """Nama profil yang ditampilkan di antarmuka."""
        return self.NAMA

    def simpul_boleh(self, simpul) -> bool:
        """Apakah simpul boleh dilewati menurut profil ini. Bawaan: boleh.

        Catatan: area terbatas sudah ditolak oleh Simpul.bisa_diakses() itu sendiri.
        """
        return True

    @abstractmethod
    def bobot_sisi(self, sisi, hujan: bool = False) -> float:
        """Biaya (satuan: detik) untuk melewati sisi. math.inf berarti sisi tidak boleh dilewati."""

    def _bobot_dasar(self, sisi, hujan: bool) -> float:
        """Biaya dasar untuk semua profil: waktu tempuh nyata, atau tak hingga bila sisi rusak."""
        if not sisi.bisa_dilewati():
            return math.inf
        return sisi.waktu_tempuh(hujan)


class RuteBiasa(StrategiRute):
    """Rute tercepat. Semua jenis sisi boleh dilewati (selama tidak rusak)."""

    NAMA = "Biasa"

    def bobot_sisi(self, sisi, hujan: bool = False) -> float:
        return self._bobot_dasar(sisi, hujan)


class RuteMobilitasTerbatas(StrategiRute):
    """Untuk lansia atau cedera kaki: sisi yang tidak ramah kursi roda (tangga) dihindari
    dengan penalti, tetapi tetap boleh dipakai bila tidak ada jalan lain."""

    NAMA = "Mobilitas Terbatas"

    def __init__(self, penalti_tangga: float = 3.0):
        if penalti_tangga < 1:
            raise ValueError("Penalti harus >= 1 (1 berarti tanpa penalti).")
        self.__penalti_tangga = float(penalti_tangga)    # ASUMSI awal: biaya tangga 3x lipat

    @property
    def penalti_tangga(self) -> float:
        return self.__penalti_tangga

    def bobot_sisi(self, sisi, hujan: bool = False) -> float:
        dasar = self._bobot_dasar(sisi, hujan)
        # Memakai ramah_kursi_roda() (polymorphism), bukan memeriksa jenis kelas sisinya.
        if math.isinf(dasar) or sisi.ramah_kursi_roda():
            return dasar
        return dasar * self.__penalti_tangga


class RuteKursiRoda(StrategiRute):
    """Pengguna kursi roda: sisi yang tidak ramah kursi roda ditolak total."""

    NAMA = "Kursi Roda"

    def simpul_boleh(self, simpul) -> bool:
        """Method overriding: titik yang tidak ramah kursi roda (pintu tanpa ramp) ditolak."""
        return simpul.ramah_kursi_roda()

    def bobot_sisi(self, sisi, hujan: bool = False) -> float:
        if not sisi.ramah_kursi_roda():
            return math.inf
        return self._bobot_dasar(sisi, hujan)


def semua_strategi() -> list:
    """Daftar profil untuk pilihan di antarmuka (dropdown)."""
    return [RuteBiasa(), RuteMobilitasTerbatas(), RuteKursiRoda()]
