/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    // vitest 5 forces NODE_ENV=production in workers, which makes react-dom
    // load its production build (no `act`) and every render fail. Set it back
    // BEFORE any module loads.
    env: {
      NODE_ENV: 'test',
    },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      // The page asks Vite, Vite asks the daemon. NO changeOrigin: the
      // daemon's origin policy compares Origin with Host, so Host must stay
      // the browser-facing one (localhost:5173). Module 8 dissects why.
      '/api': {
        target: 'http://127.0.0.1:7421',
      },
    },
  },
})
