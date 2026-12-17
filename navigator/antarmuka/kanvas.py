"""KanvasPeta: menggambar denah satu gedung dan satu lantai, menampilkan rute, dan menangani klik."""
import math
import tkinter as tk

from ..simpul import AreaTerbuka
from ..sisi import JalurLuar
from . import tema

NAMA_JENIS = {"Lorong": "lorong", "Selasar": "selasar", "Ramp": "ramp", "Tangga": "tangga", "JalurLuar": "jalur luar"}
# Gaya garis tiap jenis penghubung. Dipakai peta dan legenda, sehingga keduanya selalu sama.
GAYA_GARIS = {"lorong": dict(fill=tema.GARIS, width=3),
              "selasar": dict(fill=tema.GARIS, width=3, dash=(2, 4)),
              "ramp": dict(fill=tema.TEAL, width=3, dash=(8, 4)),
              "jalur luar": dict(fill=tema.GARIS, width=3, dash=(12, 5)),
              "rusak": dict(fill=tema.MERAH, width=4, dash=(6, 4))}
KETERANGAN_GARIS = {"lorong": "lorong", "selasar": "selasar", "ramp": "ramp", "jalur luar": "jalur luar",
                    "rusak": "rusak (dilaporkan)"}
NAMA_KHUSUS = {"LUAR": "Area Luar"}          # kode gedung khusus yang ditampilkan dengan nama biasa


def nama_gedung(kode: str) -> str:
    return NAMA_KHUSUS.get(kode, kode)


def teks_lantai(gedung: str, lantai: int) -> str:
    """'K10 lantai 2', atau 'Area Luar' untuk gedung khusus yang tidak berlantai."""
    return NAMA_KHUSUS[gedung] if gedung in NAMA_KHUSUS else f"{gedung} lantai {lantai}"


def jarak_titik_ke_garis(px, py, x1, y1, x2, y2) -> float:
    """Jarak terpendek titik (px, py) ke ruas garis (x1,y1)-(x2,y2). Dipakai untuk memilih garis dengan klik."""
    dx, dy = x2 - x1, y2 - y1
    panjang2 = dx * dx + dy * dy
    if panjang2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / panjang2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def titik_luar_tetangga(graf, simpul_tampil) -> list:
    """Titik area terbuka milik gedung lain yang tersambung jalur luar ke titik-titik tampilan ini.

    Dipakai tampilan Area Luar: titik tepat sebelum ramp (mis. Area Luar K10) milik gedungnya, tetapi
    letaknya di area luar, jadi ikut tampil di sana. Mengembalikan daftar (titik, hub, jarak_m)."""
    ada = {s.id for s in simpul_tampil}
    hasil = {}
    for sisi in graf.daftar_sisi():
        if isinstance(sisi, JalurLuar):
            for hub, lain in ((sisi.asal, sisi.tujuan), (sisi.tujuan, sisi.asal)):
                if hub.id in ada and lain.id not in ada and isinstance(lain, AreaTerbuka):
                    hasil.setdefault(lain.id, (lain, hub, sisi.jarak_m))
    return list(hasil.values())


