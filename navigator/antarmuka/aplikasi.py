"""Aplikasi: jendela utama. Memuat denah, memiliki layanan bersama, dan mengatur perpindahan halaman."""
import tkinter as tk
from pathlib import Path

from ..graf import GrafDenah
from ..laporan import LaporanFasilitas
from ..leaderboard import Leaderboard
from ..pemuat import PemuatDenah
from ..pencari import PencariRute
from ..statistik import Statistik
from . import tema
from .halaman import HalamanCariRute, HalamanLaporan, HalamanMenu, HalamanStatistik, HalamanTantangan


class Aplikasi(tk.Tk):
    """Alur: muat denah -> buat layanan -> muat data pengguna (jika ada) -> bangun semua halaman -> tampilkan menu."""

    def __init__(self, path_denah, folder_simpan=None):
        super().__init__()
        self.title(tema.NAMA_APLIKASI)
        self.geometry("1150x720")
        self.minsize(960, 620)
        self.configure(background=tema.LATAR)
        tema.terapkan_gaya(self)
        self.__graf = PemuatDenah().muat(path_denah)
        self.__pencari = PencariRute(self.__graf)
        self.__laporan = LaporanFasilitas()
        self.__statistik = Statistik()
        self.__leaderboard = Leaderboard()
        self.__folder = Path(folder_simpan) if folder_simpan else None
        self.__peringatan = []
        if self.__folder is not None:
            self.__folder.mkdir(parents=True, exist_ok=True)
            try:
                dilewati = self.__laporan.muat(self.__folder / "laporan.json", self.__graf)
                if dilewati:
                    self.__peringatan.append(f"{len(dilewati)} laporan lama dilewati karena sisinya tidak ada lagi pada denah.")
                self.__statistik.muat(self.__folder / "statistik.json")
            except ValueError as galat:                      # file pengguna rusak: aplikasi tetap jalan
                self.__peringatan.append(str(galat))
            try:                                              # terpisah: galat file lain tidak melewati skor
                self.__leaderboard.muat(self.__folder / "leaderboard.json")
            except ValueError as galat:
                self.__peringatan.append(str(galat))
        wadah = tk.Frame(self, background=tema.LATAR)
        wadah.pack(fill="both", expand=True)
        self.__halaman = {}
        for nama, kelas in (("menu", HalamanMenu), ("cari", HalamanCariRute),
                            ("laporan", HalamanLaporan), ("statistik", HalamanStatistik),
                            ("tantangan", HalamanTantangan)):
            halaman = kelas(wadah, self)
            halaman.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.__halaman[nama] = halaman
        self.protocol("WM_DELETE_WINDOW", self.tutup)
        self.tampilkan("menu")

    # ---- akses bersama untuk halaman ----
    @property
    def graf(self) -> GrafDenah:
        return self.__graf

    @property
    def pencari(self) -> PencariRute:
        return self.__pencari

    @property
    def laporan(self) -> LaporanFasilitas:
        return self.__laporan

    @property
    def statistik(self) -> Statistik:
        return self.__statistik

    @property
    def leaderboard(self) -> Leaderboard:
        return self.__leaderboard

    @property
    def peringatan(self) -> list:
        return list(self.__peringatan)

    def halaman(self, nama: str):
        return self.__halaman[nama]

    def tampilkan(self, nama: str) -> None:
        """Menampilkan halaman berdasarkan nama (KeyError bila tidak ada)."""
        halaman = self.__halaman[nama]
        halaman.tkraise()
        halaman.saat_ditampilkan()

    def simpan(self) -> None:
        """Menyimpan laporan, statistik, dan leaderboard bila folder penyimpanan diberikan."""
        if self.__folder is not None:
            self.__laporan.simpan(self.__folder / "laporan.json")
            self.__statistik.simpan(self.__folder / "statistik.json")
            self.__leaderboard.simpan(self.__folder / "leaderboard.json")

    def tutup(self) -> None:
        self.simpan()
        self.destroy()
