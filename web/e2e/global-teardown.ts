import { execFile } from 'node:child_process'
import { rmSync } from 'node:fs'
import { promisify } from 'node:util'

const exec = promisify(execFile)

export default async function globalTeardown() {
  const env = {
    HOME: '/tmp/orqa-e2e-home',
    ORQA_HOME: '/tmp/orqa-e2e-home/.orqa',
    ORQA_DAEMON_URL: 'http://127.0.0.1:7422',
  }
  try {
    await exec('/home/ganaik/orqa-sandbox/.venv/bin/orqa', ['daemon', 'stop'], {
      env: { ...process.env, ...env },
    })
    console.log('[drill] daemon stopped')
  } catch {
    console.log('[drill] daemon was already gone')
  }
  rmSync('/tmp/orqa-e2e-home', { recursive: true, force: true })
}