def tata_letak_luar(tetangga) -> dict:
    """Koordinat tampilan (meter) titik luar di sekeliling hub: {id: (x, y)}.

    Tiap titik diletakkan sejauh panjang jalur luarnya (jadi jaraknya sesuai skala). Titik diurutkan menurut
    kode gedung lalu disebar dari barat ke timur, sehingga K02 di kiri dan K10 di kanan seperti denah kampus.
    Koordinat ini hanya untuk menggambar; rute memakai jarak_m."""
    kelompok = {}
    for titik, hub, jarak in sorted(tetangga, key=lambda t: (t[0].gedung, t[0].id)):
        kelompok.setdefault(hub.id, (hub, []))[1].append((titik, jarak))
    hasil = {}
    for hub, anggota in kelompok.values():
        for i, (titik, jarak) in enumerate(anggota):
            sudut = 0.0 if len(anggota) == 1 else math.pi * (1 - i / (len(anggota) - 1))      # pi = barat, 0 = timur
            hasil[titik.id] = (hub.koordinat[0] + jarak * math.cos(sudut), hub.koordinat[1] - jarak * math.sin(sudut))
    return hasil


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
        self.__sisi_terlihat = []            # sisi yang benar-benar digambar (tanpa ambang pintu)
        self.__koordinat = {}                # id simpul -> (x, y) meter yang dipakai untuk menggambar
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
        if self.__hasil is None or not (0 <= indeks < len(self.__hasil.ruas_langkah())):
            return
        self.__batalkan_animasi()
        dari, sampai = self.__hasil.ruas_langkah()[indeks]
        awal = self.__hasil.jalur[dari]
        self.__lantai = (awal.gedung, awal.lantai)
        self.__langkah_sorot = range(dari, sampai)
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
        xs, ys = [self.__koordinat[s.id][0] for s in simpul], [self.__koordinat[s.id][1] for s in simpul]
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
        self.__posisi, self.__obj, self.__sisi_lantai, self.__sisi_terlihat = {}, {}, [], []
        if self.__lantai is None:
            return
        simpul = [s for s in self.__graf.daftar_simpul() if (s.gedung, s.lantai) == self.__lantai]
        if not simpul:
            return
        self.__koordinat = {s.id: s.koordinat for s in simpul}
        if self.__lantai[0] in NAMA_KHUSUS:                  # Area Luar: sertakan titik luar milik gedung lain
            tetangga = titik_luar_tetangga(self.__graf, simpul)
            self.__koordinat.update(tata_letak_luar(tetangga))
            simpul += [t[0] for t in tetangga]
        self.__atur_transformasi(simpul)
        skala, ox, oy = self.__tf
        for s in simpul:
            self.__obj[s.id] = s
            x, y = self.__koordinat[s.id]
            self.__posisi[s.id] = (x * skala + ox, y * skala + oy)
        self.create_text(12, 10, anchor="nw", text=nama_gedung(self.__lantai[0]) if self.__lantai[0] in NAMA_KHUSUS else f"{self.__lantai[0]} - Lantai {self.__lantai[1]}",
                         font=tema.FONT_JUDUL, fill=tema.BIRU_TUA)

        catatan = {}                                         # id simpul -> keterangan sisi ke lantai/gedung lain
        for sisi in self.__graf.daftar_sisi():
            ada_a, ada_b = sisi.asal.id in self.__posisi, sisi.tujuan.id in self.__posisi
            if ada_a and ada_b:
                self.__sisi_lantai.append(sisi)
            elif ada_a or ada_b:
                dalam, luar = (sisi.asal, sisi.tujuan) if ada_a else (sisi.tujuan, sisi.asal)
                tempat = nama_gedung(luar.gedung) if luar.gedung != self.__lantai[0] else f"lantai {luar.lantai}"
                teks = f"{NAMA_JENIS.get(type(sisi).__name__, 'sisi')} -> {tempat}"
                catatan.setdefault(dalam.id, []).append((teks + (" (RUSAK)" if not sisi.bisa_dilewati() else ""), not sisi.bisa_dilewati()))

        # Pintu ruangan langsung membuka ke lorong utama: garis penghubungnya tidak digambar (kecuali bila rusak).
        self.__sisi_terlihat = [s for s in self.__sisi_lantai if not s.ambang_pintu() or not s.bisa_dilewati()]
        if self.__sisi_sorot in self.__sisi_terlihat:          # halo kuning di bawah garis terpilih
            x1, y1 = self.__posisi[self.__sisi_sorot.asal.id]
            x2, y2 = self.__posisi[self.__sisi_sorot.tujuan.id]
            self.create_line(x1, y1, x2, y2, fill="#FFD43B", width=13, capstyle="round")
        for sisi in self.__sisi_terlihat:
            x1, y1 = self.__posisi[sisi.asal.id]
            x2, y2 = self.__posisi[sisi.tujuan.id]
            jenis = self.__jenis_garis(sisi)
            self.create_line(x1, y1, x2, y2, **GAYA_GARIS[jenis], tags=("sisi", "rusak") if jenis == "rusak" else ("sisi",))
            if sisi.asal.berlabel and sisi.tujuan.berlabel and math.hypot(x2 - x1, y2 - y1) > 45:
                self.create_text((x1 + x2) / 2 + 4, (y1 + y2) / 2 - 8, text=f"{sisi.jarak_m:g} m",
                                 font=tema.FONT_KECIL, fill=tema.ABU)

        segmen = self.__segmen_rute()
        for i, x1, y1, x2, y2 in segmen[:len(segmen) if self.__batas is None else self.__batas]:
            sorot = self.__langkah_sorot is not None and i in self.__langkah_sorot
            self.create_line(x1, y1, x2, y2, fill=tema.BIRU_TUA if sorot else tema.AKSEN,
                             width=9 if sorot else 6, capstyle="round", tags=("rute",))

        id_rute = {t.id for t in self.__hasil.jalur} if self.__hasil is not None and self.__hasil.ditemukan() else set()
        for s in simpul:
            px, py = self.__posisi[s.id]
            r = self.R_SIMPUL if s.berlabel else 4
            if s.berlabel and s.id in id_rute and self.__batas is None:          # cincin oranye: titik ini dilewati rute
                self.create_oval(px - r - 5, py - r - 5, px + r + 5, py + r + 5, outline=tema.AKSEN, width=3, tags=("rute",))
            self.create_oval(px - r, py - r, px + r, py + r, fill=tema.WARNA_SIMPUL.get(s.jenis(), "#555"),
                             outline="#1A1A1A", width=1, tags=("simpul", f"simpul:{s.id}"))
        self.__tulis_label(simpul, catatan)
        if self.__hasil is not None and self.__hasil.ditemukan():       # petunjuk bila rute berlanjut di tempat lain
            lain = []
            for t in self.__hasil.jalur:
                tempat = teks_lantai(t.gedung, t.lantai)
                if (t.gedung, t.lantai) != self.__lantai and tempat not in lain:
                    lain.append(tempat)
            if lain:
                self.create_text(12, self.__ukuran()[1] - 10, anchor="sw", font=tema.FONT_TEBAL, fill=tema.AKSEN,
                                 text="Rute juga melewati: " + ", ".join(lain) + ". Ganti lantai untuk melihatnya.")
        for titik, warna, nama in ((self.__asal, tema.HIJAU, "Asal"), (self.__tujuan, tema.MERAH, "Tujuan")):
            if titik is not None and titik.id in self.__posisi:
                px, py = self.__posisi[titik.id]
                self.create_oval(px - 15, py - 15, px + 15, py + 15, outline=warna, width=3, tags=("penanda",))
                if not self.__hanya_mendatar(titik):        # ada garis atau nama di atas/bawah: penanda di samping
                    self.create_text(px + 18, py, anchor="w", text=nama, font=tema.FONT_TEBAL, fill=warna)
                else:
                    penanda = self.create_text(px, py - 18, anchor="s", text=nama, font=tema.FONT_TEBAL, fill=warna)
                    kotak_label = [self.bbox(i) for i in self.find_withtag("label")]
                    for _naik in range(6):                  # naikkan bila menimpa nama titik lain
                        x1, y1, x2, y2 = self.bbox(penanda)
                        if not any(x1 < k[2] and k[0] < x2 and y1 < k[3] and k[1] < y2 for k in kotak_label):
                            break
                        self.move(penanda, 0, -12)
        self.__gambar_legenda()

    @staticmethod
    def __jenis_garis(sisi) -> str:
        if not sisi.bisa_dilewati():
            return "rusak"
        return {"Ramp": "ramp", "Selasar": "selasar", "JalurLuar": "jalur luar"}.get(type(sisi).__name__, "lorong")

    def __gambar_legenda(self) -> None:
        """Arti garis di pojok kanan atas. Hanya muncul bila lantai ini memuat dua jenis garis atau lebih."""
        ada = {self.__jenis_garis(s) for s in self.__sisi_terlihat}
        if len(ada) < 2:
            return
        kanan, y = self.__ukuran()[0] - 12, 10
        for jenis in (j for j in GAYA_GARIS if j in ada):
            teks = self.create_text(kanan, y, anchor="ne", text=KETERANGAN_GARIS[jenis], font=tema.FONT_KECIL,
                                    fill=tema.ABU, tags=("legenda",))
            x1, y1, _, y2 = self.bbox(teks)
            tengah = (y1 + y2) / 2
            self.create_line(x1 - 40, tengah, x1 - 8, tengah, **GAYA_GARIS[jenis], tags=("legenda",))
            y = y2 + 6

    def __tulis_label(self, simpul, catatan) -> None:
        """Menulis nama titik beserta keterangannya. Label yang bertabrakan diturunkan sampai terbaca."""
        lebar = self.__ukuran()[0]
        terpakai = []                    # kotak (x1, y1, x2, y2) yang tidak boleh tertimpa: titik dan label
        for s in simpul:
            px, py = self.__posisi[s.id]
            r = self.R_SIMPUL if s.berlabel else 4
            terpakai.append((px - r, py - r, px + r, py + r))

        def bentrok(items) -> bool:
            return any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
                       for a in (self.bbox(i) for i in items) for b in terpakai)

        for s in sorted((s for s in simpul if s.berlabel), key=lambda s: self.__posisi[s.id]):
            px, py = self.__posisi[s.id]
            keterangan = catatan.get(s.id, [])
            items = [self.create_text(px, py, anchor="n", text=s.label_peta, font=tema.FONT_KECIL,
                                      fill=tema.TEKS, tags=("label",))]
            for teks, rusak in keterangan:
                items.append(self.create_text(px, py, anchor="n", text=teks, font=("Segoe UI", 8),
                                              fill=tema.MERAH if rusak else "#B54708", tags=("label",)))
            for item in items:                                  # geser ke dalam bila terpotong tepi kanvas
                x1, _, x2, _ = self.bbox(item)
                self.move(item, max(4 - x1, 0) + min(lebar - 4 - x2, 0), 0)
            # tinggi huruf berbeda antar komputer, jadi baris disusun dari ukuran yang benar-benar tergambar
            for di_atasnya, item in zip(items, items[1:]):
                self.move(item, 0, self.bbox(di_atasnya)[3] - self.bbox(item)[1])
            tinggi = self.bbox(items[-1])[3] - self.bbox(items[0])[1]
            baris = self.bbox(items[0])[3] - self.bbox(items[0])[1]
            di_atas = self.__di_atas_lorong(s)                  # ruangan di atas lorong: label di atasnya
            bawah = py + self.R_SIMPUL + 3
            atas = py - self.R_SIMPUL - 3 - tinggi
            y, cadangan, langkah = (atas, bawah, -baris) if di_atas else (bawah, atas, baris)
            seberang = [cadangan] if self.__hanya_mendatar(s) else []   # ruangan tidak dipindah menimpa lorong
            geser_x, ketemu = 0, False
            for calon in [y, *seberang] + [y + langkah * k for k in range(1, 11)]:     # lalu makin menjauh
                for dx in (0, -26, 26, -52, 52):                # sebelum turun lebih jauh, coba geser ke samping
                    geser = calon - self.bbox(items[0])[1]
                    for item in items:
                        self.move(item, dx - geser_x, geser)
                    geser_x = dx
                    kotak = [self.bbox(item) for item in items]
                    if min(k[0] for k in kotak) < 2 or max(k[2] for k in kotak) > lebar - 2:
                        continue                                # keluar dari kanvas
                    ketemu = not bentrok(items)
                    if ketemu:
                        break
                if ketemu:
                    break
            terpakai += [self.bbox(item) for item in items]

    def __tinggi_tetangga(self, simpul) -> list:
        """Selisih posisi tegak (piksel) semua tetangga titik ini di lantai yang tampil."""
        py = self.__posisi[simpul.id][1]
        return [self.__posisi[sisi.simpul_lain(simpul).id][1] - py for sisi in self.__sisi_lantai
                if simpul.id in (sisi.asal.id, sisi.tujuan.id)]

    def __di_atas_lorong(self, simpul) -> bool:
        """True bila semua tetangga titik ini berada di bawahnya."""
        selisih = self.__tinggi_tetangga(simpul)
        return bool(selisih) and all(d > 5 for d in selisih)

    def __hanya_mendatar(self, simpul) -> bool:
        """True bila semua garis dari titik ini mendatar, sehingga sisi atas dan bawahnya kosong."""
        return all(abs(d) <= 5 for d in self.__tinggi_tetangga(simpul))

    # ---------------- klik ----------------
    def simpul_di(self, x, y):
        """Simpul terdekat dari titik klik (maksimal 14 piksel), atau None."""
        terbaik, jarak_terbaik = None, 14.0
        for id_, (px, py) in self.__posisi.items():
            d = math.hypot(x - px, y - py)
            if d <= jarak_terbaik and self.__obj[id_].berlabel:
                terbaik, jarak_terbaik = self.__obj[id_], d
        return terbaik

    def sisi_di(self, x, y):
        """Sisi (garis) terdekat dari titik klik (maksimal 8 piksel), atau None."""
        terbaik, jarak_terbaik = None, 8.0
        for sisi in self.__sisi_terlihat:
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
