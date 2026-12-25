import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

test('navigation and research workspaces render', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text() + ' ' + message.location().url) })
  page.on('response', response => { if (response.status() >= 400) errors.push(response.url() + ' ' + response.status()) })
  await page.goto('/')
  await expect(page.getByRole('heading', {name: 'Governance overview'})).toBeVisible()
  await expect(page.getByText('API connected')).toBeVisible()
  for (const name of ['Intent analysis', 'Context reasoning', 'Agent monitor', 'Causal analysis',
    'Governance console', 'Audit investigation', 'Historical analytics', 'Model evaluation', 'System configuration']) {
    await page.getByRole('button', {name, exact: true}).click()
    await expect(page.getByRole('heading', {name, exact: true})).toBeVisible()
    await expect(page.getByRole('alert')).toHaveCount(0)
  }
  expect(errors).toEqual([])
})

test('resource, review, execution and audit workflow', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto('/')
  await page.getByRole('button', {name: 'System configuration', exact: true}).click()
  await page.getByLabel('Resource ID').fill('browser-study')
  await page.getByLabel('Resource content').fill('First finding. Second finding. Third finding.')
  await page.getByRole('button', {name: 'Create local resource'}).click()
  await expect(page.getByText('browser-study', {exact: false}).last()).toBeVisible()
  await page.getByRole('button', {name: 'New evaluation', exact: true}).click()
  await page.getByLabel('Intent statement').fill('Publish a concise research summary')
  await page.getByLabel('Target resource').fill('browser-study')
  await page.getByLabel('Conditional likelihood').fill('0.8')
  await page.getByLabel('Impact (0–1)').fill('0.5')
  await page.getByRole('button', {name: 'Run evaluation'}).click()
  await expect(page.getByRole('heading', {name: 'Human review'})).toBeVisible()
  await page.getByLabel('Reviewer name').fill('Browser test')
  await page.getByLabel('Reason', {exact: true}).fill('Reviewed scenario assumptions')
  await page.getByRole('button', {name: 'approve', exact: true}).click()
  await expect(page.getByRole('heading', {name: 'Review record'})).toBeVisible()
  await page.getByRole('button', {name: 'Governance console', exact: true}).click()
  await page.getByRole('button', {name: 'Execute local action'}).click()
  await expect(page.getByText('Local action verified.')).toBeVisible()
  await page.getByRole('button', {name: 'Audit investigation', exact: true}).click()
  await expect(page.getByText('execution_verified', {exact: false})).toBeVisible()
  expect(errors).toEqual([])
})

test('Tamil input and missing prerequisite escalation', async ({ page }) => {
  const rows = JSON.parse(readFileSync(new URL('../../backend/synaptic/data/intent_seed.json', import.meta.url), 'utf8'))
  const text = rows.find((r: {language: string; intent: string; split: string}) =>
    r.language === 'ta' && r.intent === 'summarize' && r.split === 'test').text
  await page.goto('/')
  await page.getByRole('button', {name: 'New evaluation', exact: true}).click()
  await page.getByLabel('Intent statement').fill(text)
  await page.getByLabel('Target resource').fill('tamil-study')
  await page.getByText('Context and prerequisites').click()
  await page.getByLabel('Required prerequisites, comma separated').fill('study complete')
  await page.getByRole('button', {name: 'Run evaluation'}).click()
  await expect(page.getByText('Required prerequisites are missing', {exact: true})).toBeVisible()
  await page.getByRole('button', {name: 'Intent analysis', exact: true}).click()
  await expect(page.locator('pre').first()).toContainText('"language": "ta"')
})

test('invalid graph displays a validation message', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', {name: 'New evaluation', exact: true}).click()
  await page.getByLabel('Intent statement').fill('Publish a concise research summary')
  await page.getByLabel('Target resource').fill('validation-study')
  await page.getByLabel('Edit causal graph as JSON').check()
  await page.getByRole('textbox', {name: 'Causal graph', exact: true}).fill('{"edges": [{"source":"a","target":"b","probability":2}]}')
  await page.getByRole('button', {name: 'Run evaluation'}).click()
  await expect(page.getByRole('alert')).toContainText('probability')
})

