"""Model simpul (titik) pada denah gedung.

Hierarki pewarisan:
    Simpul (abstrak)
      |-- Ruangan
      |-- Persimpangan
      |     |-- TitikPintu  (titik di lorong depan pintu; tanpa label)
      |-- PintuMasuk
      |     |-- PintuTanpaRamp  (menolak pengguna kursi roda)
      |-- AreaTerbuka
      |-- RuangTerbatas   (meng-override bisa_diakses)
"""
from abc import ABC, abstractmethod


class Simpul(ABC):
    """Kelas induk abstrak untuk semua titik pada denah.

    Encapsulation:
      - atribut private  (__nama, dst.)  hanya bisa dibaca lewat property;
      - atribut protected (_koordinat)   boleh dipakai kelas turunan.
    """

    def __init__(self, id, nama, lantai, gedung, koordinat, kode=None):
        if not id:
            raise ValueError("ID simpul tidak boleh kosong.")
        self.__id = id                  # private
        self.__nama = nama              # private
        self.__lantai = lantai          # private
        self.__gedung = gedung          # private
        self._koordinat = koordinat     # protected: (x, y) dalam meter pada sketsa
        self.__kode = kode or ""        # private: kode singkat ruangan, mis. K10.01.06 (opsional)

    # ---- getter (read-only): nilai tidak bisa diubah dari luar kelas ----
    @property
    def id(self) -> str:
        return self.__id

    @property
    def nama(self) -> str:
        return self.__nama

    @property
    def kode(self) -> str:
        return self.__kode

    @property
    def label_peta(self) -> str:
        """Tulisan di peta: kode singkat bila ada, jika tidak nama lengkap. Nama panjang tidak memenuhi peta."""
        return self.__kode or self.__nama

    @property
    def lantai(self) -> int:
        return self.__lantai

    @property
    def gedung(self) -> str:
        return self.__gedung

    @property
    def koordinat(self) -> tuple:
        return self._koordinat

    def ramah_kursi_roda(self) -> bool:
        """Apakah titik ini bisa dipakai pengguna kursi roda."""
        return True

    @property
    def berlabel(self) -> bool:
        """Apakah nama titik ditulis di peta dan titiknya bisa diklik."""
        return True

    def bisa_diakses(self, strategi=None) -> bool:
        """Apakah simpul boleh dilewati menurut sebuah strategi rute.

        Tanpa strategi, simpul dianggap bisa diakses. Dengan strategi, keputusan
        didelegasikan ke strategi.simpul_boleh() (polymorphism pada strategi).
        """
        return True if strategi is None else strategi.simpul_boleh(self)

    @abstractmethod
    def jenis(self) -> str:
        """Nama jenis simpul. Wajib diimplementasikan kelas turunan."""

    # ---- pabrik objek dari dictionary (dipakai saat membaca denah.json) ----
    @classmethod
    def dari_dict(cls, data: dict) -> "Simpul":
        """Membuat objek simpul yang sesuai dengan kolom 'tipe' pada data."""
        tipe = data.get("tipe")
        kelas = _PETA_TIPE.get(tipe)
        if kelas is None:
            raise ValueError(f"Tipe simpul tidak dikenal: {tipe!r}")
        return kelas._dari_data(data)   # tiap kelas tahu cara membangun dirinya

    @classmethod
    def _dari_data(cls, data: dict) -> "Simpul":
        return cls(*cls._argumen_umum(data), kode=data.get("kode"))

    @staticmethod
    def _argumen_umum(data: dict) -> tuple:
        """Mengambil dan memeriksa isian yang dimiliki semua jenis simpul."""
        kurang = [k for k in ("id", "nama", "lantai", "gedung", "x", "y") if data.get(k) is None]
        if kurang:
            raise ValueError(f"Data simpul {data.get('id', '?')} belum lengkap, kurang: {', '.join(kurang)}")
        return data["id"], data["nama"], int(data["lantai"]), data["gedung"], (float(data["x"]), float(data["y"]))

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.id!r}, {self.nama!r})"


class Ruangan(Simpul):
    """Ruang kelas, laboratorium, atau kantor. Punya atribut tambahan: kapasitas."""

    def __init__(self, id, nama, lantai, gedung, koordinat, kapasitas=0, kode=None):
        super().__init__(id, nama, lantai, gedung, koordinat, kode)
        self.__kapasitas = 0
        self.kapasitas = kapasitas      # lewat setter agar nilainya divalidasi

    @property
    def kapasitas(self) -> int:
        return self.__kapasitas

    @kapasitas.setter
    def kapasitas(self, nilai: int) -> None:
        """Setter dengan validasi: kapasitas tidak boleh negatif."""
        if int(nilai) < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")
        self.__kapasitas = int(nilai)

    def jenis(self) -> str:
        return "Ruangan"

    @classmethod
    def _dari_data(cls, data: dict) -> "Ruangan":
        return cls(*cls._argumen_umum(data), kapasitas=data.get("kapasitas") or 0, kode=data.get("kode"))


class Persimpangan(Simpul):
    """Belokan, pertigaan, lobi, atau kaki dan puncak tangga."""

    def jenis(self) -> str:
        return "Persimpangan"


class TitikPintu(Persimpangan):
    """Titik di lorong tepat di depan pintu sebuah ruangan. Hanya penghubung: tidak diberi label
    di peta, tidak bisa diklik, dan tidak memecah petunjuk berjalan di lorong."""

    @property
    def berlabel(self) -> bool:
        """Method overriding: titik ini disembunyikan namanya."""
        return False

    def jenis(self) -> str:
        return "Titik Pintu"


class PintuMasuk(Simpul):
    """Pintu masuk gedung."""

    def jenis(self) -> str:
        return "Pintu Masuk"


class AreaTerbuka(Simpul):
    """Titik di area luar gedung."""

    def jenis(self) -> str:
        return "Area Terbuka"


class PintuTanpaRamp(PintuMasuk):
    """Pintu masuk yang tidak punya ramp, sehingga tidak bisa dipakai pengguna kursi roda."""

    def ramah_kursi_roda(self) -> bool:
        """Method overriding: tidak ramah kursi roda."""
        return False

    def jenis(self) -> str:
        return "Pintu Tanpa Ramp"


class RuangTerbatas(Simpul):
    """Area yang tidak boleh diakses sembarangan (mis. lantai 3 K10)."""

    def bisa_diakses(self, strategi=None) -> bool:
        """Method overriding: selalu ditolak, apa pun strategi rutenya."""
        return False

    def jenis(self) -> str:
        return "Ruang Terbatas"


# Pemetaan nilai kolom 'tipe' pada denah.json ke kelas yang sesuai
_PETA_TIPE = {
    "ruangan": Ruangan,
    "persimpangan": Persimpangan,
    "titik_pintu": TitikPintu,
    "pintu_masuk": PintuMasuk,
    "pintu_tanpa_ramp": PintuTanpaRamp,
    "area_terbuka": AreaTerbuka,
    "ruang_terbatas": RuangTerbatas,
}
