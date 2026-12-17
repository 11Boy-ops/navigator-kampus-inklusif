"""Warna, font, dan gaya bersama antarmuka. Palet selaras dengan slide presentasi (biru tua dan teal)."""
from tkinter import ttk

NAMA_APLIKASI = "Navigator Kampus Inklusif"       # satu-satunya tempat untuk mengganti nama aplikasi

BIRU_TUA, BIRU_SEDANG, TEAL = "#0B3C5D", "#16507C", "#0E6E7E"
TEAL_MUDA, LATAR, TEKS, ABU = "#D6EEF2", "#F4F7FA", "#1A1A1A", "#667085"
AKSEN, MERAH, HIJAU, GARIS = "#E8590C", "#C92A2A", "#2B8A3E", "#98A2B3"

# Warna titik menurut hasil Simpul.jenis() (polymorphism: tiap kelas simpul menyebut jenisnya sendiri)
WARNA_SIMPUL = {"Ruangan": "#7F77DD", "Persimpangan": "#98A2B3", "Titik Pintu": "#98A2B3", "Pintu Masuk": "#1D9E75", "Pintu Tanpa Ramp": "#BA7517",
                "Area Terbuka": "#639922", "Ruang Terbatas": "#E24B4A"}

FONT_NORMAL = ("Segoe UI", 10)
FONT_TEBAL = ("Segoe UI", 10, "bold")
FONT_KECIL = ("Segoe UI", 9)
FONT_JUDUL = ("Segoe UI", 14, "bold")


def terapkan_gaya(akar) -> None:
    """Mengatur tema ttk sekali untuk seluruh aplikasi."""
    s = ttk.Style(akar)
    s.theme_use("clam")                              # tema yang warnanya bisa diatur di semua sistem
    s.configure(".", font=FONT_NORMAL, background=LATAR, foreground=TEKS)
    s.configure("TLabel", background=LATAR)
    s.configure("TCheckbutton", background=LATAR)
    s.configure("TButton", padding=(10, 6))
    s.map("TCombobox", fieldbackground=[("readonly", "white")], background=[("readonly", "white")])
    for nama, warna, aktif in (("Aksen.TButton", TEAL, BIRU_TUA), ("Header.TButton", BIRU_SEDANG, TEAL),
                               ("Bahaya.TButton", MERAH, "#8F1D1D")):
        s.configure(nama, background=warna, foreground="white", padding=(12, 7), font=FONT_TEBAL)
        s.map(nama, background=[("disabled", "#B8C0CC"), ("active", aktif)], foreground=[("disabled", "#F0F2F5")])
    s.configure("Menu.TButton", background="white", foreground=BIRU_TUA, padding=(18, 14), font=("Segoe UI", 12, "bold"))
    s.map("Menu.TButton", background=[("disabled", "#E4E7EC"), ("active", TEAL_MUDA)], foreground=[("disabled", "#98A2B3")])
