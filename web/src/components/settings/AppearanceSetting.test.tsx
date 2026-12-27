import { beforeEach, describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AppearanceSetting } from './AppearanceSetting'
import { useThemeStore } from '../../store/theme'

describe('AppearanceSetting', () => {
  beforeEach(() => {
    localStorage.clear()
    useThemeStore.setState({ theme: 'dark' })
  })

  it('shows dark as the active default', () => {
    render(<AppearanceSetting />)
    expect(screen.getByRole('radio', { name: 'Dark' })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByRole('radio', { name: 'Light' })).toHaveAttribute('aria-checked', 'false')
  })

  it('switches to light and marks it active', async () => {
    const user = userEvent.setup()
    render(<AppearanceSetting />)
    await user.click(screen.getByRole('radio', { name: 'Light' }))
    expect(useThemeStore.getState().theme).toBe('light')
    expect(screen.getByRole('radio', { name: 'Light' })).toHaveAttribute('aria-checked', 'true')
  })
})
