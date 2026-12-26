import { execFile } from 'node:child_process'
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { promisify } from 'node:util'

const exec = promisify(execFile)

// The drill world: an isolated HOME with its own daemon on port 7422, one
// seeded project, and one-time codes the smoke/live tests type into the real
// login form. Nothing here touches the learner's real ~/.orqa or the real
// daemon on 7421.
//
// The seed is deliberately one PROJECT only — no worktree, no agent spawn.
// Worktree creation auto-spawns the agent (P3), which depends on finding
// the agent binary through WSL/Windows interop — flaky by nature. The
// worktree and session rows are already locked by the component tests;
// the drill's job is the browser journey: login -> sidebar -> deep link.
//
// Two codes are minted because each spec logs in with its own: a one-time
// code is single-use, and the specs run serially (workers: 1).
const VENV_ORQA = '/home/ganaik/orqa-sandbox/.venv/bin/orqa'
const DRILL_HOME = '/tmp/orqa-e2e-home'
const DRILL_PROJECT = `${DRILL_HOME}/proj`
const LIVE_PROJECT = `${DRILL_HOME}/live-proj`
const CODE_FILE = '/tmp/orqa-e2e-code.txt'
const CODE_FILE_2 = '/tmp/orqa-e2e-code2.txt'
const TOKEN_FILE = '/tmp/orqa-e2e-token.txt'
const DAEMON_TARGET = 'http://127.0.0.1:7422'

async function run(cmd: string, args: string[], env: Record<string, string>) {
  const { stdout, stderr } = await exec(cmd, args, { env: { ...process.env, ...env } })
  if (stderr) console.log(`[drill:${cmd}] ${stderr.trim()}`)
  return stdout
}

// A leftover daemon from a crashed previous run would hold 7422, making the
// fresh daemon silently drift to another port and the CLI talk to a stale
// one (a real failure we hit: "Not authenticated" from a ghost). Free the
// port before anything starts; a missing process is a success here.
async function freeDrillPort() {
  try {
    await exec('fuser', ['-k', '7422/tcp'])
  } catch {
    // nothing was bound — that is the healthy case
  }
}

export default async function globalSetup() {
  rmSync(DRILL_HOME, { recursive: true, force: true })
  mkdirSync(DRILL_PROJECT, { recursive: true })
  mkdirSync(LIVE_PROJECT, { recursive: true })
  await freeDrillPort()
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

  // The daemon writes its CLI badge into config.json at boot; the live spec
  // uses it to write as "another client" (no browser, no CSRF, no origin).
  const config = JSON.parse(readFileSync(`${DRILL_HOME}/.orqa/config.json`, 'utf8')) as { cliToken?: string }
  if (!config.cliToken) throw new Error('config.json did not carry a cliToken')
  writeFileSync(TOKEN_FILE, config.cliToken)

  const first = await run(VENV_ORQA, ['auth', 'login'], env)
  const second = await run(VENV_ORQA, ['auth', 'login'], env)
  const code1 = first.trim().split('\n').at(-1)?.trim()
  const code2 = second.trim().split('\n').at(-1)?.trim()
  if (!code1 || !code2) throw new Error('auth login did not print two codes')
  writeFileSync(CODE_FILE, code1)
  writeFileSync(CODE_FILE_2, code2)
  console.log(`[drill] daemon on 7422, project ${projectId}, two codes minted`)
}
