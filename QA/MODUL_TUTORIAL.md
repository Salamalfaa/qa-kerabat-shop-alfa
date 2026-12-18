# Modul QA Aplikasi Toko Kerabat

## 1. Tujuan dan acuan

Modul ini menuntun QA engineer memetakan aplikasi Laravel Toko Kerabat, menyiapkan
pengujian yang aman, memeriksa bukti, dan memperbarui laporan. Terapkan prinsip dari
`skill-application-discovery-qa-documentation.md` dan `skill-QA Engineer.md`:

1. Pahami aplikasi aktual sebelum mendokumentasikan.
2. Telusuri requirement, feature, route, test, hasil, dan bukti.
3. Pisahkan fakta source code, observasi browser, hasil test, asumsi, dan kebutuhan
   klarifikasi.
4. Jangan membuat screenshot, hasil PASS/FAIL, bug, atau kutipan yang tidak nyata.
5. Prioritaskan resiko bisnis dan data; fitur tulis perlu environment terisolasi.

## 2. Baseline aplikasi yang telah diperiksa

| Aspek | Temuan |
|---|---|
| Jenis | Aplikasi operasional restoran/toko makanan: storefront, reservasi, pesanan, tenaga kerja dan laporan |
| Backend | Laravel 13.33.0, PHP 8.5.10, Blade, MySQL sebagai koneksi default konfigurasi lokal |
| Route | 71 route terdaftar dari `php artisan route:list` |
| Role | Pengunjung, customer, operator, owner, admin |
| Pengujian Laravel | 151 test / 967 assertion lulus pada run lokal 8 Desember 2026; PHPUnit menggunakan SQLite in-memory |
| Browser | Desktop Chromium 1366x768: 9 PASS, 0 FAIL, 2 BLOCKED dari 11 test; akun customer/admin QA belum tersedia |
| Screenshot browser | 9 screenshot aktual di `screenshots/`, dipetakan ke test case dan tercantum pada laporan |
| Temuan visual | APP-BUG-01 Low ditemukan pada baseline, diperbaiki, lalu diverifikasi ulang oleh assertion TC004 |
| Discovery crawler | Belum dijalankan; ini terpisah dari smoke test browser |

Hasil terbaru, bukti sebelum/sesudah, dan batas akses fitur dijabarkan pada `discovery/documents/QA_Handover.md` serta laporan DOCX.

## 3. Alur discovery (PHASE 0-7)

### 3.1 Kenali struktur

Periksa `routes/web.php`, controller, Blade, model, migration, seeder, konfigurasi, dan
test Laravel. Gunakan `php artisan route:list --except-vendor` untuk mengonfirmasi
route. Jangan menyimpulkan halaman pernah tampil di browser hanya dari route atau view.

Kelompok fitur proyek:

1. Storefront, katalog menu, reservasi dan checkout publik.
2. Login, pendaftaran, pemulihan kata sandi dan halaman pesanan customer.
3. Dashboard, manajemen reservasi/pesanan/menu.
4. Inventori, mutasi stok, pengeluaran dan laporan.
5. Akun, role, riwayat kepegawaian, absensi dan sanksi.
6. Pengumuman suara dan profil.

### 3.2 Tandai status bukti

- **Code-inspected:** didukung route/controller/view/model atau test source.
- **Tested (Laravel):** teruji di suite PHPUnit pada lingkungan test.
- **Browser-observed:** halaman benar-benar dibuka melalui browser dengan bukti file.
- **Needs confirmation:** kebutuhan bisnis atau perilaku belum terdefinisi/terverifikasi.
- **Blocked / Not tested:** belum dapat dijalankan karena prasyarat tidak tersedia.

Status yang berbeda tidak boleh dilebur menjadi “Verified”. Pertahankan evidence
reference hanya jika file benar-benar ada.

## 4. Persiapan environment browser

1. Gunakan database lokal khusus QA. **Jangan arahkan Playwright ke database live.**
2. Dari root proyek, jalankan `jalankan-tokokerabat.bat`. Dashboard menampilkan versi
   Laravel/PHP dan konfigurasi runtime; pilih menu 1 untuk membuka `php artisan serve`
   beserta log-nya dan Mailpit di tab terminal terpisah. Aplikasi tersedia di
   `http://localhost:8000/`, Mailpit UI di `http://127.0.0.1:8025/`.
3. Di `QA/`, salin `.env.example` menjadi `.env`; isi `BASE_URL` dan akun uji yang sah.
   Nilai contoh sengaja kosong. Jangan menyalin password asli ke laporan.
4. Siapkan dependency QA: `npm run setup`.
5. Pastikan target dan environment benar, lalu jalankan `npm run test:env`.
6. Baca data `results/`, tangkapan layar, dan log sebelum memberi status.

