import { useEffect, useState } from 'react'
import { getDoctor, setOnboardingDone } from '../../api/client'
import { ApiError } from '../../api/errors'
import type { DoctorReport } from '../../api/types'
import { DoctorCheckList } from '../doctor/DoctorCheckList'
import './OobeFlow.css'

interface OobeFlowProps {
  onFinished: () => void
}

// The first-run wizard: a welcome, then the doctor. The doctor report is
// fetched once on mount so it is ready when the user reaches step two. Finish
// writes the machine-wide flag and hands control back to the workspace.
export function OobeFlow({ onFinished }: OobeFlowProps) {
  const [step, setStep] = useState<'welcome' | 'doctor'>('welcome')
  const [report, setReport] = useState<DoctorReport | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getDoctor()
      .then((r) => {
        if (!cancelled) setReport(r)
      })
      .catch(() => {
        if (!cancelled) setError('Could not run the doctor. Is the daemon running?')
      })
    return () => {
      cancelled = true
    }
  }, [])

  const finish = async () => {
    setBusy(true)
    setError(null)
    try {
      await setOnboardingDone()
      onFinished()
    } catch (err) {
      setError(err instanceof ApiError && err.detail ? err.detail : 'Could not finish. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="oobe">
      {step === 'welcome' ? (
        <>
          <h1 className="oobe__title">Welcome to orqa</h1>
          <p className="oobe__text">
            orqa runs several AI coding agents in parallel, each in its own git worktree and
            terminal.
          </p>
          <button type="button" className="oobe__next" onClick={() => setStep('doctor')}>
            Continue
          </button>
        </>
      ) : (
        <>
          <h1 className="oobe__title">Check your machine</h1>
          <p className="oobe__text">Let's make sure the tools orqa needs are ready.</p>
          {report ? (
            <DoctorCheckList hostname={report.hostname} hostOs={report.hostOs} checks={report.checks} />
          ) : null}
          {error ? <p className="oobe__error">{error}</p> : null}
          <div className="oobe__actions">
            <button type="button" className="oobe__back" onClick={() => setStep('welcome')}>
              Back
            </button>
            <button type="button" className="oobe__finish" disabled={busy} onClick={() => void finish()}>
              {busy ? 'Finishing…' : 'Finish'}
            </button>
          </div>
        </>
      )}
    </div>
  )
}
