# Panduan Survei dan Data Denah

Data yang dibuka aplikasi (`gedung.csv`, `simpul.csv`, `sisi.csv`, dan `denah.json` di folder `data/`) adalah gabungan survei
K10, K02, dan Area Luar. Sebagian angkanya masih ESTIMASI: daftar lengkapnya ada di `data/draf_gabungan/daftar_estimasi.csv`.
Gantilah angka itu dengan hasil ukur, baris demi baris, tanpa mengubah kode.

## 1. Alur kerja
1. Survei lantai demi lantai, isi `simpul.csv` dan `sisi.csv` (bisa dibuka di Excel atau Google Sheets, simpan tetap sebagai CSV UTF-8).
2. Jalankan `python denah_tools.py bangun` untuk menghasilkan `denah.json` sekaligus memeriksanya.
3. Perbaiki semua GALAT sampai muncul "data valid". Aplikasi nanti hanya membaca `denah.json`.

**Letak data.** Survei disimpan per gedung agar mudah dikerjakan terpisah, lalu digabung:

| Lokasi | Isi |
|---|---|
| `data/draf_k10/`, `data/draf_k02/` | `gedung.csv`, `simpul.csv`, `sisi.csv` hasil survei satu gedung |
| `data/draf_luar/` | Titik Area Luar bersama |
| `data/penghubung.csv` | Sisi antar gedung (`jalur_luar`), kolomnya sama dengan `sisi.csv` |
| `data/draf_gabungan/` | Hasil `gabung_denah.py`, termasuk `daftar_estimasi.csv` |
| `data/` (`gedung.csv`, `simpul.csv`, `sisi.csv`, `denah.json`) | Salinan hasil gabungan yang dibuka `python main.py` |

**Memperbarui data utama** setelah mengubah CSV per gedung (jalankan dari folder proyek):
1. `python data/denah_tools.py bangun data/draf_k10` dan `python data/denah_tools.py bangun data/draf_k02` untuk memeriksa tiap gedung.
2. `python data/gabung_denah.py` untuk menggabungkan dan memeriksa hasilnya di `data/draf_gabungan`.
3. Salin `gedung.csv`, `simpul.csv`, dan `sisi.csv` dari `data/draf_gabungan` ke `data/` (timpa). Jangan ikut menyalin `daftar_estimasi.csv`.
4. `python data/denah_tools.py bangun` untuk membuat `data/denah.json` dari berkas yang baru disalin.

## 2. Konvensi ID simpul
Format: `GEDUNG-LANTAI-KODE`, huruf besar, tanpa spasi. Contoh: `K10-1-R01`, `K10-1-PMU`, `K02-1-AL`, `LUAR-1-HUB`.

| Tipe simpul | Dipakai untuk | Kode saran |
|---|---|---|
| `ruangan` | Ruang kelas, lab, kantor | R01, LAB1 |
| `persimpangan` | Belokan, pertigaan, lobi, kaki dan puncak tangga | J01, LB, TG |
| `titik_pintu` | Titik kecil di lorong tepat di depan pintu ruangan, atau awal dan ujung selasar. Hanya penghubung: tidak diberi label dan tidak bisa diklik di peta | D01, B1 |
| `pintu_masuk` | Pintu masuk gedung yang punya ramp | PMU, PG |
| `pintu_tanpa_ramp` | Pintu masuk tanpa ramp (misalnya dicapai lewat tangga kecil), sehingga tidak bisa dipakai profil Kursi Roda | PMS |
| `area_terbuka` | Titik di area luar: Area Luar bersama, dan titik tepat sebelum ramp (Area Luar K10, Area Luar K02) | HUB, AL |
| `ruang_terbatas` | Area yang tidak boleh diakses (lantai 3 K10) | AREA |

Letakkan simpul pada setiap ruangan penting dan setiap belokan lorong. Lorong lurus panjang tidak perlu dipecah.

## 3. Tipe sisi (penghubung)
Sisi bersifat dua arah, jadi setiap pasangan simpul cukup ditulis satu baris.

| Tipe | Menghubungkan | Isian khusus |
|---|---|---|
| `lorong` | Dua simpul di gedung dan lantai yang sama | |
| `selasar` | Dua simpul di gedung dan lantai yang sama; selasar atau teras beratap yang datar. Sifatnya sama dengan lorong, digambar garis titik-titik | |
| `ramp` | Dua simpul di gedung dan lantai yang sama | `kemiringan` (persen) |
| `tangga` | Dua simpul di lantai berbeda, gedung yang sama | `jumlah_anak_tangga` |
| `jalur_luar` | Dua simpul di gedung berbeda, mis. Area Luar ke Area Luar K10 atau K02 | Saat ini diestimasi 20 m untuk masing-masing |

Kolom `hambatan` diisi catatan singkat jika ada (pintu sempit, lantai licin, dan sebagainya).

**Ruangan dan lorong.** Pintu ruangan langsung membuka ke lorong utama, tidak ada lorong tersendiri di antaranya. Hubungkan
`titik_pintu` ke `ruangan` dengan sisi `lorong` yang pendek (saat ini 0,5 m, ESTIMASI jarak masuk pintu). Letakkan ruangan di
sisi lorong, sekitar 1 m dari sumbu lorong. Penghubung ini dihitung dalam rute tetapi tidak digambar sebagai garis di peta.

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
- **Tidak terjangkau Kursi Roda:** daftar ruangan yang tidak bisa dicapai tanpa tangga. Ini hanya informasi, bukan kesalahan data.

## 7. Status survei dan sisa pekerjaan
Sudah ada di data: K10 lantai 1 dan 2 (lantai 3 berupa area terbatas), K02 lantai 1 dan 2, Area Luar, dan jalur luar ke
kedua gedung. Yang tersisa:
1. Mengganti angka ESTIMASI dengan hasil ukur (lihat `data/draf_gabungan/daftar_estimasi.csv`): jarak masuk pintu, panjang
   tangga dan ramp, kemiringan, jumlah anak tangga, panjang selasar, dan jalur luar 20 m.
2. Memodelkan tangga kecil di Pintu Selatan K10 lantai 1 dan ramp kecil di Pintu Barat K02 lantai 1 (ditandai BELUM DIMODELKAN
   pada kolom `catatan`).
