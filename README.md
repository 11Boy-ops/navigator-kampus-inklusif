# Navigator Kampus Inklusif

Aplikasi navigasi indoor berbasis graf untuk gedung K10 dan K02 Fakultas Vokasi Unesa, termasuk jalur di Area Luar
di antara keduanya. Proyek UAS Pemrograman Berorientasi Objek (Python, Tkinter).

## Struktur
- `navigator/` : model (Simpul, Sisi, GrafDenah, PemuatDenah), pencarian rute (StrategiRute, HasilRute, PencariRute),
  layanan (LaporanFasilitas, Statistik, Pengekspor), serta Mode Tantangan (MisiTantangan, Leaderboard)
- `navigator/antarmuka/` : antarmuka Tkinter (Aplikasi, KanvasPeta, halaman-halaman)
- `main.py` : pintu masuk aplikasi
- `data/` : data denah yang dibuka aplikasi (`gedung.csv`, `simpul.csv`, `sisi.csv`, `denah.json`), alat pemeriksa data
  (`denah_tools.py`), penggabung data (`gabung_denah.py`), dan panduan survei
  - `data/draf_k10/`, `data/draf_k02/`, `data/draf_luar/` : data survei per gedung dan Area Luar
  - `data/penghubung.csv` : jalur luar antar gedung
  - `data/draf_gabungan/` : hasil penggabungan (dibuat oleh `gabung_denah.py`), termasuk `daftar_estimasi.csv`
- `tests/` : tes otomatis (unittest). Tes memakai data contoh sendiri di `tests/data_uji/`, jadi aman mengganti data denah
- `docs/` : class diagram, activity diagram, use case diagram, matriks use case (`MATRIKS_USE_CASE.md`), lembar survei
- `demo_model.py`, `demo_rute.py`, `demo_layanan.py` : demo singkat di terminal

## Menjalankan
Jalankan semua perintah dari folder proyek.

    python main.py                                 # membuka aplikasi dengan denah K10, K02, dan Area Luar
    python -m unittest discover -s tests -t . -v   # tes otomatis
    python demo_model.py                           # demo membaca denah
    python demo_rute.py                            # demo rute tiga profil (atau: python demo_rute.py ASAL TUJUAN --hujan)
    python demo_layanan.py                         # demo lapor fasilitas, statistik, dan ekspor
    python main.py data/draf_k10/denah.json        # coba satu gedung saja (laporan dan skornya disimpan di folder itu)

Laporan, statistik, dan skor disimpan di `data_pengguna/` (tidak ikut Git). Hapus foldernya untuk memulai dari awal.

## Memperbarui data denah
Data utama adalah salinan hasil penggabungan data per gedung. Setelah mengubah CSV di `data/draf_k10`, `data/draf_k02`,
`data/draf_luar`, atau `data/penghubung.csv`:

    python data/gabung_denah.py                    # menggabungkan dan memeriksa, hasil di data/draf_gabungan
    # salin gedung.csv, simpul.csv, dan sisi.csv dari data/draf_gabungan ke data/ (timpa)
    python data/denah_tools.py bangun              # membuat data/denah.json dan memeriksanya

Langkah rinci pengukuran dan penulisan CSV ada di `data/PANDUAN_SURVEI.md`.

## Status
- [x] Model denah dan pemuat data
- [x] Strategi rute dan pencari rute (Dijkstra)
- [x] Antarmuka Tkinter (menu, Cari Rute, Lapor Fasilitas, Statistik, Mode Tantangan)
- [x] Lapor fasilitas, statistik, ekspor CSV dan teks
- [x] Mode tantangan dan leaderboard
- [x] Denah K10 (lantai 1 dan 2; lantai 3 berupa area terbatas), K02 (lantai 1 dan 2), dan Area Luar
- [ ] Angka ukur: sebagian jarak, panjang tangga dan ramp, serta jalur luar masih ESTIMASI. Daftarnya ada di
  `data/draf_gabungan/daftar_estimasi.csv`
- [ ] Belum dimodelkan: tangga kecil di Pintu Selatan K10 lantai 1 dan ramp kecil di Pintu Barat K02 lantai 1

## Penelusuran use case
Setiap use case pada use case diagram dipetakan ke kelas dan tesnya di `docs/MATRIKS_USE_CASE.md`.
Tesnya ada di `tests/test_use_case.py` dan memakai aplikasi sungguhan.
