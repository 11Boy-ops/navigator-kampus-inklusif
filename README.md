# Navigator Kampus Inklusif

Aplikasi navigasi indoor berbasis graf untuk gedung K10 dan K02 Fakultas Vokasi Unesa.
Proyek UAS Pemrograman Berorientasi Objek (Python, Tkinter).

## Struktur
- `navigator/` : model (Simpul, Sisi, GrafDenah, PemuatDenah) dan pencarian rute (StrategiRute, HasilRute, PencariRute) serta layanan (LaporanFasilitas, Statistik, Pengekspor), serta Mode Tantangan (MisiTantangan, Leaderboard)
- `data/`      : data denah (CSV hasil survei, denah.json, denah_tools.py, panduan survei)
- `navigator/antarmuka/` : antarmuka Tkinter (Aplikasi, KanvasPeta, halaman-halaman)
- `main.py`    : pintu masuk aplikasi
- `tests/`     : tes otomatis (unittest); memakai data contoh sendiri di `tests/data_uji/`, jadi aman mengganti `data/denah.json` dengan data survei
- `demo_model.py` : demo singkat pembacaan denah
- `demo_rute.py`  : demo pencarian rute untuk tiga profil
- `demo_layanan.py` : demo lapor fasilitas, statistik, dan ekspor

## Menjalankan
    python main.py                            # membuka aplikasi
    python -m unittest discover -s tests -t . -v
    python demo_model.py
    python demo_rute.py                       # atau: python demo_rute.py ASAL TUJUAN --hujan
    python demo_layanan.py
    python data/denah_tools.py bangun      # CSV -> denah.json + pemeriksaan
    python data/rantai_koordinat.py        # data/draf: arah + panjang (cm) -> simpul.csv dan sisi.csv

## Status
- [x] Model denah dan pemuat data
- [x] Strategi rute dan pencari rute (Dijkstra)
- [x] Antarmuka Tkinter (menu, Cari Rute, Lapor Fasilitas, Statistik)
- [x] Lapor fasilitas, statistik, ekspor (logika)
- [x] Mode tantangan dan leaderboard

Data pada `data/` saat ini masih CONTOH, harus diganti hasil survei.
