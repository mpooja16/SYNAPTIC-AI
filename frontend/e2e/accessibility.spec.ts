import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

test('all workspaces meet automated WCAG checks', async ({ page }) => {
  test.setTimeout(120000)
  await page.goto('/')
  for (const workspace of ['Overview', 'New evaluation', 'Review queue', 'Evidence',
    'Intent analysis', 'Context reasoning', 'Agent monitor', 'Worker queue', 'Operations monitor',
    'Causal analysis', 'Causal experiments', 'Governance console', 'Audit investigation',
    'Historical analytics', 'Model evaluation', 'Research benchmarks', 'System configuration']) {
    await page.getByRole('navigation', { name: 'Workspaces' })
      .getByRole('button', { name: workspace, exact: true }).click()
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations, workspace).toEqual([])
  }
})

test('mobile research forms meet automated WCAG checks', async ({ page }) => {
  test.setTimeout(90000)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await page.getByRole('button', { name: 'Causal experiments', exact: true }).click()
  await page.getByRole('button', { name: 'Run and save study' }).click()
  await expect(page.getByRole('img', { name: 'Causal model graph' })).toBeVisible()
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  expect(results.violations).toEqual([])
})

test('narrow mobile workspaces meet automated WCAG checks', async ({ page }) => {
  test.setTimeout(180000)
  await page.setViewportSize({ width: 320, height: 740 })
  await page.goto('/')
  for (const workspace of ['Overview', 'New evaluation', 'Review queue', 'Evidence',
    'Intent analysis', 'Context reasoning', 'Agent monitor', 'Worker queue', 'Operations monitor',
    'Causal analysis', 'Causal experiments', 'Governance console', 'Audit investigation',
    'Historical analytics', 'Model evaluation', 'Research benchmarks', 'System configuration']) {
    await page.getByRole('navigation', { name: 'Workspaces' })
      .getByRole('button', { name: workspace, exact: true }).click()
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    expect(results.violations, workspace).toEqual([])
  }
})
