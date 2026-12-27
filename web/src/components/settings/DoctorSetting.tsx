import { useEffect, useState } from 'react'
import { getDoctor } from '../../api/client'
import type { DoctorReport } from '../../api/types'
import { DoctorCheckList } from '../doctor/DoctorCheckList'
import './DoctorSetting.css'

// The settings home of the doctor: fetch the report, draw it, and offer a
// "run again" button. The report itself is rendered by DoctorCheckList, which
// onboarding will reuse in module 11.
export function DoctorSetting() {
  const [report, setReport] = useState<DoctorReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const run = () => {
    setLoading(true)
    setError(null)
    getDoctor()
      .then((r) => setReport(r))
      .catch(() => setError('Could not run the doctor. Is the daemon running?'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    let cancelled = false
    getDoctor()
      .then((r) => {
        if (!cancelled) setReport(r)
      })
      .catch(() => {
        if (!cancelled) setError('Could not run the doctor. Is the daemon running?')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section className="doctor-setting">
      <h2 className="doctor-setting__heading">Doctor</h2>
      <p className="doctor-setting__description">Checks the tools orqa depends on.</p>
      <button type="button" className="doctor-setting__run" disabled={loading} onClick={run}>
        {loading ? 'Checking…' : 'Run again'}
      </button>
      {error ? <p className="doctor-setting__error">{error}</p> : null}
      {report ? <DoctorCheckList hostname={report.hostname} hostOs={report.hostOs} checks={report.checks} /> : null}
    </section>
  )
}
