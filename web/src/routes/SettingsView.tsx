import { useState } from 'react'
import { AppearanceSetting } from '../components/settings/AppearanceSetting'
import './SettingsView.css'

type SectionId = 'appearance' | 'projects' | 'storage' | 'about'

const SECTIONS: { id: SectionId; label: string }[] = [
  { id: 'appearance', label: 'Appearance' },
  { id: 'projects', label: 'Hidden projects' },
  { id: 'storage', label: 'Storage' },
  { id: 'about', label: 'About' },
]

// The settings shell: a section list on the left, one section's content on
// the right. Module 7 ships the Appearance section; the other three arrive in
// module 8 (hidden projects, storage, about).
export function SettingsView() {
  const [selected, setSelected] = useState<SectionId>('appearance')

  return (
    <div className="settings-view">
      <aside className="settings-view__nav">
        <h1 className="settings-view__title">Settings</h1>
        {SECTIONS.map((section) => (
          <button
            key={section.id}
            type="button"
            className={
              selected === section.id
                ? 'settings-view__nav-item settings-view__nav-item--active'
                : 'settings-view__nav-item'
            }
            onClick={() => setSelected(section.id)}
          >
            {section.label}
          </button>
        ))}
      </aside>
      <div className="settings-view__content">
        {selected === 'appearance' ? (
          <AppearanceSetting />
        ) : (
          <p className="app__content-note">This section arrives in the next module.</p>
        )}
      </div>
    </div>
  )
}
