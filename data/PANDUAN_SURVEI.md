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

## 4. Cara menentukan koordinat dan jarak
Hasil ukur roll meter hanya memberi SATU angka: panjang sepanjang satu lintasan. Koordinat `x_m` dan `y_m` adalah DUA angka yang diperoleh dengan menjumlahkan panjang-panjang itu menurut arahnya. Lintasan ke kiri atau kanan hanya mengubah `x`, lintasan ke atas atau bawah hanya mengubah `y`.

**Metode berantai (disarankan):**
1. Gambar sketsa kasar di kertas kotak-kotak, satu lembar per gedung per lantai. Tentukan satu arah sebagai "atas" pada sketsa (misalnya arah depan gedung) dan pakai konsisten di semua lantai.
2. Beri titik awal (biasanya pintu masuk) koordinat (0, 0).
3. Jalan dari titik awal menyusuri tiap lorong. Ukur panjangnya, lalu hitung koordinat titik berikutnya:

| Arah di sketsa | Rumus |
|---|---|
| ke kanan | x baru = x lama + panjang |
| ke kiri | x baru = x lama - panjang |
| ke bawah | y baru = y lama + panjang |
| ke atas | y baru = y lama - panjang |

4. Panjang yang sama dicatat juga sebagai `jarak_m` pada sisi yang bersangkutan.
5. Jika ada koordinat negatif, tidak masalah (peta pada aplikasi nanti dibuat menyesuaikan posisi otomatis). Kalau ingin semuanya positif, tambahkan angka yang sama ke seluruh titik pada lantai itu.

**Contoh:** pintu masuk (0, 0). Ramp ke kanan 6 m: lobi (6, 0). Dari lobi lorong ke kanan 6 m: kaki tangga (12, 0), lalu ke kanan 6 m lagi: ruang 102 (18, 0). Dari lobi lorong ke atas 8 m: ruang 101 (6, -8).

**Lorong yang miring atau berbelok tidak tegak lurus:** ukur panjang jalurnya untuk `jarak_m`, lalu perkirakan selisih kanan-kiri dan atas-bawah untuk koordinat. Koordinat hanya dipakai menggambar peta, jadi cukup perkiraan. Yang harus akurat adalah `jarak_m`.

**Antar lantai:** salin koordinat kaki tangga lantai 1 sebagai koordinat puncak tangga di lantai 2, lalu lanjutkan pengukuran dari sana. Dengan begitu kedua lantai selaras. Jarak sisi tangga adalah panjang tempuh tangga itu, bukan selisih koordinat.

**Jika punya denah resmi bergambar:** ukur posisi titik pada gambar dengan penggaris, lalu ubah ke meter memakai skala denah.

**Cara mengukur `jarak_m`:** ukur dari titik tengah ke titik tengah (misalnya tengah pintu ruangan ke titik belokan) mengikuti jalur yang benar-benar dilewati orang. Alternatif tanpa roll meter: kalibrasi langkah kaki (jalan 10 m, hitung langkah, bagi), lalu catat bahwa jarak adalah estimasi.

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
