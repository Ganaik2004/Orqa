import { execFile } from 'node:child_process'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { promisify } from 'node:util'

const exec = promisify(execFile)

// The drill world: an isolated HOME with its own daemon on port 7422, one
// seeded project, and a one-time code the smoke test types into the real
// login form. Nothing here touches the learner's real ~/.orqa or the real
// daemon on 7421.
//
// The seed is deliberately one PROJECT only — no worktree, no agent spawn.
// Worktree creation auto-spawns the agent (P3), which depends on finding
// the agent binary through WSL/Windows interop — flaky by nature. The
// worktree and session rows are already locked by the component tests;
// the drill's job is the browser journey: login -> sidebar -> deep link.
const VENV_ORQA = '/home/ganaik/orqa-sandbox/.venv/bin/orqa'
const DRILL_HOME = '/tmp/orqa-e2e-home'
const DRILL_PROJECT = `${DRILL_HOME}/proj`
const CODE_FILE = '/tmp/orqa-e2e-code.txt'
const DAEMON_TARGET = 'http://127.0.0.1:7422'

async function run(cmd: string, args: string[], env: Record<string, string>) {
  const { stdout, stderr } = await exec(cmd, args, { env: { ...process.env, ...env } })
  if (stderr) console.log(`[drill:${cmd}] ${stderr.trim()}`)
  return stdout
}

export default async function globalSetup() {
  rmSync(DRILL_HOME, { recursive: true, force: true })
  mkdirSync(DRILL_PROJECT, { recursive: true })
  const env = {
    HOME: DRILL_HOME,
    ORQA_HOME: `${DRILL_HOME}/.orqa`,
    ORQA_DAEMON_URL: DAEMON_TARGET,
    ORQA_PORT: '7422',
  }

  await run(VENV_ORQA, ['daemon', 'start'], env)
  const projectOut = await run(VENV_ORQA, ['project', 'add', DRILL_PROJECT, '--name', 'e2e-demo'], env)
  const projectId = projectOut.trim().split('\n').at(-1)?.trim()
  if (!projectId) throw new Error('project add did not print an id')
  const loginOut = await run(VENV_ORQA, ['auth', 'login'], env)
  const code = loginOut.trim().split('\n').at(-1)?.trim()
  if (!code) throw new Error('auth login did not print a code')
  writeFileSync(CODE_FILE, code)
  console.log(`[drill] daemon on 7422, project ${projectId}, code minted`)
}
