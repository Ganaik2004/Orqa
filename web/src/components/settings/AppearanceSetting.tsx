import { useThemeStore } from '../../store/theme'
import './AppearanceSetting.css'

// The one personal-taste setting: light or dark. It writes to localStorage
// through the theme store and never touches the daemon.
export function AppearanceSetting() {
  const theme = useThemeStore((s) => s.theme)
  const setTheme = useThemeStore((s) => s.setTheme)

  return (
    <section className="appearance-setting">
      <h2 className="appearance-setting__heading">Appearance</h2>
      <p className="appearance-setting__description">
        Choose how orqa looks on this device. The choice stays in the browser — the daemon never
        hears about it.
      </p>
      <div className="appearance-setting__control" role="radiogroup" aria-label="Theme">
        <button
          type="button"
          role="radio"
          aria-checked={theme === 'dark'}
          className={
            theme === 'dark'
              ? 'appearance-setting__option appearance-setting__option--active'
              : 'appearance-setting__option'
          }
          onClick={() => setTheme('dark')}
        >
          Dark
        </button>
        <button
          type="button"
          role="radio"
          aria-checked={theme === 'light'}
          className={
            theme === 'light'
              ? 'appearance-setting__option appearance-setting__option--active'
              : 'appearance-setting__option'
          }
          onClick={() => setTheme('light')}
        >
          Light
        </button>
      </div>
    </section>
  )
}
