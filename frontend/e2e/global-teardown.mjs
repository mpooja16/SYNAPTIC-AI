import { existsSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import process from 'node:process'
import { setTimeout as delay } from 'node:timers/promises'

export default async function globalTeardown() {
  const control = process.env.SYNAPTIC_E2E_CONTROL_DIR
  if (!control) return
  writeFileSync(join(control, 'stop'), '')
  const deadline = Date.now() + 30000
  while (!existsSync(join(control, 'stopped')) && Date.now() < deadline) await delay(250)
  if (!existsSync(join(control, 'stopped'))) throw new Error('E2E services did not stop in time')
}
