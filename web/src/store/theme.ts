import { create } from 'zustand'

// The theme is the ONE piece of state that lives in the browser, not the
// daemon — it is a personal taste, not a machine fact. This tiny store
// persists it to localStorage; App.tsx reads it and flips the CSS tokens.
export type Theme = 'light' | 'dark'

function readInitialTheme(): Theme {
  try {
    return localStorage.getItem('orqa-theme') === 'light' ? 'light' : 'dark'
  } catch {
    return 'dark'
  }
}

interface ThemeState {
  theme: Theme
  setTheme: (theme: Theme) => void
}

export const useThemeStore = create<ThemeState>((set) => ({
  theme: readInitialTheme(),
  setTheme: (theme) => {
    try {
      localStorage.setItem('orqa-theme', theme)
    } catch {
      // localStorage can throw in private browsing; the theme still applies
      // for this session even if it cannot be remembered.
    }
    set({ theme })
  },
}))
