const { test, expect } = require('../lib/fixtures');

test('TC005 Halaman login menyediakan field email dan password', async ({ page, tc, evidence }) => {
  tc({
    module: 'M04',
    feature: 'F04',
    featureName: 'LOGIN',
    requirement: 'REQ-04',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'High',
    expected: 'Form login mengirim email dan password ke route masuk.',
  });

  await page.goto('/masuk');
  await evidence.snap('Form login');

  const form = page.locator('form[action$="/masuk"]');
  await expect(form.locator('input[name="email"]')).toHaveAttribute('type', 'email');
  await expect(form.locator('input[name="password"]')).toHaveAttribute('type', 'password');
  await expect(form.locator('button[type="submit"]')).toContainText('Masuk');
});

test('TC006 Form registrasi meminta data customer dan password konfirmasi', async ({ page, tc, evidence }) => {
  tc({
    module: 'M04',
    feature: 'F04',
    featureName: 'REGISTRASI_CUSTOMER',
    requirement: 'REQ-05',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'High',
    expected: 'Form registrasi memuat identitas, kontak dan konfirmasi password.',
  });

  await page.goto('/daftar');
  await evidence.snap('Form registrasi');

  const form = page.locator('form[action$="/daftar"]');
  await expect(form.locator('input[name="name"]')).toBeVisible();
  await expect(form.locator('input[name="email"]')).toHaveAttribute('type', 'email');
  await expect(form.locator('input[name="no_telepon"]')).toBeVisible();
  await expect(form.locator('input[name="password"]')).toHaveAttribute('minlength', '10');
  await expect(form.locator('input[name="password_confirmation"]')).toHaveAttribute('minlength', '10');
});

test('TC007 Halaman pemulihan menjelaskan persetujuan untuk akun non-admin', async ({ page, tc, evidence }) => {
  tc({
    module: 'M04',
    feature: 'F05',
    featureName: 'PEMULIHAN_PASSWORD',
    requirement: 'REQ-06',
    role: 'PUBLIC',
    type: 'Positive',
    priority: 'Medium',
    expected: 'Form meminta email dan menjelaskan pemeriksaan administrator; tidak ada permintaan dikirim oleh test ini.',
  });

  await page.goto('/lupa-kata-sandi');
  await evidence.snap('Halaman pemulihan kata sandi');

  await expect(page.locator('form[action$="/lupa-kata-sandi"] input[name="email"]')).toBeVisible();
  await expect(page.locator('.auth-intro')).toContainText('administrator');
});
