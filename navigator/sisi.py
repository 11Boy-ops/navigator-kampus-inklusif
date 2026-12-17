"""Model sisi (penghubung antar simpul) pada denah gedung.

Hierarki pewarisan:
    Sisi (abstrak)
      |-- Lorong
      |     |-- Selasar
      |-- Tangga
      |-- Ramp
      |-- JalurLuar
Setiap turunan meng-override ramah_kursi_roda() dan waktu_tempuh().
"""
from abc import ABC, abstractmethod

from .simpul import Ruangan, TitikPintu

KONDISI_BAIK = "baik"
KONDISI_RUSAK = "rusak"

# Kecepatan jalan dasar (meter/detik). Ini ASUMSI awal dan boleh dikalibrasi ulang.
KECEPATAN_JALAN = 1.2


class Sisi(ABC):
    """Kelas induk abstrak untuk penghubung dua simpul. Sisi bersifat dua arah."""

    KATA_KERJA = "Berjalan lewat sisi"      # dipakai oleh petunjuk(); diganti tiap turunan

    def __init__(self, asal, tujuan, jarak_m: float):
        if jarak_m is None or jarak_m <= 0:
            raise ValueError("Jarak sisi harus lebih dari 0 meter.")
        if asal.id == tujuan.id:
            raise ValueError("Sisi tidak boleh menghubungkan simpul yang sama.")
        self.__asal = asal
        self.__tujuan = tujuan
        self.__jarak_m = float(jarak_m)
        self.__kondisi = KONDISI_BAIK
        self.__alasan_rusak = ""

    # ---- getter (read-only) ----
    @property
    def asal(self):
        return self.__asal

    @property
    def tujuan(self):
        return self.__tujuan

    @property
    def jarak_m(self) -> float:
        return self.__jarak_m

    @property
    def kondisi(self) -> str:
        return self.__kondisi

    @property
    def alasan_rusak(self) -> str:
        return self.__alasan_rusak

    # ---- perubahan kondisi hanya lewat method ini (encapsulation) ----
    def tandai_rusak(self, alasan: str = "") -> None:
        """Menandai sisi rusak, mis. ramp tertutup. Sisi rusak tidak bisa dilewati."""
        self.__kondisi = KONDISI_RUSAK
        self.__alasan_rusak = alasan

    def perbaiki(self) -> None:
        """Mengembalikan sisi ke kondisi baik."""
        self.__kondisi = KONDISI_BAIK
        self.__alasan_rusak = ""

    def bisa_dilewati(self) -> bool:
        """Sisi bisa dilewati selama kondisinya baik."""
        return self.__kondisi == KONDISI_BAIK

    def simpul_lain(self, simpul):
        """Mengembalikan ujung sisi yang berlawanan dengan simpul yang diberikan."""
        if simpul.id == self.__asal.id:
            return self.__tujuan
        if simpul.id == self.__tujuan.id:
            return self.__asal
        raise ValueError(f"{simpul.id} bukan ujung sisi ini.")

    def petunjuk(self, dari, ke) -> str:
        """Kalimat petunjuk untuk melewati sisi ini dari simpul 'dari' ke simpul 'ke'."""
        return f"{self.KATA_KERJA} dari {dari.nama} ke {ke.nama} ({self.jarak_m:.0f} m)"

    def ambang_pintu(self) -> bool:
        """True bila sisi ini hanya langkah dari titik di lorong ke pintu ruangannya.

        Pintu ruangan langsung membuka ke lorong utama, tidak ada lorong tersendiri di antaranya. Sisi
        seperti ini tetap dihitung dalam rute (jaraknya kecil), tetapi tidak digambar sebagai garis di peta."""
        ujung = (self.__asal, self.__tujuan)
        return any(isinstance(u, TitikPintu) for u in ujung) and any(isinstance(u, Ruangan) for u in ujung)

    # ---- method abstrak: perilaku berbeda di tiap kelas turunan ----
    @abstractmethod
    def ramah_kursi_roda(self) -> bool:
        """Apakah sisi dapat dilalui pengguna kursi roda."""

    @abstractmethod
    def waktu_tempuh(self, hujan: bool = False) -> float:
        """Estimasi waktu tempuh dalam detik."""

    # ---- pabrik objek dari dictionary (dipakai saat membaca denah.json) ----
    @classmethod
    def dari_dict(cls, data: dict, ambil_simpul) -> "Sisi":
        """Membuat sisi dari data. ambil_simpul(id) dipakai untuk mencari objek simpulnya."""
        kelas = _PETA_TIPE.get(data.get("tipe"))
        if kelas is None:
            raise ValueError(f"Tipe sisi tidak dikenal: {data.get('tipe')!r}")
        try:
            asal, tujuan = ambil_simpul(data["asal"]), ambil_simpul(data["tujuan"])
        except KeyError as galat:
            raise ValueError(f"Simpul pada sisi {data.get('asal')} - {data.get('tujuan')} tidak ditemukan: {galat}") from galat
        sisi = kelas._dari_data(data, asal, tujuan)
        if data.get("kondisi", KONDISI_BAIK) == KONDISI_RUSAK:
            sisi.tandai_rusak(data.get("alasan_rusak", ""))
        return sisi

    @classmethod
    def _dari_data(cls, data: dict, asal, tujuan) -> "Sisi":
        return cls(asal, tujuan, cls._jarak(data))

    @staticmethod
    def _jarak(data: dict) -> float:
        if data.get("jarak_m") is None:
            raise ValueError(f"Jarak sisi {data.get('asal')} - {data.get('tujuan')} belum diisi.")
        return float(data["jarak_m"])

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.asal.id!r} - {self.tujuan.id!r}, {self.jarak_m} m)"


