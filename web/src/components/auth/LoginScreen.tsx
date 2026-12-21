import { useState } from 'react'
import { browserLogin } from '../../api/client'
import { ApiError } from '../../api/errors'
import './LoginScreen.css'

interface LoginScreenProps {
  onSuccess: () => void
}

// The card where the one-time code from `orqa auth login` goes. On success
// the cookie is already set by the browser (Set-Cookie), so all we do is
// tell the parent — the parent flips its state and the gate opens.
export function LoginScreen({ onSuccess }: LoginScreenProps) {
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async () => {
    const trimmed = code.trim()
    if (!trimmed) {
      setError('Enter the code first.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await browserLogin(trimmed)
      onSuccess()
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError('Wrong or already-used code. Run `orqa auth login` again for a new one.')
      } else {
        setError('Cannot reach the daemon. Is it running?')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-screen">
      <form
        className="login-card"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <h1 className="login-card__brand">orqa</h1>
        <p className="login-card__hint">
          Open a terminal and run <code>orqa auth login</code>. It prints a one-time code — type it
          here.
        </p>
        <input
          className="login-card__input"
          value={code}
          onChange={(event) => setCode(event.target.value)}
          placeholder="one-time code"
          autoFocus
        />
        {error && <p className="login-card__error">{error}</p>}
        <button className="login-card__submit" type="submit" disabled={submitting}>
          {submitting ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </div>
  )
}
