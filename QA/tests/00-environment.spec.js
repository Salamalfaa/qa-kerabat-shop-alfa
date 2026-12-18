const { test, expect } = require('../lib/fixtures');

test('TC000 Target lokal menyajikan beranda Toko Kerabat', async ({ page, tc, evidence }) => {
  tc({
    module: 'M00',
    feature: 'F00',
    featureName: 'ENVIRONMENT',
    requirement: 'REQ-00',
    role: 'PUBLIC',
    type: 'Environment',
    priority: 'Critical',
    objective: 'Memastikan target browser yang dikonfigurasi adalah storefront Toko Kerabat.',
    expected: 'Respons HTTP berhasil dan identitas beranda Toko Kerabat terlihat.',
  });

  const response = await page.goto('/');
  await evidence.snap('Beranda target');

  expect(response, 'Target tidak mengembalikan respons HTTP').not.toBeNull();
  expect(response.status(), 'Respons beranda harus berhasil').toBeLessThan(400);
  await expect(page).toHaveTitle(/Toko Kerabat/i);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Toko Kerabat');
});
