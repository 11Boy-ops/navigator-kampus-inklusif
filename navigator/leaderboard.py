"""Leaderboard: daftar skor Mode Tantangan yang disimpan ke file JSON."""
import json
from pathlib import Path


class Leaderboard:
    PANJANG_NAMA = 20

    def __init__(self):
        self.__skor = []          # private: list of dict {"nama": str, "skor": int}, urut waktu masuk

    def tambah(self, nama: str, skor: int) -> None:
        if skor < 0:
            raise ValueError("Skor tidak boleh negatif.")
        nama = str(nama).strip()[:self.PANJANG_NAMA] or "Anonim"
        self.__skor.append({"nama": nama, "skor": int(skor)})

    def top(self, n: int = 10) -> list:
        """n skor tertinggi (salinan). Skor sama: yang lebih dulu masuk berada di atas."""
        if n < 1:
            raise ValueError("n harus minimal 1.")
        return [dict(e) for e in sorted(self.__skor, key=lambda e: e["skor"], reverse=True)[:n]]

    def peringkat(self, skor: int) -> int:
        """Peringkat sebuah skor (1 = tertinggi)."""
        return 1 + sum(1 for e in self.__skor if e["skor"] > skor)

    def simpan(self, path) -> None:
        Path(path).write_text(json.dumps(self.__skor, ensure_ascii=False, indent=2), encoding="utf-8")

    def muat(self, path) -> bool:
        """Memuat skor. Mengembalikan False bila file belum ada."""
        path = Path(path)
        if not path.exists():
            return False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            skor = [{"nama": str(e["nama"]), "skor": int(e["skor"])} for e in data]
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as galat:
            raise ValueError(f"Isi {path.name} bukan file leaderboard yang valid: {galat}") from galat
        self.__skor = skor
        return True
