import { execFile } from 'node:child_process'
import { readFileSync, rmSync } from 'node:fs'
import { promisify } from 'node:util'

const exec = promisify(execFile)

const VENV_ORQA = '/home/ganaik/orqa-sandbox/.venv/bin/orqa'

export default async function globalTeardown() {
  const env = {
    HOME: '/tmp/orqa-e2e-home',
    ORQA_HOME: '/tmp/orqa-e2e-home/.orqa',
    ORQA_DAEMON_URL: 'http://127.0.0.1:7422',
  }

  // Release the drill's sessions first: `worktree done` kills the main and
  // terminal tmux sessions by their exact names, so nothing of the drill
  // lingers in the real tmux server.
  try {
    const worktreeId = readFileSync('/tmp/orqa-e2e-worktree.txt', 'utf8').trim()
    await exec(VENV_ORQA, ['worktree', 'done', worktreeId], { env: { ...process.env, ...env } })
    console.log('[drill] drill sessions released')
  } catch {
    console.log('[drill] drill sessions were already gone')
  }

  try {
    await exec(VENV_ORQA, ['daemon', 'stop'], {
      env: { ...process.env, ...env },
    })
    console.log('[drill] daemon stopped')
  } catch {
    console.log('[drill] daemon was already gone')
  }
  rmSync('/tmp/orqa-e2e-home', { recursive: true, force: true })
}
