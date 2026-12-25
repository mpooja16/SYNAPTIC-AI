import { spawn } from 'node:child_process'
import { closeSync, existsSync, mkdtempSync, openSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import process from 'node:process'
import { fileURLToPath, URL } from 'node:url'
import { setTimeout as delay } from 'node:timers/promises'

export default async function globalSetup() {
  const root = resolve(fileURLToPath(new URL('../..', import.meta.url)))
  const venv = join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const python = existsSync(venv) ? venv : 'python'
  const control = mkdtempSync(join(tmpdir(), 'synaptic-e2e-control-'))
  process.env.SYNAPTIC_E2E_CONTROL_DIR = control
  const logPath = join(control, 'services.log')
  const log = openSync(logPath, 'w')
  const child = spawn(python, [join(root, 'scripts/run_e2e.py'), '--serve', '--control-dir', control], {
    cwd: root, detached: true, windowsHide: true, stdio: ['ignore', log, log],
  })
  closeSync(log)
  let error
  child.on('error', e => { error = e })
  child.unref()
  const deadline = Date.now() + 120000
  while (Date.now() < deadline) {
    if (error || child.exitCode !== null || existsSync(join(control, 'stopped'))) break
    if (existsSync(join(control, 'ready'))) {
      try {
        const response = await globalThis.fetch('http://127.0.0.1:5173/api/health', { signal: globalThis.AbortSignal.timeout(3000) })
        if (response.ok) return
      } catch { /* Retry while the services start. */ }
    }
    await delay(250)
  }
  const { writeFileSync } = await import('node:fs')
  writeFileSync(join(control, 'stop'), '')
  throw new Error(`E2E services failed to start. ${error || readFileSync(logPath, 'utf8')}`)
}
