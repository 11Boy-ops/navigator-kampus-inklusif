# Navigator Kampus Inklusif

Aplikasi navigasi indoor berbasis graf untuk gedung K10 dan K02 Fakultas Vokasi Unesa.
Proyek UAS Pemrograman Berorientasi Objek (Python, Tkinter).

## Struktur
- `navigator/` : model (Simpul, Sisi, GrafDenah, PemuatDenah)
- `data/`      : data denah (CSV hasil survei, denah.json, denah_tools.py, panduan survei)
- `tests/`     : tes otomatis (unittest)
- `demo_model.py` : demo singkat pembacaan denah

## Menjalankan
    python -m unittest discover -s tests -t . -v
    python demo_model.py
    python data/denah_tools.py bangun      # CSV -> denah.json + pemeriksaan

## Status
- [x] Model denah dan pemuat data
- [ ] Strategi rute dan pencari rute (Dijkstra)
- [ ] Antarmuka Tkinter
- [ ] Lapor fasilitas, statistik, ekspor
- [ ] Mode tantangan (tambahan)

Data pada `data/` saat ini masih CONTOH, harus diganti hasil survei.
