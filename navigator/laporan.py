"""Laporan fasilitas rusak: mencatat dan memulihkan kondisi sisi (ramp, pintu, lorong)."""
import json
from datetime import datetime
from pathlib import Path


class LaporanFasilitas:
    """Mengubah kondisi Sisi lewat method resminya (tandai_rusak / perbaiki) dan menyimpan
    riwayatnya. Setelah dilaporkan rusak, PencariRute otomatis menghindari sisi tersebut."""

    # Pilihan alasan untuk dropdown di antarmuka (boleh juga mengetik alasan lain)
    ALASAN_UMUM = ("Ramp tertutup", "Pintu terkunci", "Lorong tergenang", "Lantai licin", "Lainnya")
    _KUNCI_WAJIB = {"waktu", "tindakan", "asal", "tujuan", "alasan"}

    def __init__(self):
        self.__riwayat: list = []

    @property
    def riwayat(self) -> list:
        """Seluruh riwayat laporan dan perbaikan (salinan, aman diubah pemanggil)."""
        return [dict(r) for r in self.__riwayat]

    def lapor(self, sisi, alasan: str) -> None:
        """Melaporkan sisi rusak. Alasan wajib diisi; sisi yang sudah rusak tidak bisa dilaporkan lagi."""
        alasan = (alasan or "").strip()
        if not alasan:
            raise ValueError("Alasan kerusakan wajib diisi.")
        if not sisi.bisa_dilewati():
            raise ValueError("Sisi ini sudah dilaporkan rusak.")
        sisi.tandai_rusak(alasan)
        self.__catat("lapor", sisi, alasan)

    def perbaiki(self, sisi) -> None:
        """Menandai sisi sudah normal kembali."""
        if sisi.bisa_dilewati():
            raise ValueError("Sisi ini tidak sedang dilaporkan rusak.")
        sisi.perbaiki()
        self.__catat("perbaiki", sisi, "")

    def daftar_aktif(self) -> list:
        """Laporan yang masih berlaku: pelaporan terakhir pada sebuah sisi belum diikuti perbaikan."""
        aktif = {}
        for r in self.__riwayat:
            kunci = frozenset((r["asal"], r["tujuan"]))
            if r["tindakan"] == "lapor":
                aktif[kunci] = r
            else:
                aktif.pop(kunci, None)
        return [dict(r) for r in aktif.values()]

    def simpan(self, path) -> None:
        Path(path).write_text(json.dumps({"riwayat": self.__riwayat}, ensure_ascii=False, indent=2), encoding="utf-8")

    def muat(self, path, graf) -> list:
        """Memuat riwayat dari file lalu menerapkan kembali laporan aktif pada graf.
        Mengembalikan laporan yang dilewati karena sisinya tidak ada lagi di graf (mis. data denah berubah)."""
        path = Path(path)
        if not path.exists():
            return []
        try:
            riwayat = json.loads(path.read_text(encoding="utf-8"))["riwayat"]
            if not all(self._KUNCI_WAJIB <= set(r) for r in riwayat):
                raise KeyError("ada catatan yang kunci wajibnya tidak lengkap")
        except (json.JSONDecodeError, KeyError, TypeError) as galat:
            raise ValueError(f"Isi {path.name} bukan file laporan yang valid: {galat}") from galat
        self.__riwayat = riwayat
        peta = {frozenset((s.asal.id, s.tujuan.id)): s for s in graf.daftar_sisi()}
        dilewati = []
        for r in self.daftar_aktif():
            sisi = peta.get(frozenset((r["asal"], r["tujuan"])))
            if sisi is None:
                dilewati.append(r)
            elif sisi.bisa_dilewati():
                sisi.tandai_rusak(r["alasan"])
        return dilewati

    def __catat(self, tindakan: str, sisi, alasan: str) -> None:
        self.__riwayat.append({"waktu": datetime.now().isoformat(timespec="seconds"), "tindakan": tindakan,
                               "asal": sisi.asal.id, "tujuan": sisi.tujuan.id,
                               "tipe": type(sisi).__name__, "alasan": alasan})
