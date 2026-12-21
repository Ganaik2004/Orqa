import { expect, test } from '@playwright/test'
import { readFileSync } from 'node:fs'

// The P7 milestone, end to end, in a real browser: a real daemon (isolated,
// port 7422) + the real Vite dev server + real Chromium. The one-time code
// travels the same path a human would type it: terminal -> fingers -> form.

test('login with a one-time code and read the sidebar', async ({ page }) => {
  const code = readFileSync('/tmp/orqa-e2e-code.txt', 'utf8').trim()

  await page.goto('/')

  // The gate starts at the login card.
  await expect(page.getByRole('heading', { name: 'orqa' })).toBeVisible()

  // Type the real code and sign in.
  await page.getByPlaceholder('one-time code').fill(code)
  await page.getByRole('button', { name: 'Sign in' }).click()

  // The sidebar shows the seeded project.
  const projectLink = page.getByRole('link', { name: 'e2e-demo' })
  await expect(projectLink).toBeVisible()

  // Clicking the project navigates to the project view — no reload.
  await projectLink.click()
  await expect(page).toHaveURL(/\/project\/.+$/)
  await expect(page.getByRole('heading', { name: 'e2e-demo' })).toBeVisible()
  await expect(page.getByText('/tmp/orqa-e2e-home/proj')).toBeVisible()

  // A refresh on the deep link lands on the same screen (SPA fallback).
  await page.reload()
  await expect(page.getByRole('heading', { name: 'e2e-demo' })).toBeVisible()
})
