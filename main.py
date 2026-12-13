"""Pintu masuk aplikasi Navigator Kampus Inklusif. Jalankan: python main.py"""
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from navigator.antarmuka import Aplikasi
from navigator.antarmuka.tema import NAMA_APLIKASI

FOLDER = Path(__file__).resolve().parent


def main() -> None:
    try:
        # laporan dan statistik disimpan di data_pengguna/ (diabaikan Git)
        aplikasi = Aplikasi(FOLDER / "data" / "denah.json", folder_simpan=FOLDER / "data_pengguna")
    except (FileNotFoundError, ValueError) as galat:
        akar = tk.Tk()
        akar.withdraw()
        messagebox.showerror(NAMA_APLIKASI, f"Denah tidak dapat dimuat.\n\n{galat}\n\n"
                                            "Jalankan: python data/denah_tools.py bangun")
        return
    aplikasi.mainloop()


if __name__ == "__main__":
    main()
