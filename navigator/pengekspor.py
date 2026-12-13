"""Pengekspor hasil rute ke berkas.

Hierarki pewarisan:
    Pengekspor (abstrak)
      |-- EksporCSV    : tabel langkah, bisa dibuka di Excel
      |-- EksporTeks   : ringkasan dan langkah dalam teks biasa
"""
import csv
from abc import ABC, abstractmethod
from pathlib import Path


class Pengekspor(ABC):
    """Kelas induk abstrak. Tiap turunan menentukan format berkasnya sendiri."""

    @abstractmethod
    def ekstensi(self) -> str:
        """Ekstensi berkas bawaan, mis. '.csv'."""

    @abstractmethod
    def ekspor(self, hasil, path) -> Path:
        """Menulis hasil rute ke berkas dan mengembalikan path yang ditulis."""

    def _siapkan(self, hasil, path) -> Path:
        """Pemeriksaan bersama: hasil harus berupa rute yang ditemukan; ekstensi ditambahkan bila tidak ada."""
        if not hasil.ditemukan():
            raise ValueError("Tidak ada rute yang bisa diekspor.")
        path = Path(path)
        return path if path.suffix else path.with_suffix(self.ekstensi())


class EksporCSV(Pengekspor):
    """Tabel langkah per baris, ditutup baris TOTAL. Memakai UTF-8 berpenanda BOM agar terbaca benar di Excel.

    Excel berbahasa Indonesia memakai titik koma sebagai pemisah dan koma sebagai desimal,
    jadi itulah bawaannya. Gunakan pemisah=',' untuk CSV standar."""

    KOLOM = ("no", "dari", "ke", "jenis", "jarak_m", "petunjuk")

    def __init__(self, pemisah: str = ";"):
        if pemisah not in (";", ",", "\t"):
            raise ValueError("Pemisah harus ';', ',' atau tab.")
        self.__pemisah = pemisah

    def ekstensi(self) -> str:
        return ".csv"

    def __angka(self, nilai: float) -> str:
        teks = f"{nilai:.1f}"
        return teks.replace(".", ",") if self.__pemisah == ";" else teks

    def ekspor(self, hasil, path) -> Path:
        tujuan = self._siapkan(hasil, path)
        jalur, sisi, langkah = hasil.jalur, hasil.sisi, hasil.langkah()
        with open(tujuan, "w", newline="", encoding="utf-8-sig") as f:
            tulis = csv.writer(f, delimiter=self.__pemisah)
            tulis.writerow(self.KOLOM)
            for i, s in enumerate(sisi):
                tulis.writerow([i + 1, jalur[i].nama, jalur[i + 1].nama, type(s).__name__, self.__angka(s.jarak_m), langkah[i]])
            tulis.writerow(["", "TOTAL", "", "", self.__angka(hasil.total_jarak), f"estimasi waktu {hasil.waktu_detik:.0f} detik"])
        return tujuan


class EksporTeks(Pengekspor):
    """Ringkasan rute dan daftar langkah bernomor dalam teks biasa."""

    def ekstensi(self) -> str:
        return ".txt"

    def ekspor(self, hasil, path) -> Path:
        tujuan = self._siapkan(hasil, path)
        baris = ["RUTE - NAVIGATOR KAMPUS INKLUSIF", hasil.ringkasan(),
                 f"Jarak total    : {hasil.total_jarak:.0f} m",
                 f"Estimasi waktu : {hasil.waktu_detik:.0f} detik", "", "Langkah-langkah:"]
        baris += [f"{i}. {teks}" for i, teks in enumerate(hasil.langkah(), 1)]
        tujuan.write_text("\n".join(baris) + "\n", encoding="utf-8")
        return tujuan
