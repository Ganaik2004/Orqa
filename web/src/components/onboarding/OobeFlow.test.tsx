import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { OobeFlow } from './OobeFlow'
import type { DoctorReport } from '../../api/types'

vi.mock('../../api/client', () => ({
  getDoctor: vi.fn(),
  setOnboardingDone: vi.fn(),
}))

import { getDoctor, setOnboardingDone } from '../../api/client'

const report: DoctorReport = {
  hostname: 'box',
  hostOs: 'Linux',
  checks: [{ name: 'git', status: 'ok', detail: 'git version 2.43.0' }],
}

describe('OobeFlow', () => {
  beforeEach(() => {
    vi.mocked(getDoctor).mockReset().mockResolvedValue(report)
    vi.mocked(setOnboardingDone).mockReset().mockResolvedValue({ done: true })
  })

  it('shows the welcome step first', () => {
    render(<OobeFlow onFinished={vi.fn()} />)
    expect(screen.getByText('Welcome to orqa')).toBeInTheDocument()
  })

  it('advances to the doctor and finishes', async () => {
    const onFinished = vi.fn()
    const user = userEvent.setup()
    render(<OobeFlow onFinished={onFinished} />)
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    expect(await screen.findByText('git')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Finish' }))
    await waitFor(() => {
      expect(setOnboardingDone).toHaveBeenCalledTimes(1)
      expect(onFinished).toHaveBeenCalledTimes(1)
    })
  })
})
