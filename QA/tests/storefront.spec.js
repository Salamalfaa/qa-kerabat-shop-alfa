const { test, expect } = require('../lib/fixtures');

test('TC001 Beranda menampilkan katalog menu atau empty state yang ditentukan', async ({ page, tc, evidence }) => {
  tc({
    module: 'M01',
    feature: 'F01',
    featureName: 'LIHAT_MENU',
    requirement: 'REQ-01',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'High',
    expected: 'Bagian menu memuat kartu menu atau pesan katalog kosong.',
  });

  await page.goto('/');
  await expect(page.locator('#menuGrid')).toBeVisible();
  await page.locator('#menu').scrollIntoViewIfNeeded();
  const menuCards = page.locator('.menu-card');
  const emptyState = page.locator('.empty-menu');
  await evidence.snap('Bagian katalog menu');
  expect((await menuCards.count()) + (await emptyState.count())).toBeGreaterThan(0);

  if (await menuCards.count()) {
    await expect(menuCards.first().locator('.menu-photo')).toHaveAttribute('alt', /.+/);
    await expect(menuCards.first().locator('.menu-price')).toBeVisible();
  }
});

test('TC002 Filter kategori hanya menampilkan kartu pada kategori terpilih', async ({ page, tc, evidence }) => {
  tc({
    module: 'M01',
    feature: 'F01',
    featureName: 'FILTER_MENU',
    requirement: 'REQ-01',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'Medium',
    expected: 'Kartu menu yang terlihat sesuai kategori aktif.',
  });

  await page.goto('/');
  const categoryButtons = page.locator('#categoryFilters [data-filter]:not([data-filter="all"])');
  const categoryCount = await categoryButtons.count();
  test.skip(categoryCount === 0, 'BLOCKED: katalog tidak memiliki kategori untuk memfilter.');

  const selectedCategory = await categoryButtons.first().getAttribute('data-filter');
  await categoryButtons.first().click();
  await evidence.snap('Menu setelah filter kategori');

  await expect(categoryButtons.first()).toHaveAttribute('aria-pressed', 'true');
  const visibleCategories = await page.locator('.menu-card:not([hidden])').evaluateAll((cards) =>
    cards.map((card) => card.getAttribute('data-category')),
  );
  expect(visibleCategories.length).toBeGreaterThan(0);
  expect(visibleCategories.every((category) => category === selectedCategory)).toBe(true);
});

test('TC003 Form reservasi menampilkan batas input yang sesuai aturan', async ({ page, tc, evidence }) => {
  tc({
    module: 'M02',
    feature: 'F02',
    featureName: 'RESERVASI',
    requirement: 'REQ-02',
    role: 'PUBLIC',
    type: 'Boundary',
    priority: 'High',
    expected: 'Tanggal minimum adalah hari ini; jumlah orang dibatasi 1 sampai 99.',
  });

  await page.goto('/');
  const form = page.locator('form[action$="/reservasi"]');
  const date = form.locator('input[name="tanggal_reservasi"]');
  const guestCount = form.locator('input[name="jumlah_orang"]');
  await date.scrollIntoViewIfNeeded();
  await evidence.snap('Batas field formulir reservasi');

  await expect(form).toHaveAttribute('method', 'post');
  await expect(date).toHaveAttribute('min', /^\d{4}-\d{2}-\d{2}$/);
  await expect(guestCount).toHaveAttribute('min', '1');
  await expect(guestCount).toHaveAttribute('max', '99');
});

test('TC004 Tas pesanan menghitung satu menu yang dipilih tanpa mengirim transaksi', async ({ page, tc, evidence }) => {
  tc({
    module: 'M03',
    feature: 'F03',
    featureName: 'TAS_PESANAN',
    requirement: 'REQ-03',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'High',
    expected: 'Jumlah item di tas bertambah dan drawer dapat dibuka; checkout tidak dikirim.',
  });

  await page.goto('/');
  const addButton = page.locator('[data-add-to-cart]').first();
  test.skip((await page.locator('[data-add-to-cart]').count()) === 0, 'BLOCKED: tidak ada menu tersedia untuk ditambahkan.');

  await addButton.click();
  await expect(page.locator('#siteToast')).toHaveCSS('opacity', '1');
  await page.locator('#openCart').click();
  await evidence.snap('Tas pesanan setelah menambahkan menu');

  await expect(page.locator('#cartCount')).toHaveText('1');
  await expect(page.locator('#cartDrawer')).toHaveAttribute('aria-hidden', 'false');
  await expect(page.locator('#siteToast')).toHaveCSS('opacity', '0');
});
