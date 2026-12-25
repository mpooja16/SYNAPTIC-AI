import { test, expect } from '@playwright/test'

test('research benchmarks display held-out language results', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Research benchmarks', exact: true }).click()
  const table = page.getByRole('table', { name: 'MASSIVE held-out language identification' })
  await expect(table).toBeVisible()
  for (const locale of ['en-US', 'es-ES', 'fr-FR']) {
    await expect(table.getByRole('rowheader', { name: locale })).toBeVisible()
  }
})