Test browser yang ada memeriksa halaman publik, atribut formulir, redirect guest dan
keranjang sisi-klien. Tidak ada submit reservasi/pesanan/registrasi atau perubahan data.
TC009 dan TC010 memerlukan akun customer/admin QA lokal. Perjalanan role, transaksi,
email, audio dan responsive mobile belum mendapat sign-off.

## 5. Rencana test yang disarankan

| ID | Skenario | Layer dan batas |
|---|---|---|
| TC000 | Akses target dan identitas halaman | Browser read-only |
| TC001-TC004 | Menu, filter kategori, batas form reservasi, tas pesanan | Browser read-only |
| TC005-TC007 | Form login, registrasi, lupa kata sandi | Browser read-only; tidak mengirim data |
| TC008 | Guest diarahkan ke autentikasi saat membuka ruang kerja | Browser read-only |
| TC009 | Customer ditolak dari halaman khusus admin | Perlu akun customer QA |
| TC010 | Admin membuka halaman kerja yang diizinkan | Perlu akun admin QA; GET-only |
| Laravel Feature suite | Validasi, akses, penyimpanan dan workflow sesuai file `tests/Feature/` | PHPUnit SQLite in-memory |

Daftar tersebut adalah kandidat test, bukan hasil eksekusi. Boundary hanya diambil
dari rule yang ditemukan pada kode. Jangan mengklaim coverage persentase tanpa
denominator yang terdefinisi dan hasil yang tercatat.

## 6. Aturan bisnis penting yang ditemukan

- Reservasi: tanggal hari ini atau sesudahnya; 1-99 orang; nama dan telepon wajib.
- Order: 1-20 item dengan menu tersedia; tiap quantity 1-50; kode dan total dihitung
  pada backend. Tidak ditemukan route payment.
- Password registrasi/reset: minimal 10 karakter serta mengandung huruf dan angka.
- Pengguna baru customer dapat mendaftar; pembuatan operator/owner/admin dilakukan admin.
- Customer/operator/owner meminta pemulihan dan perlu approval admin; admin memakai jalur
  reset token tersendiri. Email delivery tidak dinyatakan berhasil tanpa mailer aktif.
- Minimal satu admin aktif dipertahankan; operator dinonaktifkan melalui alur
  kepegawaian dengan catatan.
- Reservasi/pesanan memiliki status `menunggu`, `diproses`, `selesai`, `dibatalkan`.
  Perubahan status pesanan selesai dibatasi untuk admin.

Temuan ini berasal dari source code; pemilik produk tetap perlu mengesahkan aturan yang
merupakan keputusan bisnis.

## 7. Menjalankan dan menyimpan hasil

```powershell
# Dari root aplikasi
php artisan test --compact

# Dari QA/
npm run test:env
npm test
python scripts/build_report.py
```

Jangan mulai Playwright sebelum mengonfirmasi `TEST_ENV` dan target. `global-setup.js`
memindahkan artefak run sebelumnya ke `archive/`; inspeksi folder tersebut sebelum
menjalankan ulang. File `auth/*.json`, `.env`, screenshot sensitif, dan log kredensial
tidak boleh masuk commit atau laporan.

## 8. Memahami laporan

Laporan saat ini mencatat angka PHPUnit yang benar-benar dijalankan, tetapi secara
terpisah menandai browser/discovery screenshot sebagai belum dilakukan. Angka pass
PHPUnit tidak berarti semua role, UI, integrasi email, audio, ekspor, atau environment
produksi telah diverifikasi.

DOCX dibuat dari `Template_Laporan_Dokumentasi_Aplikasi_Laravel_REV.docx`. Gunakan
Navigation Pane melalui Heading 1/2, dan perbarui field Daftar Isi/Daftar Tabel/Daftar
Gambar di Microsoft Word atau LibreOffice agar nomor halaman akurat.

## 9. Keterbatasan yang harus ditutup sebelum sign-off

- Jalankan Playwright pada environment khusus QA dengan akun customer dan admin yang
  valid; simpan hasil JSON dan bukti screenshot aktual.
- Uji operasi tulis dengan seed data dan reset yang disetujui; hindari data produksi.
- Verifikasi ekspor CSV, mailer/approval reset, unggah foto, serta alur perekaman suara
  sesuai ketersediaan layanan dan perangkat.
- Minta pemilik produk mengonfirmasi requirement yang belum tertulis sebelum menjadikan
  expected behavior sebagai acceptance criteria.
- Jika ada perubahan aplikasi setelah baseline, ulangi test relevan dan perbarui laporan.
