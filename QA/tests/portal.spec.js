const { test, expect } = require('../lib/fixtures');
const { credentials, env } = require('../lib/env');

const hasCredentials = (role) => Boolean(env(`${role}_USER`) && env(`${role}_PASS`));

async function loginAs(page, role) {
  const account = credentials(role);
  await page.goto('/masuk');
  await page.locator('input[name="email"]').fill(account.user);
  await page.locator('input[name="password"]').fill(account.pass);
  await page.locator('form[action$="/masuk"] button[type="submit"]').click();
}

test('TC008 Pengunjung diarahkan ke login saat membuka ruang kerja', async ({ page, tc, evidence }) => {
  tc({
    module: 'M05',
    feature: 'F07',
    featureName: 'AKSES_RUANG_KERJA',
    requirement: 'REQ-07',
    role: 'PUBLIC',
    type: 'Authorization',
    priority: 'Critical',
    expected: 'Pengunjung tanpa sesi tidak dapat melihat ruang kerja dan diarahkan ke login.',
  });

  await page.goto('/ruang-kerja');
  await evidence.snap('Akses workspace sebagai guest');

  await expect(page).toHaveURL(/\/masuk(?:\?|$)/);
});

test('TC009 Customer ditolak dari halaman manajemen akun', async ({ page, tc, evidence }) => {
  tc({
    module: 'M09',
    feature: 'F12',
    featureName: 'AKSES_MANAJEMEN_AKUN',
    requirement: 'REQ-08',
    role: 'CUSTOMER',
    type: 'Authorization',
    priority: 'Critical',
    expected: 'Customer yang sudah login menerima penolakan akses pada route admin-only.',
  });
  test.skip(!hasCredentials('CUSTOMER'), 'BLOCKED: kredensial customer QA belum diisi di .env lokal.');

  await loginAs(page, 'CUSTOMER');
  await expect(page).toHaveURL(/\/akun\/pesanan/);

  const response = await page.goto('/ruang-kerja/akun');
  await evidence.snap('Customer mencoba membuka manajemen akun');

  expect(response, 'Route admin tidak mengembalikan respons').not.toBeNull();
  expect(response.status(), 'Route manajemen akun harus menolak customer').toBe(403);
});

test('TC010 Admin dapat membaca halaman ruang kerja tanpa mengubah data', async ({ page, tc, evidence }) => {
  tc({
    module: 'M05',
    feature: 'F07',
    featureName: 'HALAMAN_RUANG_KERJA',
    requirement: 'REQ-09',
    role: 'ADMIN',
    type: 'ReadOnly',
    priority: 'High',
    expected: 'Route GET ruang kerja yang diizinkan untuk admin merespons HTTP 200.',
  });
  test.skip(!hasCredentials('ADMIN'), 'BLOCKED: kredensial admin QA belum diisi di .env lokal.');

  await loginAs(page, 'ADMIN');
  await expect(page).toHaveURL(/\/ruang-kerja/);

  const routes = [
    '/ruang-kerja',
    '/ruang-kerja/reservasi',
    '/ruang-kerja/pesanan',
    '/ruang-kerja/menu',
    '/ruang-kerja/bahan-baku',
    '/ruang-kerja/akun',
    '/ruang-kerja/absensi',
    '/ruang-kerja/laporan',
    '/ruang-kerja/laporan/debit-kredit',
    '/ruang-kerja/pengumuman-suara',
    '/profil',
  ];

  for (const route of routes) {
    const response = await page.goto(route);
    expect(response, `Route ${route} tidak mengembalikan respons`).not.toBeNull();
    expect(response.status(), `Route ${route} gagal dimuat`).toBe(200);
    await evidence.snap(`GET ${route}`);
  }
});
