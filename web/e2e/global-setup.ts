import { execFile } from 'node:child_process'
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { promisify } from 'node:util'

const exec = promisify(execFile)

// The drill world: an isolated HOME with its own daemon on port 7422, one
// seeded git project with one worktree and one real terminal session, and
// one-time codes the specs type into the real login form. Nothing here
// touches the learner's real ~/.orqa or the real daemon on 7421.
//
// P9 needs a REAL terminal session (the P8 seed was one project only), so
// the project is a real git repo, the worktree is real, and the session is
// a plain tmux shell — no agent binary, so the P8 Windows-interop flake
// cannot apply. The worktree's auto-spawned main session also exists; the
// drill targets the named terminal session.
//
// Three codes are minted because each spec logs in with its own: a one-time
// code is single-use, and the specs run serially (workers: 1).
const VENV_ORQA = '/home/ganaik/orqa-sandbox/.venv/bin/orqa'
const DRILL_HOME = '/tmp/orqa-e2e-home'
const DRILL_PROJECT = `${DRILL_HOME}/proj`
const LIVE_PROJECT = `${DRILL_HOME}/live-proj`
const WORKFLOW_PROJECT = `${DRILL_HOME}/workflow-proj`
const CODE_FILE = '/tmp/orqa-e2e-code.txt'
const CODE_FILE_2 = '/tmp/orqa-e2e-code2.txt'
const CODE_FILE_3 = '/tmp/orqa-e2e-code3.txt'
const CODE_FILE_4 = '/tmp/orqa-e2e-code4.txt'
const TOKEN_FILE = '/tmp/orqa-e2e-token.txt'
const SESSION_FILE = '/tmp/orqa-e2e-session.txt'
const WORKTREE_FILE = '/tmp/orqa-e2e-worktree.txt'
const DAEMON_TARGET = 'http://127.0.0.1:7422'

async function run(cmd: string, args: string[], env: Record<string, string>) {
  const { stdout, stderr } = await exec(cmd, args, { env: { ...process.env, ...env } })
  if (stderr) console.log(`[drill:${cmd}] ${stderr.trim()}`)
  return stdout
}

function lastLine(out: string): string {
  const line = out.trim().split('\n').at(-1)?.trim()
  if (!line) throw new Error(`${out.trim() || 'empty output'} — expected a trailing id`)
  return line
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
  mkdirSync(WORKFLOW_PROJECT, { recursive: true })
  await freeDrillPort()
  const env = {
    HOME: DRILL_HOME,
    ORQA_HOME: `${DRILL_HOME}/.orqa`,
    ORQA_DAEMON_URL: DAEMON_TARGET,
    ORQA_PORT: '7422',
  }

  // The project must be a real git repo with a main branch, or worktree
  // creation refuses it.
  await run('git', ['-C', DRILL_PROJECT, 'init', '-b', 'main'], env)
  await run(
    'git',
    ['-C', DRILL_PROJECT, '-c', 'user.name=drill', '-c', 'user.email=drill@example.invalid', 'commit', '--allow-empty', '-m', 'drill'],
    env,
  )

  // The browser-only drill registers this repo itself — it is NOT seeded via
  // the CLI, which is the whole point of the P10 workflow.
  await run('git', ['-C', WORKFLOW_PROJECT, 'init', '-b', 'main'], env)
  await run(
    'git',
    ['-C', WORKFLOW_PROJECT, '-c', 'user.name=drill', '-c', 'user.email=drill@example.invalid', 'commit', '--allow-empty', '-m', 'drill'],
    env,
  )

  await run(VENV_ORQA, ['daemon', 'start'], env)
  const projectOut = await run(VENV_ORQA, ['project', 'add', DRILL_PROJECT, '--name', 'e2e-demo'], env)
  const projectId = lastLine(projectOut)

  const worktreeOut = await run(VENV_ORQA, ['worktree', 'create', projectId, '--name', 'drill-wt'], env)
  const worktreeId = lastLine(worktreeOut)
  writeFileSync(WORKTREE_FILE, worktreeId)

  const sessionOut = await run(VENV_ORQA, ['terminal', 'create', worktreeId, '--name', 'drill-term'], env)
  const sessionId = lastLine(sessionOut)
  writeFileSync(SESSION_FILE, sessionId)

  // The daemon writes its CLI badge into config.json at boot; the live spec
  // uses it to write as "another client" (no browser, no CSRF, no origin).
  const config = JSON.parse(readFileSync(`${DRILL_HOME}/.orqa/config.json`, 'utf8')) as { cliToken?: string }
  if (!config.cliToken) throw new Error('config.json did not carry a cliToken')
  writeFileSync(TOKEN_FILE, config.cliToken)

  const first = await run(VENV_ORQA, ['auth', 'login'], env)
  const second = await run(VENV_ORQA, ['auth', 'login'], env)
  const third = await run(VENV_ORQA, ['auth', 'login'], env)
  const fourth = await run(VENV_ORQA, ['auth', 'login'], env)
  const code1 = lastLine(first)
  const code2 = lastLine(second)
  const code3 = lastLine(third)
  const code4 = lastLine(fourth)
  writeFileSync(CODE_FILE, code1)
  writeFileSync(CODE_FILE_2, code2)
  writeFileSync(CODE_FILE_3, code3)
  writeFileSync(CODE_FILE_4, code4)
  console.log(`[drill] daemon on 7422, project ${projectId}, worktree ${worktreeId}, session ${sessionId}, four codes minted`)
}
