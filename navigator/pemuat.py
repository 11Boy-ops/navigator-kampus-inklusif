"""Pemuat denah: membaca denah.json menjadi objek GrafDenah."""
import json
from pathlib import Path

from .graf import GrafDenah
from .simpul import Simpul
from .sisi import Sisi


class PemuatDenah:
    """Alur kerja muat(): baca file -> buat semua simpul -> buat semua sisi -> kembalikan graf."""

    def muat(self, path) -> GrafDenah:
        data = self.__baca_json(Path(path))
        graf = GrafDenah()
        for d in data.get("simpul", []):                  # simpul dulu, karena sisi membutuhkannya
            graf.tambah(self.__buat_simpul(d))
        for d in data.get("sisi", []):
            graf.tambah(self.__buat_sisi(d, graf))
        return graf

    def __baca_json(self, path: Path) -> dict:
        """Membaca file JSON dan memberi pesan galat yang jelas."""
        if not path.exists():
            raise FileNotFoundError(f"File denah tidak ditemukan: {path}")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as galat:
            raise ValueError(f"Isi {path.name} bukan JSON yang valid: {galat}") from galat

    def __buat_simpul(self, data: dict) -> Simpul:
        return Simpul.dari_dict(data)

    def __buat_sisi(self, data: dict, graf: GrafDenah) -> Sisi:
        return Sisi.dari_dict(data, graf.ambil_simpul)
