import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { DoctorSetting } from './DoctorSetting'
import type { DoctorReport } from '../../api/types'

vi.mock('../../api/client', () => ({
  getDoctor: vi.fn(),
}))

import { getDoctor } from '../../api/client'

const report: DoctorReport = {
  hostname: 'box',
  hostOs: 'Linux',
  checks: [{ name: 'git', status: 'ok', detail: 'git version 2.43.0' }],
}

describe('DoctorSetting', () => {
  beforeEach(() => {
    vi.mocked(getDoctor).mockReset().mockResolvedValue(report)
  })

  it('shows the report from the daemon', async () => {
    render(<DoctorSetting />)
    expect(await screen.findByText('git')).toBeInTheDocument()
  })

  it('runs again when asked', async () => {
    const user = userEvent.setup()
    render(<DoctorSetting />)
    await screen.findByText('git')
    await user.click(screen.getByRole('button', { name: 'Run again' }))
    expect(getDoctor).toHaveBeenCalledTimes(2)
  })
})
