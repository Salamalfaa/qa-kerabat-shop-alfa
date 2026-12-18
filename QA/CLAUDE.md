# Instruksi kerja AI untuk QA Toko Kerabat

Folder ini menguji aplikasi Laravel pada direktori induk. Ikuti alur discovery lalu
QA automation yang dijelaskan dalam kedua skill di `.claude/skills/`.

## Bukti dan status

- Baca `discovery/documents/QA_Handover.md` dan `discovery/data/discovery-summary.json`
  sebelum menyusun atau menjalankan test.
- `Code-inspected` berarti alur ditemukan pada route/controller/view/test PHP; status ini
  bukan observasi browser atau konfirmasi seluruh perilaku saat runtime.
- Gunakan PASS/FAIL hanya dari hasil eksekusi nyata. Gunakan BLOCKED/NOT TESTED jika
  server, akun, data, mailer, perangkat atau dependensi tidak tersedia.
- Screenshot hanya boleh disebut sebagai bukti jika file hasil eksekusi benar-benar ada.
- Jangan menampilkan, membaca ke output, atau memasukkan `.env`, cookie, token, dan
  `auth/*.json` ke laporan.

## Approval dan keselamatan data

- Default target adalah `http://127.0.0.1:8000` dan `TEST_ENV=local`; pastikan target
  benar-benar environment lokal khusus QA sebelum menjalankan test.
- Test browser di `tests/` bersifat read-only. Jangan menjalankan skenario tulis,
  penghapusan, email, atau pengumuman ke target selain database lokal terisolasi yang
  disetujui.
- Jika target ternyata production, berhenti pada pembacaan yang aman. Jangan melakukan
  submit form atau aksi yang mengubah state tanpa persetujuan eksplisit.
- Jangan melakukan brute-force, eksploitasi, stress/load test, atau transaksi eksternal.

## Perintah

| Tujuan | Perintah |
|---|---|
| Menjalankan test Laravel (isolasi SQLite di-memory pada konfigurasi PHPUnit) | `php artisan test --compact` dari root |
| Menyiapkan Playwright | `npm run setup` dari `QA/` |
| Validasi target browser | `npm run test:env` dari `QA/` |
| Menjalankan smoke test read-only | `npm test` dari `QA/` |
| Crawling halaman read-only | `npm run discover` dari `QA/` |
| Membuat ulang laporan berbasis template | `python scripts/build_report.py` dari `QA/` |

`global-setup.js` mengarsipkan bukti browser sebelumnya sebelum test run. Periksa
`results/`, `screenshots/`, dan `archive/` sebelum menjalankan ulang agar bukti lama
tidak dipindahkan tanpa disadari.

## Ruang lingkup aplikasi

Role aplikasi: pengunjung/pelanggan, operator, owner, dan admin. Pemetaan aktual
route-role dan fitur ada di file discovery. Jangan menyalin ID modul atau status lama
dari report terdahulu: katalog QA telah dinormalisasi dan klaim lama yang tidak punya
bukti telah ditandai sebagai temuan dokumentasi, bukan bug aplikasi.

Folder `latihan/` berisi demo SIAKAD terpisah. Jangan mencampurkan data, akun, hasil,
atau expected behavior demo tersebut dengan QA Toko Kerabat.
