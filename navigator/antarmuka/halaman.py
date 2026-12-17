"""Halaman antarmuka. Halaman adalah kelas abstrak (turunan tk.Frame); tiap layar adalah turunannya.

    Halaman (abstrak)
      |-- HalamanMenu        : menu utama
      |-- HalamanCariRute    : pilih asal, tujuan, profil; lihat rute; ekspor
      |-- HalamanLaporan     : laporkan atau normalkan fasilitas
      |-- HalamanStatistik   : jumlah pencarian dan ruangan terpopuler
      |-- HalamanTantangan  : misi acak berbatas waktu dan leaderboard
"""
import time
import tkinter as tk
from abc import ABC, abstractmethod
from pathlib import Path
from tkinter import filedialog, ttk

from ..laporan import LaporanFasilitas
from ..misi import MisiTantangan
from ..pengekspor import EksporCSV, EksporTeks
from ..simpul import Ruangan
from ..strategi import RuteBiasa, semua_strategi
from . import tema
from .kanvas import NAMA_KHUSUS, KanvasPeta, nama_gedung, teks_lantai

JENIS_SISI = {"Lorong": "Lorong", "Ramp": "Ramp", "Tangga": "Tangga", "JalurLuar": "Jalur luar"}


def label_lantai(gedung, lantai) -> str:
    return nama_gedung(gedung) if gedung in NAMA_KHUSUS else f"{gedung} - Lantai {lantai}"


class Halaman(tk.Frame, ABC):
    """Kelas induk abstrak. Konstruktor memanggil bangun_ui() yang wajib diisi tiap turunan."""

    def __init__(self, induk, aplikasi):
        super().__init__(induk, background=tema.LATAR)
        self._app = aplikasi            # protected: dipakai turunan untuk mengakses graf dan layanan
        self.bangun_ui()

    @abstractmethod
    def bangun_ui(self) -> None:
        """Menyusun seluruh komponen layar."""

    def saat_ditampilkan(self) -> None:
        """Dipanggil setiap halaman ditampilkan, untuk menyegarkan isinya. Bawaan: tidak melakukan apa-apa."""

    # ---- utilitas bersama ----
    def _header(self, judul: str) -> None:
        bar = tk.Frame(self, background=tema.BIRU_TUA)
        bar.pack(fill="x")
        ttk.Button(bar, text="< Menu", style="Header.TButton", command=lambda: self._app.tampilkan("menu")).pack(side="left", padx=10, pady=8)
        tk.Label(bar, text=judul, background=tema.BIRU_TUA, foreground="white", font=tema.FONT_JUDUL).pack(side="left", padx=6)

    def _peta_lantai(self) -> dict:
        return {label_lantai(g, l): (g, l) for g, l in KanvasPeta.lantai_tersedia(self._app.graf)}

    def _label_status(self, induk) -> tk.Label:
        return tk.Label(induk, text="", wraplength=410, justify="left", anchor="w", background=tema.LATAR,
                        foreground=tema.ABU, font=tema.FONT_KECIL)


class HalamanMenu(Halaman):
    def bangun_ui(self) -> None:
        banner = tk.Frame(self, background=tema.BIRU_TUA)
        banner.pack(fill="x")
        tk.Label(banner, text=tema.NAMA_APLIKASI, font=("Segoe UI", 28, "bold"), background=tema.BIRU_TUA, foreground="white").pack(pady=(30, 4))
        tk.Label(banner, text="Navigasi indoor kampus yang ramah untuk semua", font=("Segoe UI", 12),
                 background=tema.BIRU_TUA, foreground=tema.TEAL_MUDA).pack(pady=(0, 30))
        tengah = tk.Frame(self, background=tema.LATAR)
        tengah.place(relx=0.5, rely=0.58, anchor="center")
        menu = (("Cari Rute", "Pilih asal, tujuan, dan profil rute", "cari"),
                ("Lapor Fasilitas", "Laporkan ramp, pintu, atau lorong bermasalah", "laporan"),
                ("Statistik Penggunaan", "Jumlah pencarian dan ruangan terpopuler", "statistik"),
                ("Mode Tantangan", "Temukan ruangan acak secepat mungkin", "tantangan"))
        for teks, ket, tujuan in menu:
            baris = tk.Frame(tengah, background=tema.LATAR)
            baris.pack(fill="x", pady=5)
            tombol = ttk.Button(baris, text=teks, style="Menu.TButton", width=24,
                                command=lambda t=tujuan: self._app.tampilkan(t))
            tombol.pack(side="left")
            tk.Label(baris, text=ket, font=tema.FONT_NORMAL, background=tema.LATAR, foreground=tema.ABU).pack(side="left", padx=14)
        graf = self._app.graf
        info = f"Denah termuat: {len(graf.daftar_simpul())} titik, {len(graf.daftar_sisi())} penghubung."
        for p in self._app.peringatan:
            info += f"\nPeringatan: {p}"
        tk.Label(tengah, text=info, font=tema.FONT_KECIL, background=tema.LATAR, foreground=tema.ABU, justify="center").pack(pady=(24, 0))


