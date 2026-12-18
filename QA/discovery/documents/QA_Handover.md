# QA Handover — Toko Kerabat

**Baseline diperiksa:** 8 Desember 2026  
**Project root:** Laravel application, PHP 8.5.10, Laravel Framework 13.33.0  
**Discovery method:** inspeksi source dan route, ditambah smoke test Chromium desktop  
**Status browser retest:** 9 PASS, 0 FAIL, 2 BLOCKED dari 11 test pada `127.0.0.1:8000`  
**Baseline automated backend:** 151 test / 967 assertion lulus di PHPUnit dengan SQLite in-memory  
**Black Box pass rate:** 9/(9+0) = 100%; execution coverage 9/11 = 81,82%; 2/11 = 18,18% BLOCKED  
**White Box-oriented PHPUnit pass rate:** 151/151 = 100%; statement/branch/path coverage belum diukur  

> Handover ini mendeskripsikan implementasi yang ditemukan pada source code. Route/view
> yang ada tidak membuktikan bahwa semua halaman/role berhasil digunakan. Screenshot
> smoke test publik tersedia; perjalanan akun terautentikasi, transaksi, dan seluruh
> cakupan UI belum diverifikasi.

## 1. Sumber dan tingkat bukti

| Label | Arti |
|---|---|
| Code-inspected | Didukung file route/controller/view/model/migration yang disebutkan |
| Laravel-tested | Terwakili suite PHPUnit yang dijalankan pada environment `testing` |
| Browser-observed | Hanya jika halaman benar-benar dibuka dan bukti screenshot tersedia |
| Needs confirmation | Aturan bisnis atau hasil eksternal belum dapat dipastikan dari kode |
| Blocked / Not tested | Belum dieksekusi karena prasyarat tidak tersedia |

Browser-observed terbatas pada storefront, filter menu, batas field reservasi, tas
sisi-klien, form autentikasi/pemulihan, dan redirect guest. Data `discovery-admin.json`
dan `discovery-customer.json` yang lama menyebut screenshot yang tidak ada serta memakai
label “Verified”; klaim itu telah dicabut. Screenshot baru dipetakan ke test case. Pemetaan terkini ada di
`../data/discovery-summary.json`.

## 2. Profil dan alur aplikasi

Toko Kerabat merupakan aplikasi web operasional usaha makanan dengan storefront publik,
reservasi meja, pemesanan menu tanpa payment gateway pada route yang ditemukan, ruang
kerja operasional, pengelolaan pegawai, inventori, laporan, dan pengumuman suara.

Alur utama yang tampak pada implementasi:

1. Pengunjung melihat menu di `/`, dapat mengajukan reservasi dan checkout sebagai guest.
2. Registrasi membuat akun customer; login customer menuju `/akun/pesanan`.
3. Operator/admin mengelola reservasi, pesanan, katalog menu, serta pengumuman suara.
4. Owner/admin membaca laporan dan inventori; tindakan tulis inventori serta pengeluaran
   dibatasi lebih lanjut sesuai role route.
5. Admin mengelola akun, persetujuan pemulihan kata sandi, catatan kepegawaian, absensi,
   dan sanksi; profil tersedia bagi semua role yang sudah login.

Order publik tidak sama dengan payment: belum ditemukan route pembayaran eksternal.

## 3. Role dan batas akses dari middleware route

| Role | Akses yang teridentifikasi |
|---|---|
| Pengunjung/guest | Storefront, submit reservasi/pesanan, autentikasi dan pemulihan |
| Customer | Fitur publik, riwayat pesanan, profil; bukan ruang kerja admin |
| Operator | Dashboard; reservasi dan pesanan; menu; indeks absensi untuk catatan sendiri; pengumuman suara; profil |
| Owner | Dashboard; laporan dan inventori (lihat); indeks absensi untuk catatan sendiri; profil |
| Admin | Seluruh halaman ruang kerja yang didefinisikan; aksi admin tambahan untuk akun, inventori, absensi, laporan/ekspor, reservasi/pesanan, suara; profil |

Peran route dan isi menu UI adalah dua lapisan berbeda. Akses langsung setiap role
belum diuji browser pada sesi ini. Pemetaan terperinci, termasuk perbedaan read/write,
tersimpan di `discovery-summary.json`.

## 4. Fitur dan kesiapan pengujian

