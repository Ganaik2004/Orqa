import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ModesView } from './ModesView'
import type { Mode } from '../api/types'

vi.mock('../api/client', () => ({
  listModes: vi.fn(),
  addMode: vi.fn(),
  editMode: vi.fn(),
  resetMode: vi.fn(),
  deleteMode: vi.fn(),
}))

import { deleteMode, listModes, resetMode } from '../api/client'

const coding: Mode = {
  id: 'm1',
  name: 'coding',
  cli: 'command-code',
  context: 'You are a coding agent.',
  createdAt: '2026-01-01T00:00:00Z',
}

const custom: Mode = {
  id: 'm2',
  name: 'custom',
  cli: 'command-code',
  context: 'Be custom.',
  createdAt: '2026-01-01T00:00:00Z',
}

describe('ModesView', () => {
  beforeEach(() => {
    vi.mocked(listModes).mockReset().mockResolvedValue([coding])
    vi.mocked(deleteMode).mockReset().mockResolvedValue({ removed: 'm1' })
    vi.mocked(resetMode).mockReset().mockResolvedValue(coding)
  })

  it('lists the modes', async () => {
    render(<ModesView />)
    expect(await screen.findByText('coding')).toBeInTheDocument()
  })

  it('offers Reset only for starter modes', async () => {
    vi.mocked(listModes).mockResolvedValue([coding, custom])
    render(<ModesView />)
    await screen.findByText('coding')
    expect(screen.getAllByRole('button', { name: 'Reset' })).toHaveLength(1)
  })

  it('deletes a mode behind a confirm dialog', async () => {
    const user = userEvent.setup()
    render(<ModesView />)
    await screen.findByText('coding')
    await user.click(screen.getByRole('button', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Delete mode' }))
    await waitFor(() => expect(deleteMode).toHaveBeenCalledWith('m1'))
  })

  it('resets a starter mode behind a confirm dialog', async () => {
    const user = userEvent.setup()
    render(<ModesView />)
    await screen.findByText('coding')
    await user.click(screen.getByRole('button', { name: 'Reset' }))
    await user.click(screen.getByRole('button', { name: 'Reset mode' }))
    await waitFor(() => expect(resetMode).toHaveBeenCalledWith('m1'))
  })

  it('opens the new-mode dialog', async () => {
    const user = userEvent.setup()
    render(<ModesView />)
    await user.click(screen.getByRole('button', { name: 'New mode' }))
    expect(screen.getByRole('dialog', { name: 'New mode' })).toBeInTheDocument()
  })
})
