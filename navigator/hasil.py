"""Hasil pencarian rute: jalur, jarak, waktu, dan petunjuk langkah."""
from .simpul import PintuMasuk, TitikPintu
from .sisi import Lorong, Ramp, Selasar


class HasilRute:
    """Menyimpan hasil PencariRute.cari(). Dibuat lewat HasilRute.berhasil() atau HasilRute.gagal()."""

    def __init__(self, jalur, sisi, waktu_detik: float, pesan: str = ""):
        jalur, sisi = list(jalur), list(sisi)
        if jalur and len(sisi) != len(jalur) - 1:
            raise ValueError("Jumlah sisi harus tepat satu lebih sedikit dari jumlah simpul pada jalur.")
        self.__jalur = jalur                                  # urutan simpul dari asal ke tujuan
        self.__sisi = sisi                                    # sisi yang dilewati, berurutan
        self.__waktu_detik = float(waktu_detik)
        self.__pesan = pesan
        self.__total_jarak = sum(s.jarak_m for s in sisi)

    # ---- pabrik: dua cara resmi membuat hasil ----
    @classmethod
    def berhasil(cls, jalur, sisi, waktu_detik: float) -> "HasilRute":
        return cls(jalur, sisi, waktu_detik)

    @classmethod
    def gagal(cls, pesan: str) -> "HasilRute":
        return cls([], [], 0.0, pesan)

    # ---- getter (read-only) ----
    @property
    def jalur(self) -> list:
        return list(self.__jalur)

    @property
    def sisi(self) -> list:
        return list(self.__sisi)

    @property
    def total_jarak(self) -> float:
        return self.__total_jarak

    @property
    def waktu_detik(self) -> float:
        return self.__waktu_detik

    @property
    def waktu_menit(self) -> float:
        return self.__waktu_detik / 60

    @property
    def pesan(self) -> str:
        """Alasan kegagalan (kosong bila rute ditemukan)."""
        return self.__pesan

    def ditemukan(self) -> bool:
        return len(self.__jalur) > 0

    def ruas_langkah(self) -> list:
        """Daftar (awal, akhir) indeks jalur untuk tiap langkah. Lorong (atau ramp) berurutan yang hanya
        melewati pintu atau titik belok digabung menjadi satu langkah, sehingga satu langkah bisa terdiri
        dari beberapa sisi."""
        ruas = []
        for i, s in enumerate(self.__sisi):
            if ruas and type(s) in (Lorong, Ramp, Selasar) and type(self.__sisi[i - 1]) is type(s) and isinstance(self.__jalur[i], (TitikPintu, PintuMasuk)):
                ruas[-1] = (ruas[-1][0], i + 1)
            else:
                ruas.append((i, i + 1))
        return ruas

    def langkah(self) -> list:
        """Petunjuk per langkah. Teksnya dibuat oleh tiap jenis sisi (polymorphism)."""
        if not self.ditemukan():
            return []
        if len(self.__jalur) == 1:
            return ["Anda sudah berada di tujuan."]
        teks = []
        for a, b in self.ruas_langkah():
            sisi = self.__sisi[a]
            if b - a > 1:                  # gabungan: satu sisi sejenis sepanjang jumlah ruasnya
                sisi = type(sisi)(self.__jalur[a], self.__jalur[b], sum(s.jarak_m for s in self.__sisi[a:b]))
            teks.append(sisi.petunjuk(self.__jalur[a], self.__jalur[b]))
        return teks

    def ringkasan(self) -> str:
        if not self.ditemukan():
            return f"Rute tidak ditemukan. {self.__pesan}"
        waktu = f"{self.__waktu_detik:.0f} detik" if self.__waktu_detik < 90 else f"{self.waktu_menit:.1f} menit"
        return f"{self.__jalur[0].nama} -> {self.__jalur[-1].nama}: {self.__total_jarak:.0f} m, sekitar {waktu}"

    def __repr__(self) -> str:
        return f"HasilRute({self.ringkasan()})"
