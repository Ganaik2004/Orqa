import { execFile } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { promisify } from 'node:util'
import { expect, test } from '@playwright/test'

const exec = promisify(execFile)

// The P9 milestone, end to end, in a real browser: a real tmux terminal
// session, streamed through the daemon into xterm. The proof is the full
// round trip — a keystroke typed into the browser travels to the daemon,
// into the PTY, into the shell; the shell's echo comes back and lands in
// the pane. Playwright cannot read xterm's canvas, so the witness is the
// source of truth itself: tmux capture-pane must show the echoed command.

test('type into the browser terminal and watch the shell answer', async ({ page }) => {
  const code = readFileSync('/tmp/orqa-e2e-code3.txt', 'utf8').trim()
  const sessionId = readFileSync('/tmp/orqa-e2e-session.txt', 'utf8').trim()

  await page.goto('/')
  await page.getByPlaceholder('one-time code').fill(code)
  await page.getByRole('button', { name: 'Sign in' }).click()

  // Sidebar journey: the seeded project, then its terminal session.
  await expect(page.getByRole('link', { name: 'e2e-demo' })).toBeVisible()
  await page.getByRole('link', { name: 'e2e-demo' }).click()
  // The session link exists in the sidebar AND the project view — scope the
  // locator (the P8 strict-mode lesson) to the project view.
  const sessionLink = page.locator('.project-view').getByRole('link', { name: 'drill-term' })
  await expect(sessionLink).toBeVisible()
  await sessionLink.click()
  await expect(page).toHaveURL(new RegExp(`/session/${sessionId}$`))

  // The attach finished: the connecting layer came and went.
  await expect(page.getByText('Connecting…')).toBeHidden({ timeout: 10_000 })

  // Focus the real terminal and type a real command.
  await page.locator('.terminal-pane__host').click()
  await page.keyboard.type('echo orqa-drill-ok')
  await page.keyboard.press('Enter')

  // The round trip, witnessed at the source: the shell echoed the command
  // into the pane. Poll the real tmux pane until the marker appears.
  const tmuxName = `orqa-${sessionId}`
  let witnessed = false
  for (let i = 0; i < 40 && !witnessed; i++) {
    const { stdout } = await exec('tmux', ['capture-pane', '-t', tmuxName, '-p'])
    witnessed = stdout.includes('orqa-drill-ok')
    if (!witnessed) await new Promise((resolve) => setTimeout(resolve, 250))
  }
  expect(witnessed).toBe(true)
})