class HalamanCariRute(Halaman):
    """Alur: klik asal -> klik tujuan -> pilih profil (dan hujan) -> Cari Rute -> lihat langkah -> ekspor."""

    def bangun_ui(self) -> None:
        self.__asal = self.__tujuan = self.__hasil = None
        self.__versi_laporan = 0
        self.__strategi = {s.nama(): s for s in semua_strategi()}
        self.__peta_lantai = self._peta_lantai()
        self._header("Cari Rute")
        isi = tk.Frame(self, background=tema.LATAR)
        isi.pack(fill="both", expand=True)
        panel = tk.Frame(isi, background=tema.LATAR, width=440)
        panel.pack(side="left", fill="y", padx=(14, 8), pady=12)
        panel.pack_propagate(False)
        self.__kanvas = KanvasPeta(isi, self._app.graf)
        self.__kanvas.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=12)
        self.__kanvas.atur_klik(self.__saat_klik)

        def judul(teks):
            ttk.Label(panel, text=teks, font=tema.FONT_TEBAL).pack(anchor="w", pady=(8, 2))

        judul("Lantai yang ditampilkan")
        self.__var_lantai = tk.StringVar()
        pilihan = ttk.Combobox(panel, textvariable=self.__var_lantai, values=list(self.__peta_lantai), state="readonly")
        pilihan.pack(fill="x")
        pilihan.bind("<<ComboboxSelected>>", self.__ganti_lantai)
        judul("Profil rute")
        self.__var_profil = tk.StringVar(value=next(iter(self.__strategi)))
        ttk.Combobox(panel, textvariable=self.__var_profil, values=list(self.__strategi), state="readonly").pack(fill="x")
        self.__var_hujan = tk.BooleanVar(value=False)
        ttk.Checkbutton(panel, text="Mode hujan (jalur luar lebih lambat)", variable=self.__var_hujan).pack(anchor="w", pady=(8, 0))
        judul("Titik perjalanan (klik pada peta)")
        self.__lbl_asal = ttk.Label(panel, text="", wraplength=420)
        self.__lbl_asal.pack(anchor="w")
        self.__lbl_tujuan = ttk.Label(panel, text="", wraplength=420)
        self.__lbl_tujuan.pack(anchor="w")
        tombol = tk.Frame(panel, background=tema.LATAR)
        tombol.pack(fill="x", pady=10)
        ttk.Button(tombol, text="Cari Rute", style="Aksen.TButton", command=self.hitung).pack(side="left")
        ttk.Button(tombol, text="Reset", command=self.reset).pack(side="left", padx=6)
        self.__tombol_ekspor = ttk.Button(tombol, text="Ekspor...", command=self.__ekspor, state="disabled")
        self.__tombol_ekspor.pack(side="left")
        self.__lbl_status = self._label_status(panel)
        self.__lbl_status.pack(fill="x")
        self.__lbl_ringkas = tk.Label(panel, text="", wraplength=420, justify="left", anchor="w", background=tema.LATAR,
                                      foreground=tema.BIRU_TUA, font=tema.FONT_TEBAL)
        self.__lbl_ringkas.pack(fill="x", pady=(4, 2))
        bingkai = tk.Frame(panel, background=tema.LATAR)
        bingkai.pack(fill="both", expand=True)
        self.__daftar = tk.Listbox(bingkai, activestyle="none", exportselection=False, font=tema.FONT_KECIL,
                                   relief="solid", borderwidth=1, height=8)
        sb_y = ttk.Scrollbar(bingkai, orient="vertical", command=self.__daftar.yview)
        sb_x = ttk.Scrollbar(bingkai, orient="horizontal", command=self.__daftar.xview)
        self.__daftar.config(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        self.__daftar.grid(row=0, column=0, sticky="nsew")
        sb_y.grid(row=0, column=1, sticky="ns")
        sb_x.grid(row=1, column=0, sticky="ew")
        bingkai.grid_rowconfigure(0, weight=1)
        bingkai.grid_columnconfigure(0, weight=1)
        self.__daftar.bind("<<ListboxSelect>>", self.__saat_langkah_dipilih)

        g, l = next(iter(self.__peta_lantai.values()))
        self.__kanvas.tampilkan_lantai(g, l)
        self.__sinkron_lantai()
        self.__perbarui_penanda()
        self.__tampil_status("Klik titik asal pada peta.", tema.ABU)

    # ---------------- operasi publik (juga dipakai tes) ----------------
    def pilih_titik(self, simpul) -> None:
        """Klik pertama menetapkan asal, klik kedua menetapkan tujuan, klik berikutnya memulai pilihan baru."""
        if self.__asal is None or self.__tujuan is not None:
            self.__asal, self.__tujuan = simpul, None
            self.__bersihkan_hasil("Asal dipilih. Klik titik tujuan pada peta.")
        elif simpul.id == self.__asal.id:
            self.__tampil_status("Tujuan harus berbeda dari asal.", tema.MERAH)
            return
        else:
            self.__tujuan = simpul
            self.__tampil_status("Tujuan dipilih. Tekan Cari Rute.", tema.ABU)
        self.__perbarui_penanda()

    def atur_profil(self, nama: str) -> None:
        if nama not in self.__strategi:
            raise ValueError(f"Profil tidak dikenal: {nama}")
        self.__var_profil.set(nama)

    def atur_hujan(self, aktif: bool) -> None:
        self.__var_hujan.set(bool(aktif))

    def atur_lantai(self, gedung: str, lantai: int) -> None:
        self.__kanvas.tampilkan_lantai(gedung, lantai)
        self.__sinkron_lantai()

    def hitung(self):
        """Mencari rute dengan pilihan saat ini, memperbarui tampilan, dan mencatat statistik."""
        if self.__asal is None or self.__tujuan is None:
            self.__tampil_status("Pilih titik asal dan tujuan dengan mengklik peta.", tema.MERAH)
            return None
        hasil = self._app.pencari.cari(self.__asal, self.__tujuan, self.__strategi[self.__var_profil.get()],
                                       hujan=self.__var_hujan.get())
        self._app.statistik.catat(hasil, self.__tujuan)
        self.__hasil = hasil
        self.__versi_laporan = len(self._app.laporan.riwayat)
        self.__daftar.delete(0, "end")
        if hasil.ditemukan():
            for i, teks in enumerate(hasil.langkah(), 1):
                self.__daftar.insert("end", f"{i}. {teks}")
            self.__lbl_ringkas.config(text=hasil.ringkasan())
            lantai_rute = []
            for t in hasil.jalur:
                tempat = teks_lantai(t.gedung, t.lantai)
                if tempat not in lantai_rute:
                    lantai_rute.append(tempat)
            tambahan = f" Melewati: {', '.join(lantai_rute)}." if len(lantai_rute) > 1 else ""
            self.__tampil_status("Rute ditemukan." + tambahan + " Klik sebuah langkah untuk menyorotnya pada peta.", tema.HIJAU)
            self.__tombol_ekspor.config(state="normal")
            self.__kanvas.tampilkan_lantai(self.__asal.gedung, self.__asal.lantai)
            self.__kanvas.animasikan(hasil)
        else:
            self.__lbl_ringkas.config(text="")
            self.__tampil_status(hasil.pesan, tema.MERAH)
            self.__tombol_ekspor.config(state="disabled")
            self.__kanvas.tampilkan_rute(None)
        self.__sinkron_lantai()
        return hasil

    def reset(self) -> None:
        self.__asal = self.__tujuan = None
        self.__bersihkan_hasil("Klik titik asal pada peta.")
        self.__perbarui_penanda()

    def ekspor_ke(self, path, pengekspor=None):
        """Mengekspor rute terakhir. Format dipilih dari ekstensi (.txt = teks, selain itu CSV)."""
        if self.__hasil is None or not self.__hasil.ditemukan():
            self.__tampil_status("Belum ada rute untuk diekspor.", tema.MERAH)
            return None
        pengekspor = pengekspor or (EksporTeks() if Path(path).suffix.lower() == ".txt" else EksporCSV())
        try:
            tujuan = pengekspor.ekspor(self.__hasil, path)
        except (OSError, ValueError) as galat:
            self.__tampil_status(f"Gagal mengekspor: {galat}", tema.MERAH)
            return None
        self.__tampil_status(f"Rute diekspor ke {tujuan}", tema.HIJAU)
        return tujuan

    def saat_ditampilkan(self) -> None:
        self.__kanvas.gambar_denah()
        if self.__hasil is not None and len(self._app.laporan.riwayat) != self.__versi_laporan:
            self.__bersihkan_hasil("Kondisi fasilitas berubah. Tekan Cari Rute lagi.")

    # ---------------- internal ----------------
    def __saat_klik(self, simpul, sisi) -> None:
        if simpul is not None:
            self.pilih_titik(simpul)

    def __ganti_lantai(self, _event=None) -> None:
        g, l = self.__peta_lantai[self.__var_lantai.get()]
        self.__kanvas.tampilkan_lantai(g, l)

    def __sinkron_lantai(self) -> None:
        self.__var_lantai.set(label_lantai(*self.__kanvas.lantai_aktif))

    def __saat_langkah_dipilih(self, _event=None) -> None:
        pilihan = self.__daftar.curselection()
        if pilihan and self.__hasil is not None:
            self.__kanvas.sorot_langkah(pilihan[0])
            self.__sinkron_lantai()

    def __perbarui_penanda(self) -> None:
        self.__lbl_asal.config(text=f"Asal: {self.__asal.nama} ({self.__asal.id})" if self.__asal else "Asal: belum dipilih")
        self.__lbl_tujuan.config(text=f"Tujuan: {self.__tujuan.nama} ({self.__tujuan.id})" if self.__tujuan else "Tujuan: belum dipilih")
        self.__kanvas.tandai(self.__asal, self.__tujuan)

    def __bersihkan_hasil(self, pesan: str) -> None:
        self.__hasil = None
        self.__daftar.delete(0, "end")
        self.__lbl_ringkas.config(text="")
        self.__tombol_ekspor.config(state="disabled")
        self.__kanvas.tampilkan_rute(None)
        self.__tampil_status(pesan, tema.ABU)

    def __tampil_status(self, teks: str, warna: str) -> None:
        self.__lbl_status.config(text=teks, foreground=warna)

    def __ekspor(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".csv", title="Ekspor rute",
                                            filetypes=[("CSV (dibuka di Excel)", "*.csv"), ("Teks", "*.txt")])
        if path:
            self.ekspor_ke(path)


class HalamanLaporan(Halaman):
    """Alur: klik garis (lorong/ramp) atau pilih tangga/jalur luar -> pilih alasan -> Laporkan Rusak / Tandai Normal."""

    def bangun_ui(self) -> None:
        self.__sisi = None
        self.__aktif = []                    # sisi pada daftar laporan aktif (sejajar dengan isi listbox)
        self.__peta_lantai = self._peta_lantai()
        graf = self._app.graf
        self.__antar = [s for s in graf.daftar_sisi()
                        if (s.asal.gedung, s.asal.lantai) != (s.tujuan.gedung, s.tujuan.lantai)]
        self._header("Lapor Fasilitas")
        isi = tk.Frame(self, background=tema.LATAR)
        isi.pack(fill="both", expand=True)
        panel = tk.Frame(isi, background=tema.LATAR, width=440)
        panel.pack(side="left", fill="y", padx=(14, 8), pady=12)
        panel.pack_propagate(False)
        self.__kanvas = KanvasPeta(isi, graf)
        self.__kanvas.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=12)
        self.__kanvas.atur_klik(self.__saat_klik)

        def judul(teks):
            ttk.Label(panel, text=teks, font=tema.FONT_TEBAL).pack(anchor="w", pady=(8, 2))

        judul("Lantai yang ditampilkan")
        self.__var_lantai = tk.StringVar()
        pilihan = ttk.Combobox(panel, textvariable=self.__var_lantai, values=list(self.__peta_lantai), state="readonly")
        pilihan.pack(fill="x")
        pilihan.bind("<<ComboboxSelected>>", self.__ganti_lantai)
        judul("Pilih sisi")
        ttk.Label(panel, text="Klik garis pada peta, atau pilih tangga/jalur luar di bawah ini:", wraplength=420,
                  font=tema.FONT_KECIL).pack(anchor="w")
        self.__var_antar = tk.StringVar()
        ttk.Combobox(panel, textvariable=self.__var_antar, values=[self.__deskripsi(s) for s in self.__antar],
                     state="readonly").pack(fill="x", pady=(2, 0))
        self.__var_antar.trace_add("write", self.__saat_antar_dipilih)
        self.__lbl_info = tk.Label(panel, text="", wraplength=420, justify="left", anchor="w", background=tema.LATAR,
                                   foreground=tema.TEKS, font=tema.FONT_NORMAL)
        self.__lbl_info.pack(fill="x", pady=(8, 0))
        judul("Alasan kerusakan")
        self.__var_alasan = tk.StringVar(value=LaporanFasilitas.ALASAN_UMUM[0])
        ttk.Combobox(panel, textvariable=self.__var_alasan, values=LaporanFasilitas.ALASAN_UMUM).pack(fill="x")
        tombol = tk.Frame(panel, background=tema.LATAR)
        tombol.pack(fill="x", pady=10)
        self.__tombol_lapor = ttk.Button(tombol, text="Laporkan Rusak", style="Bahaya.TButton", command=self.lapor)
        self.__tombol_lapor.pack(side="left")
        self.__tombol_normal = ttk.Button(tombol, text="Tandai Normal", style="Aksen.TButton", command=self.normalkan)
        self.__tombol_normal.pack(side="left", padx=6)
        self.__lbl_status = self._label_status(panel)
        self.__lbl_status.pack(fill="x")
        judul("Laporan aktif")
        self.__daftar = tk.Listbox(panel, activestyle="none", exportselection=False, font=tema.FONT_KECIL,
                                   relief="solid", borderwidth=1, height=6)
        self.__daftar.pack(fill="both", expand=True)
        self.__daftar.bind("<<ListboxSelect>>", self.__saat_laporan_dipilih)

        g, l = next(iter(self.__peta_lantai.values()))
        self.__kanvas.tampilkan_lantai(g, l)
        self.__sinkron_lantai()
        self.__segarkan()

    # ---------------- operasi publik (juga dipakai tes) ----------------
    def pilih_sisi(self, sisi) -> None:
        self.__sisi = sisi
        self.__kanvas.tampilkan_lantai(sisi.asal.gedung, sisi.asal.lantai)
        self.__kanvas.sorot_sisi(sisi)
        self.__sinkron_lantai()
        self.__perbarui_info()

    def atur_alasan(self, alasan: str) -> None:
        self.__var_alasan.set(alasan)

    def lapor(self) -> bool:
        if self.__sisi is None:
            self.__tampil_status("Pilih sisi yang rusak terlebih dahulu.", tema.MERAH)
            return False
        try:
            self._app.laporan.lapor(self.__sisi, self.__var_alasan.get())
        except ValueError as galat:
            self.__tampil_status(str(galat), tema.MERAH)
            return False
        self.__segarkan()
        self.__tampil_status("Laporan tersimpan. Pencarian rute berikutnya akan menghindari sisi ini.", tema.HIJAU)
        return True

    def normalkan(self) -> bool:
        if self.__sisi is None:
            self.__tampil_status("Pilih sisi yang sudah normal terlebih dahulu.", tema.MERAH)
            return False
        try:
            self._app.laporan.perbaiki(self.__sisi)
        except ValueError as galat:
            self.__tampil_status(str(galat), tema.MERAH)
            return False
        self.__segarkan()
        self.__tampil_status("Sisi ditandai normal kembali.", tema.HIJAU)
        return True

    def jumlah_laporan_aktif(self) -> int:
        return len(self.__aktif)

    def saat_ditampilkan(self) -> None:
        self.__segarkan()

    # ---------------- internal ----------------
    @staticmethod
    def __deskripsi(sisi) -> str:
        return f"{JENIS_SISI.get(type(sisi).__name__, 'Sisi')}: {sisi.asal.nama} - {sisi.tujuan.nama} ({sisi.jarak_m:g} m)"

    def __saat_klik(self, simpul, sisi) -> None:
        if sisi is not None:
            self.pilih_sisi(sisi)
        elif simpul is not None:
            self.__tampil_status("Klik pada garis penghubung, bukan pada titik.", tema.ABU)

    def __saat_antar_dipilih(self, *_args) -> None:
        pilihan = self.__var_antar.get()
        for sisi in self.__antar:
            if self.__deskripsi(sisi) == pilihan:
                self.pilih_sisi(sisi)
                return

    def __saat_laporan_dipilih(self, _event=None) -> None:
        pilihan = self.__daftar.curselection()
        if pilihan:
            self.pilih_sisi(self.__aktif[pilihan[0]])

    def __ganti_lantai(self, _event=None) -> None:
        g, l = self.__peta_lantai[self.__var_lantai.get()]
        self.__kanvas.tampilkan_lantai(g, l)

    def __sinkron_lantai(self) -> None:
        self.__var_lantai.set(label_lantai(*self.__kanvas.lantai_aktif))

    def __perbarui_info(self) -> None:
        if self.__sisi is None:
            self.__lbl_info.config(text="Belum ada sisi dipilih.")
            self.__tombol_lapor.config(state="disabled")
            self.__tombol_normal.config(state="disabled")
            return
        rusak = not self.__sisi.bisa_dilewati()
        kondisi = f"RUSAK ({self.__sisi.alasan_rusak})" if rusak else "baik"
        self.__lbl_info.config(text=f"{self.__deskripsi(self.__sisi)}\nKondisi: {kondisi}",
                               foreground=tema.MERAH if rusak else tema.TEKS)
        self.__tombol_lapor.config(state="disabled" if rusak else "normal")
        self.__tombol_normal.config(state="normal" if rusak else "disabled")

    def __segarkan(self) -> None:
        peta = {frozenset((s.asal.id, s.tujuan.id)): s for s in self._app.graf.daftar_sisi()}
        self.__aktif = []
        self.__daftar.delete(0, "end")
        for r in self._app.laporan.daftar_aktif():
            sisi = peta.get(frozenset((r["asal"], r["tujuan"])))
            if sisi is not None:
                self.__aktif.append(sisi)
                self.__daftar.insert("end", f"{self.__deskripsi(sisi)} | {r['alasan']}")
        self.__perbarui_info()
        self.__kanvas.gambar_denah()

    def __tampil_status(self, teks: str, warna: str) -> None:
        self.__lbl_status.config(text=teks, foreground=warna)


