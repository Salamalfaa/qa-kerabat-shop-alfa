# QA Toko Kerabat

Workspace QA khusus aplikasi Laravel **Toko Kerabat**. Urutan kerja mengikuti dua
referensi skill di folder ini: discovery berbasis bukti, penetapan scope dan risiko,
pengujian, pencatatan hasil, lalu laporan. Source code dan route menjelaskan perilaku
yang direncanakan; hanya eksekusi nyata yang boleh diberi status PASS atau FAIL.

## Status baseline (8 Desember 2026)

- Laravel: 13.33.0; PHP: 8.5.10.
- `php artisan route:list`: 71 route aplikasi.
- `php artisan test --compact`: 151 test dan 967 assertion lulus.
- Bukti JUnit disimpan di `results/phpunit-junit.xml`, dibuat dengan
  `vendor/bin/phpunit --log-junit=QA/results/phpunit-junit.xml` dari root proyek.
- Playwright desktop Chromium (1366x768): **9 PASS, 0 FAIL, 2 BLOCKED** dari 11 test;
  TC009/TC010 membutuhkan akun customer/admin QA lokal yang belum tersedia.
- Screenshot browser aktual: 9 file di `screenshots/`; log mencatat 0 console error dan
  0 failed request pada test yang dijalankan.
- Temuan visual `APP-BUG-01` (Low) telah diperbaiki dan diverifikasi ulang melalui
  assertion TC004. Toast tidak lagi terlihat menutupi CTA selama drawer keranjang terbuka;
  screenshot sebelum/sesudah dan statusnya tercatat di `bugs/bugs.json`.
- Browser smoke test sudah berjalan; crawler discovery terpisah, role terautentikasi,
  transaksi tulis, mobile, mailer/audio, dan accessibility belum diverifikasi.

Rincian, bukti sebelum/sesudah, serta batasan tercatat di
[`discovery/documents/QA_Handover.md`](discovery/documents/QA_Handover.md) dan
[`reports/Laporan_QA_Toko_Kerabat.docx`](reports/Laporan_QA_Toko_Kerabat.docx).

## Menyiapkan pengujian browser

1. Pastikan aplikasi memakai database **khusus pengujian lokal**, bukan produksi.
2. Dari root proyek, jalankan `jalankan-tokokerabat.bat`. Dashboard menampilkan versi
   Laravel/PHP dan konfigurasi runtime; pilih menu 1 untuk membuka `php artisan serve`
   beserta log-nya dan Mailpit di tab terminal terpisah. Aplikasi tersedia di
   `http://localhost:8000/`, Mailpit UI di `http://127.0.0.1:8025/`.
3. Dari folder `QA`, salin `.env.example` menjadi `.env`; isi hanya URL dan akun
   pengujian yang sah. Jangan memasukkan kredensial ke source code atau laporan.
4. Instal dependensi yang sudah dideklarasikan dan browser: `npm run setup`.
5. Validasi akses dengan `npm run test:env`, lalu jalankan `npm test`.
6. Periksa `results/test-results.json`, bukti screenshot, log, dan status akhir; jangan
   mengubah expected result agar run terlihat lulus.

Test browser yang disediakan dibatasi pada halaman publik, atribut formulir, redirect
guest, dan perubahan keranjang sisi-klien. Test tidak mengirim reservasi/pesanan,
mengubah status, atau menghapus data. Pengujian transaksi tulis hanya boleh dilakukan
pada database khusus QA setelah ada persetujuan.

## Isi workspace

- `discovery/data/`: peta source code dan route dengan status bukti yang eksplisit.
- `discovery/documents/`: handover, modul, dan temuan dokumentasi.
- `tests/`: smoke test Playwright read-only.
- `lib/`, `scripts/`: fixture, crawler read-only, serta generator laporan.
- `bugs/bugs.json`: daftar temuan terkonfirmasi; tidak menyamakan belum diuji dengan
  tidak ada bug.
- `reports/`: laporan QA DOCX yang dibuat memakai template proyek.
- `latihan/`: demo SIAKAD lama yang dipertahankan sebagai sandbox terpisah; bukan bagian
  dari aplikasi atau cakupan Toko Kerabat dan tidak dijalankan pada target port 8000.

Jalankan `python scripts/build_report.py` dari folder `QA` untuk membangun ulang laporan.
Daftar isi dan daftar tabel/gambar menggunakan field Word; perbarui field saat dokumen
dibuka agar nomor halaman dan entri selalu sesuai.

Untuk memperbarui bukti JUnit, jalankan `vendor/bin/phpunit --log-junit=QA/results/phpunit-junit.xml`
dari root proyek, lalu bangun ulang laporan.
