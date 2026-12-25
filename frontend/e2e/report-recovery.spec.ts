import { test, expect } from '@playwright/test'

test('independent report errors can be retried', async ({ page }) => {
  let available = false
  await page.route('**/api/evaluation/external', async route => {
    await route.fulfill(!available
      ? { status: 503, json: { detail: 'Report unavailable' } }
      : { status: 200, json: null })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Model evaluation', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('Report unavailable')
  available = true
  await page.getByRole('button', { name: 'Retry report' }).click()
  await expect(page.getByText('No independent report available.', { exact: false })).toBeVisible()
})