| ID | Fitur / route utama | Aktor | Status |
|---|---|---|---|
| F01 | Lihat menu/filter kategori — `/` | Guest/customer | Browser-observed; TC001-TC002 PASS |
| F02 | Reservasi meja — `POST /reservasi` | Guest/customer | Laravel-tested; browser memeriksa atribut batas saja; POST tidak dikirim |
| F03 | Pesanan makanan — `POST /pesanan` | Guest/customer | Laravel-tested; keranjang sisi-klien diamati; checkout/POST tidak dikirim |
| F04 | Login, registrasi, logout — `/masuk`, `/daftar`, `/keluar` | Guest/user | Halaman GET login/registrasi diamati; submit dan sesi akun tidak diuji |
| F05 | Pemulihan dan reset password — `/lupa-kata-sandi`, `/reset-kata-sandi` | Customer/operator/owner/admin | Form GET diamati; approval/token/email belum diuji |
| F06 | Riwayat pesanan — `/akun/pesanan` | Customer | Code-inspected; browser belum diuji |
| F07 | Dashboard — `/ruang-kerja` | Operator/owner/admin | Redirect guest ke login PASS; dashboard terautentikasi belum diuji |
| F08 | Kelola reservasi — `/ruang-kerja/reservasi` | Operator/admin | Laravel-tested; browser belum diuji |
| F09 | Kelola pesanan, struk dan arsip — `/ruang-kerja/pesanan` | Operator/admin; ekspor admin | Laravel-tested; browser belum diuji |
| F10 | CRUD menu — `/ruang-kerja/menu` | Operator/admin | Laravel-tested; browser belum diuji; mutasi data |
| F11 | Inventori dan mutasi stok — `/ruang-kerja/bahan-baku` | Owner/admin; tulis admin | Laravel-tested; browser belum diuji |
| F12 | Akun, role, kepegawaian dan recovery — `/ruang-kerja/akun` | Admin | Laravel-tested; browser belum diuji; data sensitif |
| F13 | Absensi, rekap dan sanksi — `/ruang-kerja/absensi` | Admin/operator/owner (sesuai route/action) | Laravel-tested; browser belum diuji |
| F14 | Laporan, debit-kredit, pengeluaran — `/ruang-kerja/laporan` | Owner/admin | Laravel-tested; browser belum diuji |
| F15 | Pengumuman suara — `/ruang-kerja/pengumuman-suara` | Operator/admin | Laravel-tested; browser belum diuji; perangkat/audio belum dinilai |
| F16 | Profil dan password akun — `/profil` | Semua role terautentikasi | Laravel-tested; browser belum diuji |

“Laravel-tested” berarti terdapat pengujian backend pada suite PHP; itu tidak menjamin
semua cabang pada tabel atau tampilan browser lulus.

## 5. Business rules yang ditemukan pada kode

1. **Reservasi:** nama dan telepon wajib; tanggal `after_or_equal` hari ini menurut
   zona Asia/Jakarta; jumlah orang 1-99; waktu `H:i`; email opsional; catatan maksimal
   1.000 karakter.
2. **Pesanan:** minimal 1 dan maksimal 20 item; menu harus tersedia dan ID harus unik;
   quantity 1-50. Harga disalin dari data menu pada backend, total dihitung di transaksi.
3. **Akun customer:** email unik; password minimal 10 karakter serta mengandung huruf
   dan angka; login mensyaratkan akun aktif.
4. **Pemulihan password:** permintaan customer/operator/owner dibuat untuk pemeriksaan
   admin; admin dapat memakai alur reset token tersendiri. Status email bergantung
   konfigurasi mailer. Jangan menganggap email terkirim pada mailer `log`/`array`.
5. **Menu:** nama wajib; harga numeric >= 0; gambar harus URL valid; deskripsi maksimal
   2.000 karakter; data owner dibutuhkan saat membuat menu.
6. **Akun pegawai/admin:** setidaknya satu admin aktif dipertahankan; admin tidak dapat
   mengubah role atau menghapus akun sendiri; operator dengan riwayat kepegawaian/
   absensi/sanksi tidak dapat dihapus. Status operator melalui aksi dismiss/rehire.
7. **Absensi:** karyawan harus role operator; tanggal tidak boleh di masa depan; status
   hadir/sakit/izin/alpha/terlambat; jam terlambat wajib untuk status terlambat dan
   nilainya >0 sampai 24.
8. **Status:** reservasi dan pesanan menerima menunggu/diproses/selesai/dibatalkan.
   Pesanan berstatus selesai hanya dapat diubah oleh admin.
