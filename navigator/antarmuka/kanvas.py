"""KanvasPeta: menggambar denah satu gedung dan satu lantai, menampilkan rute, dan menangani klik."""
import math
import tkinter as tk

from . import tema

NAMA_JENIS = {"Lorong": "lorong", "Ramp": "ramp", "Tangga": "tangga", "JalurLuar": "jalur luar"}


def jarak_titik_ke_garis(px, py, x1, y1, x2, y2) -> float:
    """Jarak terpendek titik (px, py) ke ruas garis (x1,y1)-(x2,y2). Dipakai untuk memilih garis dengan klik."""
    dx, dy = x2 - x1, y2 - y1
    panjang2 = dx * dx + dy * dy
    if panjang2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / panjang2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


class KanvasPeta(tk.Canvas):
    """Kanvas yang menggambar denah dari koordinat simpul. Posisi disesuaikan otomatis (auto-fit),
    jadi koordinat negatif atau berskala berapa pun tetap tampil utuh."""

    MARGIN = 55
    R_SIMPUL = 8
    SKALA_MAKS = 60.0          # piksel per meter, agar lantai dengan sedikit titik tidak terlalu besar

    def __init__(self, master, graf, **opsi):
        opsi.setdefault("width", 640)
        opsi.setdefault("height", 480)
        opsi.setdefault("background", "white")
        opsi.setdefault("highlightthickness", 1)
        opsi.setdefault("highlightbackground", "#D0D5DD")
        super().__init__(master, **opsi)
        self.__graf = graf
        self.__lantai = None                 # (gedung, lantai) yang sedang ditampilkan
        self.__asal = self.__tujuan = None   # penanda asal dan tujuan
        self.__hasil = None                  # HasilRute yang digambar
        self.__sisi_sorot = None             # sisi yang disorot (halaman lapor)
        self.__langkah_sorot = None          # indeks langkah rute yang disorot
        self.__batas = None                  # jumlah ruas rute yang sudah tampil saat animasi (None = semua)
        self.__animasi = None                # id jadwal after() agar bisa dibatalkan
        self.__posisi, self.__obj, self.__sisi_lantai = {}, {}, []
        self.__tf = (1.0, 0.0, 0.0)          # skala, geser x, geser y
        self.__saat_klik = None
        self.bind("<Button-1>", self.__klik)
        self.bind("<Configure>", lambda _e: self.gambar_denah())

    # ---------------- pengaturan tampilan ----------------
    @staticmethod
    def lantai_tersedia(graf) -> list:
        """Daftar (gedung, lantai) yang punya simpul, terurut."""
        return sorted({(s.gedung, s.lantai) for s in graf.daftar_simpul()})

    @property
    def lantai_aktif(self):
        return self.__lantai

    def atur_klik(self, callback) -> None:
        """callback(simpul, sisi) dipanggil saat kanvas diklik; salah satunya bisa None."""
        self.__saat_klik = callback

    def tampilkan_lantai(self, gedung: str, lantai: int) -> None:
        if (gedung, lantai) not in self.lantai_tersedia(self.__graf):
            raise ValueError(f"Tidak ada simpul di {gedung} lantai {lantai}.")
        self.__batalkan_animasi()
        self.__lantai = (gedung, lantai)
        self.gambar_denah()

    def tandai(self, asal=None, tujuan=None) -> None:
        self.__asal, self.__tujuan = asal, tujuan
        self.gambar_denah()

    def sorot_sisi(self, sisi) -> None:
        self.__sisi_sorot = sisi
        self.gambar_denah()

    def tampilkan_rute(self, hasil) -> None:
        """Menampilkan rute sekaligus (hasil=None menghapus rute)."""
        self.__batalkan_animasi()
        self.__hasil, self.__langkah_sorot = hasil, None
        self.gambar_denah()

    def animasikan(self, hasil) -> None:
        """Menampilkan rute ruas demi ruas pada lantai yang sedang tampil."""
        self.__batalkan_animasi()
        self.__hasil, self.__langkah_sorot = hasil, None
        if hasil is None or not hasil.ditemukan():
            self.gambar_denah()
            return
        self.__batas = 0
        self.gambar_denah()
        self.__animasi = self.after(150, self.__langkah_animasi)

    def sorot_langkah(self, indeks: int) -> None:
        """Menyorot satu langkah rute dan berpindah ke lantai tempat langkah itu dimulai."""
        if self.__hasil is None or not (0 <= indeks < len(self.__hasil.sisi)):
            return
        self.__batalkan_animasi()
        awal = self.__hasil.jalur[indeks]
        self.__lantai = (awal.gedung, awal.lantai)
        self.__langkah_sorot = indeks
        self.gambar_denah()

    # ---------------- animasi ----------------
    def __langkah_animasi(self) -> None:
        total = len(self.__segmen_rute())
        self.__batas = (self.__batas or 0) + 1
        if self.__batas < total:
            self.gambar_denah()
            self.__animasi = self.after(200, self.__langkah_animasi)
        else:                                   # langkah terakhir: gambar utuh (termasuk cincin titik rute)
            self.__animasi, self.__batas = None, None
            self.gambar_denah()

    def __batalkan_animasi(self) -> None:
        if self.__animasi is not None:
            self.after_cancel(self.__animasi)
        self.__animasi, self.__batas = None, None

    def destroy(self) -> None:
        self.__batalkan_animasi()          # mencegah galat "invalid command name" setelah jendela ditutup
        super().destroy()

    # ---------------- koordinat ----------------
    def __ukuran(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1 or h <= 1:               # belum tampil di layar: pakai ukuran yang diminta
            w, h = int(self.cget("width")), int(self.cget("height"))
        return w, h

    def __atur_transformasi(self, simpul) -> None:
        w, h = self.__ukuran()
        xs, ys = [s.koordinat[0] for s in simpul], [s.koordinat[1] for s in simpul]
        lebar_nyata, tinggi_nyata = max(xs) - min(xs), max(ys) - min(ys)
        skala = min(max(w - 2 * self.MARGIN, 50) / max(lebar_nyata, 1.0),
                    max(h - 2 * self.MARGIN, 50) / max(tinggi_nyata, 1.0), self.SKALA_MAKS)
        self.__tf = (skala, (w - lebar_nyata * skala) / 2 - min(xs) * skala,
                     (h - tinggi_nyata * skala) / 2 - min(ys) * skala)

    def posisi_kanvas(self, simpul) -> tuple:
        """Posisi piksel simpul pada kanvas (KeyError bila simpul tidak ada di lantai yang tampil)."""
        return self.__posisi[simpul.id]

    # ---------------- penggambaran ----------------
    def __segmen_rute(self) -> list:
        if self.__hasil is None or not self.__hasil.ditemukan():
            return []
        jalur, hasil = self.__hasil.jalur, []
        for i in range(len(jalur) - 1):
            a, b = jalur[i].id, jalur[i + 1].id
            if a in self.__posisi and b in self.__posisi:
                hasil.append((i, *self.__posisi[a], *self.__posisi[b]))
        return hasil

    def gambar_denah(self) -> None:
        """Menggambar ulang semua: sorotan, garis, rute, titik, label, dan penanda."""
        self.delete("all")
        self.__posisi, self.__obj, self.__sisi_lantai = {}, {}, []
        if self.__lantai is None:
            return
        simpul = [s for s in self.__graf.daftar_simpul() if (s.gedung, s.lantai) == self.__lantai]
        if not simpul:
            return
        self.__atur_transformasi(simpul)
        skala, ox, oy = self.__tf
        for s in simpul:
            self.__obj[s.id] = s
            self.__posisi[s.id] = (s.koordinat[0] * skala + ox, s.koordinat[1] * skala + oy)
        self.create_text(12, 10, anchor="nw", text=f"{self.__lantai[0]} - Lantai {self.__lantai[1]}",
                         font=tema.FONT_JUDUL, fill=tema.BIRU_TUA)

        catatan = {}                                         # id simpul -> keterangan sisi ke lantai/gedung lain
        for sisi in self.__graf.daftar_sisi():
            ada_a, ada_b = sisi.asal.id in self.__posisi, sisi.tujuan.id in self.__posisi
            if ada_a and ada_b:
                self.__sisi_lantai.append(sisi)
            elif ada_a or ada_b:
                dalam, luar = (sisi.asal, sisi.tujuan) if ada_a else (sisi.tujuan, sisi.asal)
                tempat = luar.gedung if luar.gedung != dalam.gedung else f"lantai {luar.lantai}"
                teks = f"{NAMA_JENIS.get(type(sisi).__name__, 'sisi')} -> {tempat}"
                catatan.setdefault(dalam.id, []).append((teks + (" (RUSAK)" if not sisi.bisa_dilewati() else ""), not sisi.bisa_dilewati()))

        if self.__sisi_sorot in self.__sisi_lantai:          # halo kuning di bawah garis terpilih
            x1, y1 = self.__posisi[self.__sisi_sorot.asal.id]
            x2, y2 = self.__posisi[self.__sisi_sorot.tujuan.id]
            self.create_line(x1, y1, x2, y2, fill="#FFD43B", width=13, capstyle="round")
        for sisi in self.__sisi_lantai:
            x1, y1 = self.__posisi[sisi.asal.id]
            x2, y2 = self.__posisi[sisi.tujuan.id]
            if not sisi.bisa_dilewati():
                self.create_line(x1, y1, x2, y2, fill=tema.MERAH, width=4, dash=(6, 4), tags=("sisi", "rusak"))
            elif type(sisi).__name__ == "Ramp":
                self.create_line(x1, y1, x2, y2, fill=tema.TEAL, width=3, dash=(8, 4), tags=("sisi",))
            else:
                self.create_line(x1, y1, x2, y2, fill=tema.GARIS, width=3, tags=("sisi",))
            if math.hypot(x2 - x1, y2 - y1) > 45:
                self.create_text((x1 + x2) / 2 + 4, (y1 + y2) / 2 - 8, text=f"{sisi.jarak_m:g} m",
                                 font=tema.FONT_KECIL, fill=tema.ABU)

        segmen = self.__segmen_rute()
        for i, x1, y1, x2, y2 in segmen[:len(segmen) if self.__batas is None else self.__batas]:
            sorot = i == self.__langkah_sorot
            self.create_line(x1, y1, x2, y2, fill=tema.BIRU_TUA if sorot else tema.AKSEN,
                             width=9 if sorot else 6, capstyle="round", tags=("rute",))

        id_rute = {t.id for t in self.__hasil.jalur} if self.__hasil is not None and self.__hasil.ditemukan() else set()
        for s in simpul:
            px, py = self.__posisi[s.id]
            r = self.R_SIMPUL
            if s.id in id_rute and self.__batas is None:          # cincin oranye: titik ini dilewati rute
                self.create_oval(px - r - 5, py - r - 5, px + r + 5, py + r + 5, outline=tema.AKSEN, width=3, tags=("rute",))
            self.create_oval(px - r, py - r, px + r, py + r, fill=tema.WARNA_SIMPUL.get(s.jenis(), "#555"),
                             outline="#1A1A1A", width=1, tags=("simpul", f"simpul:{s.id}"))
        self.__tulis_label(simpul, catatan)
        if self.__hasil is not None and self.__hasil.ditemukan():       # petunjuk bila rute berlanjut di tempat lain
            lain = []
            for t in self.__hasil.jalur:
                tempat = f"{t.gedung} lantai {t.lantai}"
                if (t.gedung, t.lantai) != self.__lantai and tempat not in lain:
                    lain.append(tempat)
            if lain:
                self.create_text(12, self.__ukuran()[1] - 10, anchor="sw", font=tema.FONT_TEBAL, fill=tema.AKSEN,
                                 text="Rute juga melewati: " + ", ".join(lain) + ". Ganti lantai untuk melihatnya.")
        for titik, warna, nama in ((self.__asal, tema.HIJAU, "Asal"), (self.__tujuan, tema.MERAH, "Tujuan")):
            if titik is not None and titik.id in self.__posisi:
                px, py = self.__posisi[titik.id]
                self.create_oval(px - 15, py - 15, px + 15, py + 15, outline=warna, width=3, tags=("penanda",))
                self.create_text(px, py - 18, anchor="s", text=nama, font=tema.FONT_TEBAL, fill=warna)

    def __tulis_label(self, simpul, catatan) -> None:
        """Menulis nama titik beserta keterangannya. Label yang bertabrakan diturunkan sampai terbaca."""
        lebar = self.__ukuran()[0]
        terpakai = []                                        # kotak (x1, y1, x2, y2) label yang sudah ditulis
        for s in sorted(simpul, key=lambda s: self.__posisi[s.id]):
            px, py = self.__posisi[s.id]
            atas = py + self.R_SIMPUL + 3
            teks_teks = [self.create_text(px, atas, anchor="n", text=s.nama, font=tema.FONT_KECIL,
                                          fill=tema.TEKS, tags=("label",))]
            for n, (teks, rusak) in enumerate(catatan.get(s.id, [])):
                teks_teks.append(self.create_text(px, atas + 14 + 12 * n, anchor="n", text=teks, font=("Segoe UI", 8),
                                                  fill=tema.MERAH if rusak else "#B54708", tags=("label",)))
            for item in teks_teks:                           # geser ke dalam bila terpotong tepi kanvas
                x1, _, x2, _ = self.bbox(item)
                self.move(item, max(4 - x1, 0) + min(lebar - 4 - x2, 0), 0)
            for _percobaan in range(10):
                kotak = [self.bbox(item) for item in teks_teks]
                if not any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
                           for a in kotak for b in terpakai):
                    break
                for item in teks_teks:
                    self.move(item, 0, 14)
            terpakai += [self.bbox(item) for item in teks_teks]

    # ---------------- klik ----------------
    def simpul_di(self, x, y):
        """Simpul terdekat dari titik klik (maksimal 14 piksel), atau None."""
        terbaik, jarak_terbaik = None, 14.0
        for id_, (px, py) in self.__posisi.items():
            d = math.hypot(x - px, y - py)
            if d <= jarak_terbaik:
                terbaik, jarak_terbaik = self.__obj[id_], d
        return terbaik

    def sisi_di(self, x, y):
        """Sisi (garis) terdekat dari titik klik (maksimal 8 piksel), atau None."""
        terbaik, jarak_terbaik = None, 8.0
        for sisi in self.__sisi_lantai:
            x1, y1 = self.__posisi[sisi.asal.id]
            x2, y2 = self.__posisi[sisi.tujuan.id]
            d = jarak_titik_ke_garis(x, y, x1, y1, x2, y2)
            if d <= jarak_terbaik:
                terbaik, jarak_terbaik = sisi, d
        return terbaik

    def klik_di(self, x, y) -> None:
        """Memproses klik pada posisi (x, y): cari titik, bila tidak ada cari garis, lalu panggil callback."""
        simpul = self.simpul_di(x, y)
        sisi = None if simpul else self.sisi_di(x, y)
        if self.__saat_klik is not None:
            self.__saat_klik(simpul, sisi)

    def __klik(self, event) -> None:
        self.klik_di(event.x, event.y)
