import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { useApp } from '../store/app'
import { Icon } from '../lib/icons'
import { Button } from '../components/ui'
import type { HealthInfo } from '../lib/types'

export function Settings() {
  const doctor = useApp((s) => s.doctor)
  const hydrate = useApp((s) => s.hydrate)
  const [health, setHealth] = useState<HealthInfo | null>(null)

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => setHealth(null))
  }, [])

  return (
    <div className="page">
      <div className="page-pad">
        <div className="page-head">
          <div>
            <div className="page-title">Settings</div>
            <div className="page-sub">Environment, data and connection.</div>
          </div>
        </div>

        <section className="set-sec">
          <h2>
            <Icon name="shield" /> Environment / Doctor
          </h2>
          <div className="sdesc">Which tools the machine has, and how to fix the missing ones.</div>
          <div style={{ marginBottom: 10 }}>
            <Button variant="pri" icon="refresh" onClick={() => void hydrate()}>
              Refresh
            </Button>
          </div>
          {doctor.length === 0 ? (
            <div className="cap muted">No doctor results yet.</div>
          ) : (
            <div className="card list">
              {doctor.map((c) => (
                <div className="docrow" key={c.name}>
                  <span className={`dic ${c.status === 'ok' ? 'ok' : 'bad'}`}>
                    <Icon name={c.status === 'ok' ? 'checkCircle' : 'xCircle'} className="lg" />
                  </span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="dname">{c.name}</div>
                    <div className="ddetail">{c.detail}</div>
                    {c.status !== 'ok' && c.installHint && <div className="dfix">{c.installHint}</div>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="set-sec">
          <h2>
            <Icon name="info" /> About
          </h2>
          <div className="aboutline">
            {health && <span className="ver">Orqa v{health.version}</span>}
            <span className="cap muted">local-first · loopback only</span>
          </div>
        </section>
      </div>
    </div>
  )
}