9. **Laporan:** periode report harian dibatasi 7/30/90 hari; ekspor memerlukan role
   sesuai route dan tanggal yang valid.

Kebijakan bisnis yang tidak eksplisit pada implementasi (contoh jam operasional,
kapasitas meja, harga minimum bisnis, dan apakah tamu perlu membuat akun) perlu
konfirmasi pemilik produk.

## 6. Risiko, prioritas, dan batasan

| Prioritas | Risiko / perhatian | Tindakan QA |
|---|---|---|
| Tinggi | Akses role dan perlindungan route | Uji tiap role langsung ke route pada environment QA |
| Tinggi | Checkout dan perubahan status menulis data | Jalankan hanya pada database QA dengan fixture/cleanup |
| Tinggi | Perubahan role/admin terakhir, reset password | Uji jalur negatif menggunakan akun dan data terisolasi |
| Sedang | Konsistensi laporan, CSV, dan nilai transaksi | Bandingkan sampel output dengan data sumber |
| Sedang | Mailer recovery/surat peringatan | Uji mailer fake/QA; jangan kirim email nyata tanpa persetujuan |
| Sedang | Upload profil dan audio | Uji batas/jenis file serta cleanup pada storage QA |
| Rendah | Toast penambahan menu sempat menutupi sebagian tombol checkout saat drawer aktif | APP-BUG-01; diperbaiki dan diverifikasi ulang melalui TC004; bukti pre-fix tetap di arsip |
| Belum dinilai | Accessibility, responsive lintas viewport, load, penetration | Tidak termasuk bukti sesi ini |

## 7. Hasil pengujian yang sah untuk baseline ini

- `php artisan test --compact`: **151 passed, 0 failed, 967 assertions**, exit code 0.
  Run ulang menggunakan SQLite `:memory:`, session dan cache array, mailer array.
- `php artisan route:list --except-vendor`: **71 route** berhasil dimuat.
- Browser smoke/Playwright: **9 passed, 0 failed, 2 blocked** (TC009 customer dan
  TC010 admin memerlukan akun QA lokal). Sembilan screenshot viewport aktual tersimpan
  di `QA/screenshots/`; test browser mencatat 0 console error dan 0 failed request.
- Baseline TC004 mengonfirmasi **APP-BUG-01 (Low)**: toast sukses sempat menutupi sebagian
  tombol checkout. Perbaikan CSS hanya menyembunyikan toast secara visual saat drawer
  keranjang terbuka; live region tetap tersedia. Assertion regresi TC004 lulus setelah
  perubahan, dan screenshot post-fix ada di `screenshots/TC004_PUBLIC_TAS_PESANAN_STEP01_PASS.png`.
- Screenshot terpilih tertanam dalam laporan DOCX. Bukti lengkap per test tersimpan
  pada `QA/results/evidence.jsonl`, `QA/results/logs.jsonl`, dan `QA/results/test-results.json`.
- Discovery crawler masih **NOT TESTED**. Role, transaksi tulis, responsivitas mobile,
  layanan email/audio dan accessibility juga belum diverifikasi.
- APP-BUG-01 berstatus **verified** di `bugs/bugs.json`. Screenshot pre-fix tersimpan
  pada `archive/2026-12-08T10-21-41/`; arsip sebelumnya yang memakai capture full-page
  tetap dipisahkan dari bukti viewport final.
- Cakupan lain belum diuji sehingga status ini bukan jaminan bebas bug.
- Klaim report terdahulu “20/20 PASS”, coverage 100%, dan screenshot P01-P20 tidak
  memiliki hasil/evidence yang cocok dan tidak digunakan sebagai hasil valid.

### 7.1 Persentase QA dan denominator

