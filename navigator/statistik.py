"""Statistik penggunaan: jumlah pencarian rute dan ruangan yang paling sering dituju."""
import json
from collections import Counter
from pathlib import Path

from .simpul import Ruangan, Simpul


class Statistik:
    """Mencatat setiap pencarian rute. Pencarian yang gagal juga dihitung, karena gagal
    menjangkau sebuah ruangan adalah informasi berguna (mis. ruangan di lantai 2 untuk kursi roda)."""

    def __init__(self):
        self.__pencarian_ruangan = Counter()     # id ruangan -> berapa kali menjadi tujuan
        self.__nama_ruangan = {}                 # id ruangan -> nama (untuk ditampilkan)
        self.__jumlah_rute = 0
        self.__jumlah_gagal = 0

    @property
    def jumlah_rute(self) -> int:
        """Jumlah seluruh pencarian rute (berhasil maupun gagal)."""
        return self.__jumlah_rute

    @property
    def jumlah_gagal(self) -> int:
        return self.__jumlah_gagal

    def catat(self, hasil, tujuan: Simpul) -> None:
        """Mencatat satu pencarian. Hanya tujuan berjenis Ruangan yang masuk peringkat."""
        if not isinstance(tujuan, Simpul):
            raise TypeError("Tujuan harus berupa objek Simpul.")
        self.__jumlah_rute += 1
        if not hasil.ditemukan():
            self.__jumlah_gagal += 1
        if isinstance(tujuan, Ruangan):
            self.__pencarian_ruangan[tujuan.id] += 1
            self.__nama_ruangan[tujuan.id] = tujuan.nama

    def ruangan_terpopuler(self, n: int = 3) -> list:
        """n ruangan yang paling sering dituju, sebagai daftar (id, nama, jumlah)."""
        if n < 1:
            raise ValueError("n harus minimal 1.")
        return [(i, self.__nama_ruangan[i], j) for i, j in self.__pencarian_ruangan.most_common(n)]

    def simpan(self, path) -> None:
        """Menyimpan statistik ke file JSON agar tidak hilang saat aplikasi ditutup."""
        data = {"jumlah_rute": self.__jumlah_rute, "jumlah_gagal": self.__jumlah_gagal,
                "ruangan": {i: {"nama": self.__nama_ruangan[i], "jumlah": j}
                            for i, j in self.__pencarian_ruangan.items()}}
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def muat(self, path) -> bool:
        """Memuat statistik dari file JSON. Mengembalikan False bila file belum ada."""
        path = Path(path)
        if not path.exists():
            return False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            jumlah_rute, jumlah_gagal = int(data["jumlah_rute"]), int(data["jumlah_gagal"])
            ruangan = {i: (v["nama"], int(v["jumlah"])) for i, v in data["ruangan"].items()}
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, AttributeError) as galat:
            raise ValueError(f"Isi {path.name} bukan file statistik yang valid: {galat}") from galat
        self.__jumlah_rute, self.__jumlah_gagal = jumlah_rute, jumlah_gagal
        self.__pencarian_ruangan = Counter({i: j for i, (_, j) in ruangan.items()})
        self.__nama_ruangan = {i: nama for i, (nama, _) in ruangan.items()}
        return True
