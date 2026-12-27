import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AboutSetting } from './AboutSetting'

vi.mock('../../api/client', () => ({
  getHealth: vi.fn().mockResolvedValue({ ok: true, version: '1.2.3', port: 7421, uptime: 0 }),
}))

describe('AboutSetting', () => {
  it('shows the version and port from the daemon', async () => {
    render(<AboutSetting />)
    expect(await screen.findByText('1.2.3')).toBeInTheDocument()
    expect(screen.getByText('7421')).toBeInTheDocument()
  })
})
