import type { DoctorCheck, DoctorStatus } from '../../api/types'
import './DoctorCheckList.css'

// Three honest states map to three glyphs — ✓ ok, ✗ missing, — timeout. The
// same vocabulary the CLI `orqa doctor` prints; the browser just draws it.
const GLYPH: Record<DoctorStatus, string> = { ok: '✓', error: '✗', timeout: '—' }
const LABEL: Record<DoctorStatus, string> = { ok: 'OK', error: 'Missing', timeout: 'Timeout' }

interface DoctorCheckListProps {
  hostname: string
  hostOs: string
  checks: DoctorCheck[]
}

export function DoctorCheckList({ hostname, hostOs, checks }: DoctorCheckListProps) {
  return (
    <div className="doctor-check-list">
      <p className="doctor-check-list__host">
        {hostname} ({hostOs})
      </p>
      <ul className="doctor-check-list__list">
        {checks.map((check) => (
          <li key={check.name} className={`doctor-check-list__item doctor-check-list__item--${check.status}`}>
            <span className="doctor-check-list__glyph">{GLYPH[check.status]}</span>
            <div className="doctor-check-list__body">
              <div className="doctor-check-list__name">
                {check.name}
                <span className="doctor-check-list__label">{LABEL[check.status]}</span>
              </div>
              <div className="doctor-check-list__detail">{check.detail}</div>
              {check.installHint ? <div className="doctor-check-list__hint">{check.installHint}</div> : null}
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
