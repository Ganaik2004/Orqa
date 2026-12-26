import { expect, test } from '@playwright/test'
import { readFileSync } from 'node:fs'

// The P8 milestone, end to end, in a real browser: the page is open and
// logged in; ANOTHER client (the daemon's own CLI token) creates a project;
// the sidebar gains the new row over the WebSocket alone — no refresh, no
// click, no navigation. The in-memory marker proves the page never reloaded.

test('a project created while the page is open appears with no refresh', async ({ page }) => {
  const code = readFileSync('/tmp/orqa-e2e-code2.txt', 'utf8').trim()
  const token = readFileSync('/tmp/orqa-e2e-token.txt', 'utf8').trim()

  await page.goto('/')
  await page.getByPlaceholder('one-time code').fill(code)
  await page.getByRole('button', { name: 'Sign in' }).click()

  // The seeded project from global-setup: the page is settled and drawing.
  await expect(page.getByRole('link', { name: 'e2e-demo' })).toBeVisible()

  // The socket is confirmed live when the connecting label clears: the label
  // only disappears inside onOpen, which is exactly when events can flow.
  await expect(page.getByText('● connecting…')).toBeHidden({ timeout: 10_000 })

  // A witness that survives only if the page never reloads.
  await page.evaluate(() => {
    const w = window as unknown as { __drillMarker?: number }
    w.__drillMarker = 1
  })
  const urlBefore = page.url()

  // The daemon-side write: the CLI's badge, no browser, no CSRF, no origin.
  const response = await page.request.post('http://127.0.0.1:7422/api/projects', {
    headers: { Authorization: `Bearer ${token}` },
    data: { path: '/tmp/orqa-e2e-home/live-proj', name: 'live-demo' },
  })
  expect(response.ok()).toBe(true)

  // No refresh, no click, no navigation — the row simply appears.
  await expect(page.getByRole('link', { name: 'live-demo' })).toBeVisible({ timeout: 10_000 })
  expect(page.url()).toBe(urlBefore)

  const marker = await page.evaluate(() => {
    const w = window as unknown as { __drillMarker?: number }
    return w.__drillMarker
  })
  expect(marker).toBe(1)
})
