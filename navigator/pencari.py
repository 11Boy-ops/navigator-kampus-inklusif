"""PencariRute: mencari rute terbaik dengan algoritma Dijkstra."""
import heapq
import itertools
import math
from collections import deque

from .graf import GrafDenah
from .hasil import HasilRute


class PencariRute:
    """Alur kerja cari(): validasi titik -> Dijkstra dengan biaya dari strategi -> susun HasilRute.
    Bila gagal, dijelaskan penyebabnya (area terbatas, fasilitas rusak, atau tidak sesuai profil)."""

    def __init__(self, graf: GrafDenah):
        self.__graf = graf

    def cari(self, asal, tujuan, strategi, hujan: bool = False) -> HasilRute:
        """Mencari rute dari asal ke tujuan. asal/tujuan boleh berupa objek Simpul atau ID (str)."""
        asal, tujuan = self.__ke_simpul(asal), self.__ke_simpul(tujuan)
        for peran, titik in (("Tujuan", tujuan), ("Titik asal", asal)):
            if not titik.bisa_diakses():
                return HasilRute.gagal(f"{peran} '{titik.nama}' adalah area terbatas dan tidak dapat diakses.")
            if not titik.bisa_diakses(strategi):
                return HasilRute.gagal(f"{peran} '{titik.nama}' tidak punya ramp, jadi tidak bisa dipakai "
                                       f"profil {strategi.nama()}.")
        if asal.id == tujuan.id:
            return HasilRute.berhasil([asal], [], 0.0)
        hasil = self.__dijkstra(asal, tujuan, strategi, hujan)
        if hasil is not None:
            return hasil
        return HasilRute.gagal(self.__jelaskan_kegagalan(asal, tujuan, strategi))

    def __ke_simpul(self, titik):
        """Mengubah ID atau objek Simpul menjadi objek Simpul milik graf (KeyError bila tidak ada)."""
        return self.__graf.ambil_simpul(titik if isinstance(titik, str) else titik.id)

    def __dijkstra(self, asal, tujuan, strategi, hujan):
        """Dijkstra dengan priority queue (heapq). Mengembalikan HasilRute, atau None bila tidak terjangkau."""
        biaya = {asal.id: 0.0}                    # biaya terbaik sementara menuju tiap simpul
        sebelum = {}                              # id -> (simpul sebelumnya, sisi yang dilewati)
        urut = itertools.count()                  # pemutus seri agar objek tidak saling dibandingkan
        antre = [(0.0, next(urut), asal)]
        while antre:
            b, _, u = heapq.heappop(antre)
            if b > biaya.get(u.id, math.inf):     # entri usang: sudah ada jalur yang lebih murah
                continue
            if u.id == tujuan.id:
                break
            for sisi in self.__graf.tetangga(u):
                v = sisi.simpul_lain(u)
                if not v.bisa_diakses(strategi):  # area terbatas / ditolak strategi
                    continue
                w = strategi.bobot_sisi(sisi, hujan)
                if w < 0:
                    raise ValueError("Bobot sisi tidak boleh negatif (syarat Dijkstra).")
                if math.isinf(w):                 # sisi ditolak (rusak atau tidak sesuai profil)
                    continue
                if b + w < biaya.get(v.id, math.inf):
                    biaya[v.id] = b + w
                    sebelum[v.id] = (u, sisi)
                    heapq.heappush(antre, (b + w, next(urut), v))
        if tujuan.id not in biaya:
            return None
        jalur, dilewati, kini = [tujuan], [], tujuan          # susun ulang jalur dari tujuan ke asal
        while kini.id != asal.id:
            u, sisi = sebelum[kini.id]
            dilewati.append(sisi); jalur.append(u); kini = u
        jalur.reverse(); dilewati.reverse()
        # waktu yang dilaporkan adalah waktu nyata, bukan biaya (biaya bisa memuat penalti profil)
        waktu = sum(s.waktu_tempuh(hujan) for s in dilewati)
        return HasilRute.berhasil(jalur, dilewati, waktu)

    def __ada_jalur(self, asal, tujuan, sisi_boleh) -> bool:
        """BFS sederhana: adakah jalur bila hanya sisi yang lolos sisi_boleh yang dipakai?"""
        terlihat, antre = {asal.id}, deque([asal])
        while antre:
            u = antre.popleft()
            if u.id == tujuan.id:
                return True
            for sisi in self.__graf.tetangga(u):
                v = sisi.simpul_lain(u)
                if v.id not in terlihat and v.bisa_diakses() and sisi_boleh(sisi):
                    terlihat.add(v.id); antre.append(v)
        return False

    def __jelaskan_kegagalan(self, asal, tujuan, strategi) -> str:
        """Menentukan penyebab: tidak tersambung, terputus karena rusak, atau tidak sesuai profil."""
        if not self.__ada_jalur(asal, tujuan, lambda s: True):
            return "Tujuan tidak tersambung ke jaringan denah dari titik asal."
        if not self.__ada_jalur(asal, tujuan, lambda s: s.bisa_dilewati()):
            return "Jalur menuju tujuan terputus karena ada fasilitas yang dilaporkan rusak."
        return (f"Tidak ada jalur yang sesuai profil {strategi.nama()}. Jalur yang tersedia melewati "
                f"tangga atau fasilitas yang tidak memenuhi profil ini, atau alternatifnya sedang rusak.")
