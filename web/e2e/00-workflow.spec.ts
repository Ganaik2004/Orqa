import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

// The P10 milestone, end to end, in a real browser: a brand-new user walks
// onboarding, then does their whole daily work without ever touching the CLI —
// create a project, a worktree, and a terminal, run the doctor, and switch
// the theme. The file name sorts first so this spec runs BEFORE the older
// P7-P9 specs: it is the one that finishes onboarding, so the flag is set by
// the time they run.
const WORKFLOW_PROJECT = '/tmp/orqa-e2e-home/workflow-proj'

test('the full browser-only workflow, from first run', async ({ page }) => {
  // Longer than the default: the journey spans onboarding, three mutations,
  // and two settings sections, each with a real daemon round trip.
  test.setTimeout(120_000)
  const code = readFileSync('/tmp/orqa-e2e-code4.txt', 'utf8').trim()

  await page.goto('/')

  // First run: the login gate, then the onboarding wizard — not the workspace.
  await page.getByPlaceholder('one-time code').fill(code)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByText('Welcome to orqa')).toBeVisible()
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByText('Check your machine')).toBeVisible()
  await page.getByRole('button', { name: 'Finish' }).click()

  // Register a project from the browser, no CLI.
  await page.getByRole('button', { name: '+ New project' }).click()
  await page.getByLabel('Path').fill(WORKFLOW_PROJECT)
  await page.getByRole('button', { name: 'Create project' }).click()

  // Wait for the sidebar to settle (load + the live event both re-render it),
  // then navigate to the new project.
  await expect(page.getByRole('link', { name: 'workflow-proj' })).toBeVisible()
  await page.getByRole('link', { name: 'workflow-proj' }).click()
  await expect(page).toHaveURL(/\/project\/workflow-proj$/)

  // Create a worktree from the browser.
  await page.getByRole('button', { name: 'New worktree' }).click()
  await page.getByRole('button', { name: 'Create worktree' }).click()
  await expect(page.locator('.project-view__worktree')).toBeVisible()

  // Start a terminal from the browser (the sandbox has no agent binary, so a
  // terminal is the honest session the drill can spawn).
  await page.getByRole('button', { name: 'New terminal' }).click()
  await page.getByRole('button', { name: 'Start terminal' }).click()
  await expect(page.locator('.project-view__session')).toBeVisible()

  // The doctor, in settings, proves the machine is checked from the browser.
  await page.getByRole('link', { name: 'Settings' }).click()
  await page.getByRole('button', { name: 'Doctor' }).click()
  await expect(page.locator('.doctor-check-list')).toContainText('git')

  // Theme is a personal taste — flip it and watch it apply to <html>.
  await page.getByRole('button', { name: 'Appearance' }).click()
  await page.getByRole('radio', { name: 'Light' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
})
