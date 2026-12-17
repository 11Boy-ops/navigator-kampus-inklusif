# Matriks use case

Penelusuran dari setiap use case pada use case diagram (`use_case_diagram_navigator.png`) ke kelas yang
mengerjakannya dan tes yang membuktikannya. Semua tes ada di `tests/test_use_case.py` dan menjalankan aplikasi
sungguhan lewat halamannya (klik pada peta, ekspor, simpan dan muat ulang).

| No | Use case | Relasi | Kelas dan method utama | Tes |
|----|----------|--------|------------------------|-----|
| 1 | Membuka Menu Utama | | `Aplikasi`, `HalamanMenu` | `test_uc01_membuka_menu_utama_dan_memuat_data_denah` |
| 1a | Memuat Data Denah | include 1 | `PemuatDenah.muat`, `GrafDenah` | sama dengan nomor 1 |
| 2 | Mencari Rute | | `HalamanCariRute.hitung`, `PencariRute.cari` | semua tes `test_uc02_*` |
| 2a | Memilih Asal dan Tujuan pada Peta | include 2 | `KanvasPeta.klik_di`, `HalamanCariRute.pilih_titik` | `test_uc02_include_memilih_asal_dan_tujuan_pada_peta_extend_berpindah_lantai` |
| 2b | Berpindah Lantai Denah | extend 2a | `HalamanCariRute.atur_lantai`, `KanvasPeta.tampilkan_lantai` | tes yang sama dengan 2a |
| 2c | Memilih Profil Rute | include 2 | `RuteBiasa`, `RuteMobilitasTerbatas`, `RuteKursiRoda` (strategi) | `test_uc02_include_memilih_profil_rute` |
| 2d | Menampilkan Rute dan Langkah-langkah | include 2 | `HasilRute.langkah`, `KanvasPeta.animasikan` | `test_uc02_include_menampilkan_rute_dan_langkah_langkah` |
| 2e | Mencatat Statistik Pencarian | include 2 | `Statistik.catat` | `test_uc02_include_mencatat_statistik_pencarian` |
| 2f | Mengekspor Hasil Rute (CSV/Teks) | extend 2 | `EksporCSV`, `EksporTeks`, `HalamanCariRute.ekspor_ke` | `test_uc02_extend_mengekspor_hasil_rute_csv_dan_teks` |
| 2g | Mempertimbangkan Kondisi Hujan | extend 2 | `JalurLuar.waktu_tempuh`, `PencariRute.cari(hujan=)` | `test_uc02_extend_mempertimbangkan_kondisi_hujan` |
| 3 | Melihat Statistik Penggunaan | | `HalamanStatistik`, `Statistik` | `test_uc03_melihat_statistik_ruangan_terpopuler_dan_jumlah_rute` |
| 3a | Melihat Ruangan Terpopuler | include 3 | `Statistik.ruangan_terpopuler` | tes yang sama dengan 3 |
| 3b | Melihat Jumlah Rute Dicari | include 3 | `Statistik.jumlah_rute`, `jumlah_gagal` | tes yang sama dengan 3 |
| 4 | Memainkan Misi Tantangan | | `HalamanTantangan` | `test_uc04_*` |
| 4a | Memulai Misi Acak | include 4 | `MisiTantangan.buat_acak` | `test_uc04_include_memulai_misi_acak_...` |
| 4b | Menghitung Skor | include 4 | `MisiTantangan.hitung_skor` | tes yang sama dengan 4a |
| 4c | Menyimpan Skor ke Leaderboard | include 4 | `Leaderboard.tambah`, `Leaderboard.simpan` | tes yang sama dengan 4a |
| 5 | Melihat Leaderboard | | `Leaderboard.top`, papan pada `HalamanTantangan` (skor tersimpan dimuat `Leaderboard.muat` oleh `Aplikasi` saat dibuka) | `test_uc05_melihat_leaderboard_...` |
| 6 | Melaporkan Fasilitas Rusak | | `HalamanLaporan.lapor`, `LaporanFasilitas.lapor` | `test_uc06_melaporkan_fasilitas_rusak_dengan_jalur_dan_alasan` |
| 6a | Memilih Jalur dan Alasan Kerusakan | include 6 | `HalamanLaporan.pilih_sisi`, `atur_alasan` | tes yang sama dengan 6 |

Catatan: Use case "Melihat Leaderboard" dibuka dari halaman Mode Tantangan, sesuai activity diagram AD-06
(papan skor selalu tampil di halaman itu, tanpa harus memulai misi).