class Lorong(Sisi):
    """Lorong datar di dalam gedung."""

    KATA_KERJA = "Berjalan lewat lorong"

    def ramah_kursi_roda(self) -> bool:
        return True

    def waktu_tempuh(self, hujan: bool = False) -> float:
        return self.jarak_m / KECEPATAN_JALAN


class Selasar(Lorong):
    """Selasar atau teras beratap yang datar, biasanya di luar ruangan tertutup. Sifatnya sama dengan lorong."""

    KATA_KERJA = "Berjalan lewat selasar"


class Tangga(Sisi):
    """Tangga: tidak ramah kursi roda dan lebih lambat dilalui."""

    FAKTOR_KECEPATAN = 0.5      # ASUMSI: kecepatan di tangga setengah kecepatan jalan

    def __init__(self, asal, tujuan, jarak_m, jumlah_anak_tangga: int = 0):
        super().__init__(asal, tujuan, jarak_m)
        if jumlah_anak_tangga < 0:
            raise ValueError("Jumlah anak tangga tidak boleh negatif.")
        self.__jumlah_anak_tangga = jumlah_anak_tangga

    @property
    def jumlah_anak_tangga(self) -> int:
        return self.__jumlah_anak_tangga

    def ramah_kursi_roda(self) -> bool:
        return False

    def waktu_tempuh(self, hujan: bool = False) -> float:
        return self.jarak_m / (KECEPATAN_JALAN * self.FAKTOR_KECEPATAN)

    def petunjuk(self, dari, ke) -> str:
        """Method overriding: petunjuk tangga menyebut arah (naik/turun) dan jumlah anak tangga."""
        arah = "Naik" if ke.lantai > dari.lantai else "Turun"
        anak = f", {self.jumlah_anak_tangga} anak tangga" if self.jumlah_anak_tangga else ""
        return f"{arah} tangga dari {dari.nama} (lantai {dari.lantai}) ke {ke.nama} (lantai {ke.lantai}){anak}"

    @classmethod
    def _dari_data(cls, data: dict, asal, tujuan) -> "Tangga":
        return cls(asal, tujuan, cls._jarak(data), int(data.get("jumlah_anak_tangga") or 0))


class Ramp(Sisi):
    """Ramp: ramah kursi roda, sedikit lebih lambat dari lorong."""

    FAKTOR_KECEPATAN = 0.8      # ASUMSI
    KATA_KERJA = "Lewati ramp"

    def __init__(self, asal, tujuan, jarak_m, kemiringan: float = 0.0):
        super().__init__(asal, tujuan, jarak_m)
        self.__kemiringan = float(kemiringan)       # dalam persen

    @property
    def kemiringan(self) -> float:
        return self.__kemiringan

    def ramah_kursi_roda(self) -> bool:
        return True

    def waktu_tempuh(self, hujan: bool = False) -> float:
        return self.jarak_m / (KECEPATAN_JALAN * self.FAKTOR_KECEPATAN)

    @classmethod
    def _dari_data(cls, data: dict, asal, tujuan) -> "Ramp":
        return cls(asal, tujuan, cls._jarak(data), data.get("kemiringan") or 0.0)


class JalurLuar(Sisi):
    """Jalur di luar gedung (mis. K10 ke K02). Waktu tempuh terpengaruh hujan."""

    PENALTI_HUJAN = 1.3         # ASUMSI: jalan 30% lebih lambat saat hujan
    KATA_KERJA = "Berjalan lewat jalur luar"

    def ramah_kursi_roda(self) -> bool:
        return True

    def waktu_tempuh(self, hujan: bool = False) -> float:
        dasar = self.jarak_m / KECEPATAN_JALAN
        return dasar * self.PENALTI_HUJAN if hujan else dasar


# Pemetaan nilai kolom 'tipe' pada denah.json ke kelas yang sesuai
_PETA_TIPE = {"lorong": Lorong, "selasar": Selasar, "tangga": Tangga, "ramp": Ramp, "jalur_luar": JalurLuar}