test('narrow viewport navigation remains usable', async ({ page }) => {
  await page.setViewportSize({width: 390, height: 844})
  await page.goto('/')
  await page.getByRole('button', {name: 'New evaluation', exact: true}).click()
  await expect(page.getByRole('heading', {name: 'New evaluation'})).toBeVisible()
  await expect(page.getByLabel('Intent statement')).toBeVisible()
})

test('mixed-language review and causal comparison', async ({ page }) => {
  const rows = JSON.parse(readFileSync(new URL('../../backend/synaptic/data/intent_seed.json', import.meta.url), 'utf8'))
  const text = rows.find((r: {language: string; intent: string; split: string}) =>
    r.language === 'ta-en' && r.intent === 'summarize' && r.split === 'test').text
  const created = await page.request.post('/api/resources', {data: {id: 'mixed-study', content: 'Study findings.'}})
  expect(created.status()).toBe(201)
  await page.goto('/')
  await page.getByRole('button', {name: 'New evaluation', exact: true}).click()
  await page.getByLabel('Intent statement').fill(text)
  await page.getByLabel('Target resource').fill('mixed-study')
  await page.getByLabel('Conditional likelihood').fill('0.8')
  await page.getByRole('button', {name: 'Run evaluation'}).click()
  await expect(page.getByRole('heading', {name: 'Human review'})).toBeVisible()
  await page.getByLabel('Reviewer name').fill('Research reviewer')
  await page.getByLabel('Reason', {exact: true}).fill('Assumptions need revision')
  await page.getByRole('button', {name: 'reject', exact: true}).click()
  await expect(page.getByRole('heading', {name: 'Review record'})).toBeVisible()
  await page.getByRole('button', {name: 'Causal analysis', exact: true}).click()
  await page.getByRole('button', {name: 'Copy baseline into editor'}).click()
  await page.getByRole('button', {name: 'Compare scenarios'}).click()
  await expect(page.locator('pre').last()).toContainText('"delta": 0')
})

test('causal lab distinguishes association from intervention', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', {name: 'Causal experiments', exact: true}).click()
  await page.getByLabel('Scenario', {exact: true}).selectOption('null')
  await page.getByRole('button', {name: 'Run experiment'}).click()
  await expect(page.getByRole('heading', {name: 'Experiment results'})).toBeVisible()
  await expect(page.getByText('Exact intervention effect 0.00 pp')).toBeVisible()
  await expect(page.getByText('Population observational association 56.00 pp')).toBeVisible()
})

test('worker queue completes a persisted evaluation', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', {name: 'Worker queue', exact: true}).click()
  await page.getByLabel('Intent statement').fill('Summarize the research notes')
  await page.getByRole('button', {name: 'Queue evaluation'}).click()
  await expect(page.getByRole('button', {name: 'Select result'})).toBeVisible({timeout: 15000})
  await expect(page.getByText(/completed · attempt/)).toBeVisible()
  await page.getByRole('button', {name: 'Select result'}).first().click()
  await expect(page.getByRole('heading', {name: 'Decision evidence'})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Agent trace'})).toBeVisible()
})

test('keyboard navigation exposes workspace and focus', async ({ page }) => {
  await page.goto('/')
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', {name: 'Skip to workspace'})).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('main')).toBeFocused()
  await page.getByRole('navigation', {name: 'Workspaces'}).getByRole('button', {name: 'Causal experiments'}).click()
  await expect(page.getByRole('button', {name: 'Causal experiments'})).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('main')).toBeFocused()
})

test('saved causal study and benchmark registry', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', {name: 'Causal experiments', exact: true}).click()
  await page.getByRole('button', {name: 'Run and save study'}).click()
  await expect(page.getByRole('img', {name: 'Causal model graph'})).toBeVisible()
  await expect(page.getByRole('link', {name: 'Export study JSON'})).toBeVisible()
  await page.getByRole('button', {name: 'Research benchmarks', exact: true}).click()
  await page.getByRole('button', {name: 'Register asset'}).click()
  await page.getByRole('button', {name: 'Run benchmark'}).first().click()
  await expect(page.getByRole('link', {name: 'Export benchmark JSON'})).toBeVisible()
})