class HalamanStatistik(Halaman):
    def bangun_ui(self) -> None:
        self._header("Statistik Penggunaan")
        isi = tk.Frame(self, background=tema.LATAR)
        isi.pack(fill="both", expand=True, padx=50, pady=30)
        self.__var_rute, self.__var_gagal = tk.StringVar(), tk.StringVar()
        kartu = tk.Frame(isi, background=tema.LATAR)
        kartu.pack(anchor="w")
        for judul, var, warna in (("Rute dicari", self.__var_rute, tema.BIRU_TUA), ("Pencarian gagal", self.__var_gagal, tema.MERAH)):
            k = tk.Frame(kartu, background="white", highlightthickness=1, highlightbackground="#D0D5DD", padx=28, pady=14)
            k.pack(side="left", padx=(0, 16))
            tk.Label(k, textvariable=var, font=("Segoe UI", 30, "bold"), background="white", foreground=warna).pack()
            tk.Label(k, text=judul, font=tema.FONT_NORMAL, background="white", foreground=tema.ABU).pack()
        tk.Label(isi, text="Ruangan paling sering dituju", font=tema.FONT_TEBAL, background=tema.LATAR).pack(anchor="w", pady=(26, 6))
        self.__daftar = tk.Listbox(isi, height=8, font=tema.FONT_NORMAL, activestyle="none", relief="solid", borderwidth=1)
        self.__daftar.pack(fill="x")
        self.__lbl_kosong = tk.Label(isi, text="", font=tema.FONT_KECIL, background=tema.LATAR, foreground=tema.ABU)
        self.__lbl_kosong.pack(anchor="w", pady=6)
        self.saat_ditampilkan()

    def saat_ditampilkan(self) -> None:
        statistik = self._app.statistik
        self.__var_rute.set(str(statistik.jumlah_rute))
        self.__var_gagal.set(str(statistik.jumlah_gagal))
        self.__daftar.delete(0, "end")
        for urutan, (id_, nama, jumlah) in enumerate(statistik.ruangan_terpopuler(5), 1):
            self.__daftar.insert("end", f"{urutan}. {nama} ({id_}) - {jumlah}x")
        self.__lbl_kosong.config(text="" if statistik.jumlah_rute else "Belum ada pencarian rute.")

    def ringkasan(self) -> str:
        return f"{self.__var_rute.get()} pencarian, {self.__var_gagal.get()} gagal"

    def baris_peringkat(self) -> list:
        return list(self.__daftar.get(0, "end"))


