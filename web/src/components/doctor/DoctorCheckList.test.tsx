import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { DoctorCheckList } from './DoctorCheckList'
import type { DoctorCheck } from '../../api/types'

const checks: DoctorCheck[] = [
  { name: 'git', status: 'ok', detail: 'git version 2.43.0' },
  { name: 'tmux', status: 'error', detail: 'not found', installHint: 'Install tmux.' },
  { name: 'python', status: 'timeout', detail: 'did not answer' },
]

describe('DoctorCheckList', () => {
  it('shows the host and one row per check with the right glyphs', () => {
    render(<DoctorCheckList hostname="box" hostOs="Linux" checks={checks} />)
    expect(screen.getByText('box (Linux)')).toBeInTheDocument()
    expect(screen.getByText('git')).toBeInTheDocument()
    expect(screen.getByText('✓')).toBeInTheDocument()
    expect(screen.getByText('✗')).toBeInTheDocument()
    expect(screen.getByText('—')).toBeInTheDocument()
  })

  it('shows the install hint only for a failing check', () => {
    render(<DoctorCheckList hostname="box" hostOs="Linux" checks={checks} />)
    expect(screen.getByText('Install tmux.')).toBeInTheDocument()
    expect(screen.queryByText('Install git.')).not.toBeInTheDocument()
  })
})
