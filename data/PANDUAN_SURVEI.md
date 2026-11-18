# Panduan Survei dan Data Denah

Data di `simpul.csv` dan `sisi.csv` saat ini hanya CONTOH. Ganti seluruh barisnya dengan hasil survei.

## 1. Alur kerja
1. Survei lantai demi lantai, isi `simpul.csv` dan `sisi.csv` (bisa dibuka di Excel atau Google Sheets, simpan tetap sebagai CSV UTF-8).
2. Jalankan `python denah_tools.py bangun` untuk menghasilkan `denah.json` sekaligus memeriksanya.
3. Perbaiki semua GALAT sampai muncul "data valid". Aplikasi nanti hanya membaca `denah.json`.

## 2. Konvensi ID simpul
Format: `GEDUNG-LANTAI-KODE`, huruf besar, tanpa spasi. Contoh: `K10-1-R101`, `K10-2-J01`, `K02-1-PM`.

| Tipe simpul | Dipakai untuk | Kode saran |
|---|---|---|
| `ruangan` | Ruang kelas, lab, kantor | R101, LAB1 |
| `persimpangan` | Belokan, pertigaan, lobi, kaki dan puncak tangga | J01, LB, TG |
| `pintu_masuk` | Pintu masuk gedung | PM |
| `area_terbuka` | Titik di area luar gedung (jika diperlukan) | AT1 |
| `ruang_terbatas` | Area yang tidak boleh diakses (lantai 3 K10) | AREA |

Letakkan simpul pada setiap ruangan penting dan setiap belokan lorong. Lorong lurus panjang tidak perlu dipecah.

## 3. Tipe sisi (penghubung)
Sisi bersifat dua arah, jadi setiap pasangan simpul cukup ditulis satu baris.

| Tipe | Menghubungkan | Isian khusus |
|---|---|---|
| `lorong` | Dua simpul di gedung dan lantai yang sama | |
| `ramp` | Dua simpul di gedung dan lantai yang sama | `kemiringan` (persen) |
| `tangga` | Dua simpul di lantai berbeda, gedung yang sama | `jumlah_anak_tangga` |
| `jalur_luar` | Dua simpul di gedung berbeda | Jarak K10-K02 diasumsikan 40 m |

Kolom `hambatan` diisi catatan singkat jika ada (pintu sempit, lantai licin, dan sebagainya).

## 4. Cara mencatat koordinat dan jarak
- Gambar sketsa denah di kertas kotak-kotak, satu lembar per gedung per lantai.
- Koordinat `x_m` dan `y_m` adalah posisi simpul pada sketsa, dalam meter. Titik (0,0) adalah pojok kiri atas sketsa, `y` bertambah ke bawah. Setiap lantai memakai sistem koordinat sendiri.
- Koordinat dipakai untuk menggambar peta. Jarak rute tetap diambil dari kolom `jarak_m`, bukan dihitung dari koordinat.
- Ukur `jarak_m` dengan roll meter. Alternatif: kalibrasi langkah kaki (jalan 10 m, hitung langkah, bagi), lalu catat bahwa jarak adalah estimasi.

## 5. Daftar periksa per lantai
- [ ] Semua ruangan penting sudah menjadi simpul
- [ ] Semua belokan dan pertigaan sudah menjadi simpul
- [ ] Setiap simpul tersambung ke minimal satu sisi
- [ ] Tangga dan ramp sudah dicatat beserta isian khususnya
- [ ] Foto titik penting sudah diambil (untuk laporan)
- [ ] `python denah_tools.py bangun` tidak menampilkan GALAT

## 6. Arti pesan dari script
- **GALAT:** data salah dan harus diperbaiki (ID ganda, simpul tidak ditemukan, jarak kosong, tipe sisi tidak cocok dengan lantainya).
- **PERINGATAN:** data boleh jalan tetapi sebaiknya dilengkapi atau diperiksa (simpul terputus, jumlah anak tangga kosong).
- **Tidak terjangkau Kursi Roda:** daftar ruangan yang tidak bisa dicapai tanpa tangga. Ini cikal bakal fitur audit aksesibilitas, jadi tidak perlu dianggap kesalahan.

## 7. Urutan pengerjaan yang disarankan
1. K10 lantai 1, lalu K10 lantai 2 (target sekitar 30 simpul). Lantai 3 cukup satu simpul `ruang_terbatas`.
2. Jalur luar ke K02 (satu sisi, 40 m).
3. K02 lantai 1 dan 2, hanya jika jadwal masih aman.
