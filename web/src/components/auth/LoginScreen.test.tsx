import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { LoginScreen } from './LoginScreen'
import { ApiError } from '../../api/errors'

vi.mock('../../api/client', () => ({
  browserLogin: vi.fn(),
}))

import { browserLogin } from '../../api/client'

const mockedLogin = vi.mocked(browserLogin)

describe('LoginScreen', () => {
  beforeEach(() => {
    mockedLogin.mockReset()
  })

  it('shows the hint about `orqa auth login`', () => {
    render(<LoginScreen onSuccess={() => {}} />)
    expect(screen.getByText(/orqa auth login/)).toBeInTheDocument()
  })

  it('refuses an empty code before calling the api', async () => {
    const user = userEvent.setup()
    render(<LoginScreen onSuccess={() => {}} />)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(screen.getByText(/Enter the code first/)).toBeInTheDocument()
    expect(mockedLogin).not.toHaveBeenCalled()
  })

  it('shows the wrong-code message on a 401', async () => {
    const user = userEvent.setup()
    mockedLogin.mockRejectedValue(new ApiError('nope', 401))
    render(<LoginScreen onSuccess={() => {}} />)
    await user.type(screen.getByPlaceholderText('one-time code'), 'badcode')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText(/Wrong or already-used code/)).toBeInTheDocument()
  })

  it('shows the daemon-down message on any other failure', async () => {
    const user = userEvent.setup()
    mockedLogin.mockRejectedValue(new TypeError('Failed to fetch'))
    render(<LoginScreen onSuccess={() => {}} />)
    await user.type(screen.getByPlaceholderText('one-time code'), 'whatever')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText(/Cannot reach the daemon/)).toBeInTheDocument()
  })

  it('calls onSuccess after a successful login', async () => {
    const user = userEvent.setup()
    const onSuccess = vi.fn()
    mockedLogin.mockResolvedValue(undefined)
    render(<LoginScreen onSuccess={onSuccess} />)
    await user.type(screen.getByPlaceholderText('one-time code'), 'goodcode')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(mockedLogin).toHaveBeenCalledWith('goodcode')
    expect(onSuccess).toHaveBeenCalled()
  })
})