| Metrik | Perhitungan | Hasil | Makna dan batas |
|---|---:|---:|---|
| PHPUnit pass rate | 151 / (151 + 0) | **100%** | Rasio test backend yang lulus; tidak sama dengan code coverage. |
| PHPUnit execution | 151 / 151 | **100%** | Seluruh kasus dalam hasil JUnit tercatat dieksekusi; 967 assertion. |
| Black Box browser pass rate | 9 / (9 + 0) | **100%** | Hanya dari test browser yang dieksekusi; dua kasus blocked dikecualikan dari rumus pass rate. |
| Black Box browser execution | 9 / 11 | **81,82%** | Dua kasus belum berjalan karena kredensial customer/admin QA belum tersedia. |
| Black Box blocked | 2 / 11 | **18,18%** | TC009 dan TC010. |
| Feature coverage backend | 16 / 16 fitur F01–F16 diwakili test PHPUnit | **100%** | Minimal satu kelas test mewakili setiap fitur; bukan jaminan semua kombinasi skenario, role, dan UI. |
| Feature coverage browser | 6 / 16 fitur memiliki bukti run browser | **37,50%** | F01–F05 dan F07; beberapa hanya pemeriksaan form/halaman, bukan alur transaksi penuh. |
| Requirement annotation browser | 7 / 9 ID REQ browser dieksekusi | **77,78%** | REQ-08 dan REQ-09 terblokir; ID ini bukan dokumen SRS resmi yang disahkan. |
| Screenshot untuk kasus browser PASS | 9 / 9 | **100%** | Sembilan screenshot aktual tersedia; tidak mencakup dua kasus blocked. |
| Bug terverifikasi | 1 / 1 bug terdaftar | **100%** | APP-BUG-01 sudah diperbaiki dan diverifikasi ulang; satu temuan severity Low. |
| Console error / failed request | 0 / 0 | **0 tercatat** | Terbatas pada halaman dan sesi browser baseline. |
| Statement / branch / condition / path coverage | Tidak ada hasil instrumentation | **N/A** | PHPUnit pass rate tidak dapat dipakai sebagai pengganti code coverage. |
| Gabungan jumlah test lintas runner | 160 / 162 dieksekusi | **98,77%** | Angka informasional saja; PHPUnit dan Playwright menguji lapisan berbeda. |

Rumus pass rate yang dipakai adalah `PASS / (PASS + FAIL) × 100%`. BLOCKED,
NOT TESTED, dan NOT APPLICABLE tidak dihitung sebagai PASS. Tidak digunakan satu
“skor kualitas aplikasi” berbobot karena tidak ada bobot yang disepakati dan angka
gabungan antar-runner dapat menyesatkan.

### 7.2 Pengujian Black Box dan White Box

**Black Box** mengevaluasi perilaku aplikasi dari luar menggunakan input, output,
navigasi, dan tampilan. Baseline ini memakai Playwright/Chromium untuk storefront,
filter, atribut form, keranjang sisi-klien, form autentikasi/pemulihan, dan redirect
guest. Tidak ada submit transaksi atau login dengan akun QA pada sesi browser ini.

**White Box** memeriksa struktur serta logika internal. Baseline ini mencakup inspeksi
route/controller/middleware/model/migration dan test Laravel/PHPUnit pada validasi,
transaksi, hak akses, serta aturan bisnis. Ini adalah pengujian white-box-oriented;
line/branch/path instrumentation belum dijalankan, jadi tidak ada persentase code
coverage yang dapat dilaporkan.

Ringkasan feature-to-suite yang menjadi dasar cakupan backend:

| Fitur | Test backend yang mewakili |
|---|---|
| F01 | `StorefrontTest` |
| F02–F03 | `StorefrontTest`, `StorefrontControllerTest` |
| F04, F06, F07, F12 | `AccountAccessTest` |
| F05 | `PasswordRecoveryTest`, `UserProfileTest` |
| F08–F09 | `OrderManagementTest` |
| F10 | `MenuManagementTest` |
| F11 | `InventoryManagementTest` |
| F13 | `AttendanceManagementTest` |
| F14 | `DebitCreditReportTest` |
| F15 | `VoiceAnnouncementTest` |
| F16 | `UserProfileTest` |

Laporan dokumentasi lengkap berbasis template dan bukti yang sama tersedia dalam
[DOCX](../../reports/Laporan_QA_Toko_Kerabat.docx) dan [PDF](../../reports/Laporan_QA_Toko_Kerabat.pdf).

## 8. Syarat untuk melanjutkan

1. Siapkan server dan database terisolasi khusus QA.
2. Isi akun pengujian customer/admin secara lokal di `QA/.env`; jangan kirim kredensial.
3. Instal dependency/browser Playwright dari folder `QA/`.
4. Jalankan test read-only, simpan JSON/screenshot/log aktual, dan tinjau tiap temuan.
5. Uji operasi tulis hanya setelah persetujuan dan siapkan reset data.
6. Perbarui status fitur, bug, report, dan daftar field Word setelah hasil tersedia.
