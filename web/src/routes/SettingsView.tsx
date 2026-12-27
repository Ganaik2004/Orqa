import { useState } from 'react'
import { AppearanceSetting } from '../components/settings/AppearanceSetting'
import { HiddenProjectsSetting } from '../components/settings/HiddenProjectsSetting'
import { StorageSetting } from '../components/settings/StorageSetting'
import { AboutSetting } from '../components/settings/AboutSetting'
import { DoctorSetting } from '../components/settings/DoctorSetting'
import './SettingsView.css'

type SectionId = 'appearance' | 'projects' | 'storage' | 'about' | 'doctor'

const SECTIONS: { id: SectionId; label: string }[] = [
  { id: 'appearance', label: 'Appearance' },
  { id: 'projects', label: 'Hidden projects' },
  { id: 'storage', label: 'Storage' },
  { id: 'about', label: 'About' },
  { id: 'doctor', label: 'Doctor' },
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
        {selected === 'appearance' && <AppearanceSetting />}
        {selected === 'projects' && <HiddenProjectsSetting />}
        {selected === 'storage' && <StorageSetting />}
        {selected === 'about' && <AboutSetting />}
        {selected === 'doctor' && <DoctorSetting />}
      </div>
    </div>
  )
}