class HalamanTantangan(Halaman):
    """Alur: isi nama -> Mulai -> cari ruangan yang diminta -> klik pada peta -> skor masuk leaderboard."""

    def bangun_ui(self) -> None:
        self.jam = time.monotonic          # sumber waktu; tes menggantinya dengan jam buatan
        self.__misi = None
        self.__waktu_mulai = 0.0
        self.__jadwal = None               # id after() untuk hitung mundur
        self.__peta_lantai = self._peta_lantai()
        self._header("Mode Tantangan")
        isi = tk.Frame(self, background=tema.LATAR)
        isi.pack(fill="both", expand=True)
        panel = tk.Frame(isi, background=tema.LATAR, width=380)
        panel.pack(side="left", fill="y", padx=(14, 8), pady=12)
        panel.pack_propagate(False)
        self.__kanvas = KanvasPeta(isi, self._app.graf)
        self.__kanvas.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=12)
        self.__kanvas.atur_klik(self.__saat_klik)

        def judul(teks):
            ttk.Label(panel, text=teks, font=tema.FONT_TEBAL).pack(anchor="w", pady=(8, 2))

        judul("Nama pemain")
        self.__var_nama = tk.StringVar()
        ttk.Entry(panel, textvariable=self.__var_nama).pack(fill="x")
        self.__tombol_mulai = ttk.Button(panel, text="Mulai", style="Aksen.TButton", command=self.mulai)
        self.__tombol_mulai.pack(anchor="w", pady=10)
        self.__lbl_misi = tk.Label(panel, text="Tekan Mulai untuk mendapat misi.", wraplength=360, justify="left",
                                   anchor="w", background=tema.LATAR, foreground=tema.BIRU_TUA, font=tema.FONT_TEBAL)
        self.__lbl_misi.pack(fill="x")
        self.__lbl_waktu = tk.Label(panel, text="", anchor="w", background=tema.LATAR, foreground=tema.AKSEN,
                                    font=("Segoe UI", 20, "bold"))
        self.__lbl_waktu.pack(fill="x")
        self.__lbl_status = self._label_status(panel)
        self.__lbl_status.config(wraplength=360)
        self.__lbl_status.pack(fill="x")
        judul("Lantai yang ditampilkan")
        self.__var_lantai = tk.StringVar()
        pilihan = ttk.Combobox(panel, textvariable=self.__var_lantai, values=list(self.__peta_lantai), state="readonly")
        pilihan.pack(fill="x")
        pilihan.bind("<<ComboboxSelected>>", self.__ganti_lantai)
        judul("Leaderboard (10 teratas)")
        self.__daftar = tk.Listbox(panel, activestyle="none", exportselection=False, font=tema.FONT_KECIL,
                                   relief="solid", borderwidth=1, height=10)
        self.__daftar.pack(fill="both", expand=True)

        g, l = next(iter(self.__peta_lantai.values()))
        self.atur_lantai(g, l)
        self.__segarkan_leaderboard()

    # ---------------- operasi publik (juga dipakai tes) ----------------
    @property
    def misi(self):
        """Misi yang sedang berjalan, atau None."""
        return self.__misi

    def atur_nama(self, nama: str) -> None:
        self.__var_nama.set(nama)

    def atur_lantai(self, gedung: str, lantai: int) -> None:
        self.__kanvas.tampilkan_lantai(gedung, lantai)
        self.__var_lantai.set(label_lantai(gedung, lantai))

    def mulai(self, misi=None):
        """Memulai misi (acak bila tidak diberikan) dan menjalankan hitung mundur."""
        if self.__misi is not None:
            return self.__misi
        try:
            misi = misi or MisiTantangan.buat_acak(self._app.graf)
        except ValueError as galat:
            self.__tampil_status(str(galat), tema.MERAH)
            return None
        self.__misi, self.__waktu_mulai = misi, self.jam()
        self.__tombol_mulai.config(state="disabled")
        self.__kanvas.tampilkan_rute(None)
        self.__kanvas.tandai(misi.asal, None)
        self.atur_lantai(misi.asal.gedung, misi.asal.lantai)
        self.__lbl_misi.config(text=f"Anda berada di {misi.asal.nama}.\nTemukan dan klik: {misi.tujuan.nama}")
        self.__tampil_status("Ganti lantai bila perlu. Hanya satu kali menebak ruangan.", tema.ABU)
        self.detak()
        return misi

    def pilih_titik(self, simpul) -> None:
        """Memeriksa titik yang diklik. Titik selain ruangan diabaikan agar salah klik tidak menggagalkan misi."""
        misi = self.__misi
        if misi is None:
            self.__tampil_status("Tekan Mulai terlebih dahulu.", tema.ABU)
            return
        if not isinstance(simpul, Ruangan) or simpul.id == misi.asal.id:
            self.__tampil_status("Klik sebuah ruangan selain posisi Anda.", tema.ABU)
            return
        waktu = self.jam() - self.__waktu_mulai
        if misi.periksa(simpul, waktu):
            self.__berhasil(misi, waktu)
        else:
            alasan = "Waktu habis." if waktu > misi.batas_detik else f"Itu {simpul.nama}."
            self.__gagal(misi, alasan)

    def detak(self) -> None:
        """Memperbarui hitung mundur; misi gagal bila waktu habis."""
        self.__batalkan_detak()
        if self.__misi is None:
            return
        sisa = self.__misi.batas_detik - (self.jam() - self.__waktu_mulai)
        if sisa < 0:
            self.__gagal(self.__misi, "Waktu habis.")
            return
        self.__lbl_waktu.config(text=f"Sisa {sisa:.0f} detik")
        self.__jadwal = self.after(200, self.detak)

    def baris_leaderboard(self) -> list:
        return list(self.__daftar.get(0, "end"))

    def status(self) -> str:
        return self.__lbl_status.cget("text")

    def saat_ditampilkan(self) -> None:
        self.__kanvas.gambar_denah()
        self.__segarkan_leaderboard()

    def destroy(self) -> None:
        self.__batalkan_detak()
        super().destroy()

    # ---------------- internal ----------------
    def __berhasil(self, misi, waktu: float) -> None:
        skor = misi.hitung_skor(waktu)
        papan = self._app.leaderboard
        papan.tambah(self.__var_nama.get(), skor)
        try:
            self._app.simpan()
            catatan, warna = "", tema.HIJAU
        except OSError as galat:
            catatan, warna = f" Skor gagal disimpan ke file: {galat}", tema.MERAH
        self.__akhiri()
        self.__segarkan_leaderboard()
        self.__tampil_status(f"Benar! {waktu:.1f} detik, skor {skor}, peringkat {papan.peringkat(skor)}.{catatan}", warna)
        self.__kanvas.tandai(misi.asal, misi.tujuan)
        self.atur_lantai(misi.asal.gedung, misi.asal.lantai)
        self.__kanvas.animasikan(self._app.pencari.cari(misi.asal, misi.tujuan, RuteBiasa()))

    def __gagal(self, misi, alasan: str) -> None:
        self.__akhiri()
        tempat = label_lantai(misi.tujuan.gedung, misi.tujuan.lantai)
        self.__tampil_status(f"Misi tidak berhasil. {alasan} {misi.tujuan.nama} ada di {tempat}.", tema.MERAH)

    def __akhiri(self) -> None:
        self.__batalkan_detak()
        self.__misi = None
        self.__lbl_waktu.config(text="")
        self.__tombol_mulai.config(state="normal")

    def __batalkan_detak(self) -> None:
        if self.__jadwal is not None:
            self.after_cancel(self.__jadwal)
            self.__jadwal = None

    def __segarkan_leaderboard(self) -> None:
        self.__daftar.delete(0, "end")
        for urutan, e in enumerate(self._app.leaderboard.top(10), 1):
            self.__daftar.insert("end", f"{urutan}. {e['nama']} - {e['skor']}")
        if not self.__daftar.size():
            self.__daftar.insert("end", "Belum ada skor.")

    def __saat_klik(self, simpul, sisi) -> None:
        if simpul is not None:
            self.pilih_titik(simpul)

    def __ganti_lantai(self, _event=None) -> None:
        self.__kanvas.tampilkan_lantai(*self.__peta_lantai[self.__var_lantai.get()])

    def __tampil_status(self, teks: str, warna: str) -> None:
        self.__lbl_status.config(text=teks, foreground=warna)
