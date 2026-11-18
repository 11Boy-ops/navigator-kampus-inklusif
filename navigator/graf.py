"""Graf denah: menyimpan semua simpul dan sisi (adjacency list, tidak berarah)."""
from functools import singledispatchmethod

from .simpul import Simpul
from .sisi import Sisi


class GrafDenah:
    """Menyimpan jaringan simpul dan sisi, serta menyediakan akses yang aman."""

    def __init__(self):
        self.__simpul: dict[str, Simpul] = {}          # id -> objek Simpul
        self.__adjacency: dict[str, list[Sisi]] = {}   # id -> daftar sisi yang menempel
        self.__sisi: list[Sisi] = []                   # semua sisi, masing-masing satu kali
        self.__pasangan: set = set()                   # untuk mencegah sisi ganda

    # ---- method overloading (disimulasikan dengan singledispatchmethod) ----
    # Python tidak punya overloading bawaan. Nama 'tambah' sama, tetapi perilakunya
    # dipilih berdasarkan tipe argumen: Simpul, Sisi, atau dict.
    @singledispatchmethod
    def tambah(self, objek) -> None:
        raise TypeError(f"Tidak bisa menambahkan objek bertipe {type(objek).__name__}.")

    @tambah.register(Simpul)
    def _(self, objek: Simpul) -> None:
        """Menambah satu simpul ke graf."""
        if objek.id in self.__simpul:
            raise ValueError(f"ID simpul sudah ada: {objek.id}")
        self.__simpul[objek.id] = objek
        self.__adjacency[objek.id] = []

    @tambah.register(Sisi)
    def _(self, objek: Sisi) -> None:
        """Menambah satu sisi. Kedua ujungnya harus sudah ada di graf."""
        for ujung in (objek.asal, objek.tujuan):
            if ujung.id not in self.__simpul:
                raise ValueError(f"Simpul {ujung.id} belum ada di graf.")
        kunci = frozenset((objek.asal.id, objek.tujuan.id))
        if kunci in self.__pasangan:
            raise ValueError(f"Sisi {objek.asal.id} - {objek.tujuan.id} sudah ada (sisi bersifat dua arah).")
        self.__pasangan.add(kunci)
        self.__sisi.append(objek)
        # objek yang sama didaftarkan di kedua ujung, jadi status rusak berlaku dua arah
        self.__adjacency[objek.asal.id].append(objek)
        self.__adjacency[objek.tujuan.id].append(objek)

    @tambah.register(dict)
    def _(self, objek: dict) -> None:
        """Menambah dari dictionary: ada kunci 'asal' berarti sisi, selain itu simpul."""
        if "asal" in objek:
            self.tambah(Sisi.dari_dict(objek, self.ambil_simpul))
        else:
            self.tambah(Simpul.dari_dict(objek))

    # ---- akses data ----
    def ambil_simpul(self, id: str) -> Simpul:
        """Mengambil simpul berdasarkan ID. KeyError jika tidak ada."""
        if id not in self.__simpul:
            raise KeyError(f"Simpul tidak ditemukan: {id}")
        return self.__simpul[id]

    def tetangga(self, simpul: Simpul) -> list[Sisi]:
        """Daftar sisi yang menempel pada simpul (dikembalikan sebagai salinan)."""
        if simpul.id not in self.__adjacency:
            raise ValueError(f"Simpul {simpul.id} tidak ada di graf.")
        return list(self.__adjacency[simpul.id])

    def daftar_simpul(self) -> list[Simpul]:
        return list(self.__simpul.values())

    def daftar_sisi(self) -> list[Sisi]:
        return list(self.__sisi)
