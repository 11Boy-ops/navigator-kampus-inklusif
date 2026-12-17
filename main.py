"""Pintu masuk aplikasi Navigator Kampus Inklusif. Jalankan: python main.py
Untuk mencoba denah lain: python main.py data/draf_k10/denah.json"""
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from navigator.antarmuka import Aplikasi
from navigator.antarmuka.tema import NAMA_APLIKASI

FOLDER = Path(__file__).resolve().parent


def main() -> None:
    try:
        # laporan dan statistik disimpan di data_pengguna/ (diabaikan Git)
        denah = sys.argv[1] if len(sys.argv) > 1 else FOLDER / "data" / "denah.json"
        # denah percobaan memakai folder simpan sendiri agar laporan dan skor utama tidak tercampur
        simpan = Path(denah).parent / "data_pengguna" if len(sys.argv) > 1 else FOLDER / "data_pengguna"
        aplikasi = Aplikasi(denah, folder_simpan=simpan)
    except (FileNotFoundError, ValueError) as galat:
        akar = tk.Tk()
        akar.withdraw()
        messagebox.showerror(NAMA_APLIKASI, f"Denah tidak dapat dimuat.\n\n{galat}\n\n"
                                            "Jalankan: python data/denah_tools.py bangun")
        return
    aplikasi.mainloop()


if __name__ == "__main__":
    main()
